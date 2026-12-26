"""Import one approved, complete review snapshot. Does not build or deploy the site."""
import argparse
import csv
import json
import re
import tempfile
from datetime import date
from pathlib import Path

CONTENT = Path(__file__).resolve().parent / "content"
FIELDS = "id arxiv year authors title primary secondary kind heading statement scope locator".split()
PAPERS = "id year credit title submitted doi metadata".split()
RESULTS = "id paper branch also evidence topic finding scope locator".split()
ARXIV = re.compile(
    r"(?:[a-z]+(?:-[a-z]+)*(?:\.[A-Z]{2})?/[0-9]{2}(?:0[1-9]|1[0-2])[0-9]{3}"
    r"|[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5})(?:v[1-9][0-9]*)?"
)


def taxonomy(folder):
    return json.loads((folder / "taxonomy.json").read_text(encoding="utf-8-sig"))


def validate(rows):
    """Return unique, normalised contributions, preserving order and paper versions."""
    topics = {topic["id"] for section in taxonomy(CONTENT) for topic in section["branches"]}
    if not isinstance(rows, list):
        raise ValueError("Expected a JSON array of contributions")
    unique = {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError(f"Row {i}: expected fields {', '.join(FIELDS)}")
        entry = {}
        for key in FIELDS:
            value = row[key]
            if key == "year":
                if type(value) is not int or not 1996 <= value <= date.today().year:
                    raise ValueError(f"Row {i}: invalid publication year {value!r}")
            elif key == "secondary":
                if not isinstance(value, list) or not all(isinstance(s, str) for s in value):
                    raise ValueError(f"Row {i}: secondary must be an array of topic IDs")
                value = list(dict.fromkeys(s.strip() for s in value))
            elif not isinstance(value, str) or not value.strip():
                raise ValueError(f"Row {i}: {key} must contain text")
            else:
                value = value.strip()
            entry[key] = value
        if not ARXIV.fullmatch(entry["arxiv"]):
            raise ValueError(f"Row {i}: invalid arXiv ID {entry['arxiv']!r}")
        for slug in [entry["primary"], *entry["secondary"]]:
            if slug not in topics:
                raise ValueError(f"Row {i}: unknown topic {slug!r}")
        if entry["primary"] in entry["secondary"]:
            raise ValueError(f"Row {i}: primary topic repeated as secondary")
        key = entry["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", key) or key in unique:
            raise ValueError(f"Row {i}: invalid or duplicate result ID {key!r}")
        unique[key] = entry
    return list(unique.values())


def table(path, fields):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames != fields:
            raise ValueError(f"{path.name}: expected {','.join(fields)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name}:{reader.line_num}: wrong column count")
            row = {k: v.strip() for k, v in row.items()}
            if not row["id"] or row["id"] in rows:
                raise ValueError(f"{path.name}:{reader.line_num}: missing or duplicate ID {row['id']!r}")
            rows[row["id"]] = row
    return rows


def read_snapshot(folder):
    if taxonomy(folder) != taxonomy(CONTENT):
        raise ValueError("Review taxonomy differs from content/taxonomy.json")
    papers = table(folder / "papers.csv", PAPERS)
    results = table(folder / "results.csv", RESULTS)
    rows = []
    for r in results.values():
        p = papers.get(r["paper"])
        if not p:
            raise ValueError(f"Result {r['id']}: missing paper {r['paper']!r}")
        if not re.fullmatch(r"[0-9]{4}", p["year"]):
            raise ValueError(f"Paper {p['id']}: invalid year {p['year']!r}")
        rows.append(dict(id=r["id"], arxiv=p["id"], year=int(p["year"]), authors=p["credit"], title=p["title"],
                         primary=r["branch"], secondary=r["also"].split(",") if r["also"] else [],
                         kind=r["evidence"], heading=r["topic"], statement=r["finding"],
                         scope=r["scope"], locator=r["locator"]))
    unused = set(papers) - {r["paper"] for r in results.values()}
    if unused:
        raise ValueError(f"Papers without results: {', '.join(sorted(unused))}")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--approved", action="store_true", required=True,
                        help="Confirm this full snapshot is approved to replace results.json")
    parser.add_argument("snapshot", type=Path, help="Directory with taxonomy.json, papers.csv and results.csv")
    args = parser.parse_args()
    try:
        entries = validate(read_snapshot(args.snapshot))
        if not entries:
            raise ValueError("Refusing to replace the catalogue with an empty snapshot")
        target = CONTENT / "results.json"
        with tempfile.TemporaryDirectory(dir=CONTENT) as tmp:
            staged = Path(tmp) / target.name
            staged.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            staged.replace(target)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(f"Imported {len(entries)} contributions into {target}")


if __name__ == "__main__":
    main()
