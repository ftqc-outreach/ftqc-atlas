"""Stage independently reviewed additions to FTQC Atlas from a clean checkout.

    python3 -B daily.py candidates.json
    python3 -B daily.py candidates.json --reviews reviews.json --stage ../release

candidates.json is a private array of {row, version, doi, aliases}. Each row uses
the content/results.json schema with a bare arXiv ID. Use e.g. "v1" for the
version and "" for absent DOI or aliases. One finding per row.

The first command prints stable digests. A separate reviewer reads each paper,
checks each candidate and supplies a private array of {id, digest, decision,
evidence}. A decision is approve, hold or reject. Cite the checked version and
locator in evidence. The digest ties review to the content, not identity.
The caller must enforce reviewer independence. Never publish either private file.

Only approved findings for new papers can enter the stage. Revisions and possible
duplicates need separate curation. Publish the stage together against the same
base commit. This tool never pushes.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from import_review import validate

ROOT = Path(__file__).resolve().parent
DATA = ('content/results.json', 'content/catalogue.json')
PAGES = ('codes', 'protocols', 'systems', 'papers')
GENERATED = ('docs/lookup.js', *(f'docs/{name}.html' for name in PAGES))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(item):
    return hashlib.sha256(json.dumps(item, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def key(title):
    return re.sub(r'[\W_]', '', title.casefold())


def require(test, message):
    if not test:
        raise ValueError(message)


def prepare(items, reviews, rows, catalogue):
    require(isinstance(items, list) and isinstance(reviews, list), 'Expected two JSON arrays')
    known = {re.sub(r'v\d+$', '', row['arxiv']) for row in rows}
    titles = {key(row['title']): row['arxiv'] for row in rows}
    dois = {doi.casefold(): aid for aid, (_, doi) in catalogue['references'].items() if doi}
    seen_ids = {row['id'] for row in rows}
    metadata, decisions, fingerprints = {}, {}, {}
    for review in reviews:
        rid = review['id']
        require(rid not in decisions and review['decision'] in ('approve', 'hold', 'reject'),
                f'Duplicate or invalid decision for {rid}')
        require(isinstance(review['evidence'], str) and review['evidence'].strip(), f'Missing evidence for {rid}')
        decisions[rid] = review
    accepted = []
    for item in items:
        require(set(item) == {'row', 'version', 'doi', 'aliases'}, 'Unexpected candidate fields')
        row, ver, doi, aliases = (item[k] for k in ('row', 'version', 'doi', 'aliases'))
        require(validate([row]) == [row], 'Normalise the candidate before review')
        rid, aid = row['id'], row['arxiv']
        require(rid not in fingerprints, f'Duplicate candidate {rid}')
        fingerprints[rid] = digest(item)
        require(re.fullmatch(r'\d{2}(?:0[1-9]|1[0-2])\.\d{4,5}', aid) and
                row['year'] == 2000 + int(aid[:2]), f'Expected bare modern arXiv ID and original year for {rid}')
        require(re.fullmatch(r'v[1-9]\d*', ver) and ('arXiv v1' not in row['locator'] or ver == 'v1'),
                f'Check version for {rid}')
        require(isinstance(doi, str) and (not doi or re.fullmatch(r'10\.\d{4,9}/\S+', doi)), f'Invalid DOI for {rid}')
        require(isinstance(aliases, str) and not any(re.search(r'[\t\n\r\x00]', str(v))
                for v in [*row.values(), aliases, doi]), f'Invalid text for {rid}')
        require(row['kind'] in {'construction','theorem','experiment','simulation','estimate','software'},
                f'Unknown evidence type for {rid}')
        decision = decisions.get(rid)
        if decision:
            require(decision['digest'] == fingerprints[rid], f'Content changed since review for {rid}')
        status = decision['decision'] if decision else 'unreviewed'
        if aid in known:
            status = 'existing ID, check revisions separately'
        elif titles.get(key(row['title']), aid) != aid or (doi and dois.get(doi.casefold(), aid) != aid):
            status = 'possible duplicate, hold'
        print(rid, aid + ver, fingerprints[rid], status)
        if status != 'approve':
            continue
        require(rid not in seen_ids, f'Existing result ID {rid}')
        info = (row['title'], row['authors'], row['year'], ver, doi)
        require(metadata.setdefault(aid, info) == info, f'Conflicting metadata for {aid}')
        seen_ids.add(rid)
        titles[key(row['title'])] = aid
        if doi:
            dois[doi.casefold()] = aid
        accepted.append(item)
    require(not decisions.keys() - fingerprints.keys(), 'Review contains unknown IDs')
    return accepted


def build(approved, rows, catalogue, stage):
    require(not stage.exists(), 'Choose a new release path')
    with tempfile.TemporaryDirectory() as work:
        repo = Path(work)
        for f in ('build.py', 'check.py', 'test-search.cjs', 'import_review.py', 'layout.html'):
            shutil.copyfile(ROOT/f, repo/f)
        for folder in ('content', 'docs'):
            shutil.copytree(ROOT/folder, repo/folder)
        for item in approved:
            row = item['row']
            rows.append(row)
            catalogue['references'][row['arxiv']] = [item['version'], item['doi']]
            if item['aliases']:
                catalogue['aliases'][row['id']] = item['aliases']
        for name, value in zip(DATA, (validate(rows), catalogue)):
            (repo/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        for script in ('build.py', 'check.py'):
            subprocess.run([sys.executable, '-B', script], cwd=repo, check=True)
        subprocess.run(['node', 'test-search.cjs'], cwd=repo, check=True)
        for file in (repo/'docs').glob('*.html'):
            if 'docs/'+file.name not in GENERATED:
                require(file.read_bytes() == (ROOT/'docs'/file.name).read_bytes(), 'Unexpected page diff '+file.name)
        lookup = (repo/'docs/lookup.js').read_text(encoding='utf-8')
        entries = json.loads(lookup.removeprefix('ftqcLookup(').removesuffix(')'))
        indexed = {entry[0].split('#result-')[-1]: entry[4] for entry in entries}
        require(len(entries) == len(rows) and indexed == {r['id']:r['arxiv'] for r in rows}, 'Index mismatch')
        papers = (repo/'docs/papers.html').read_text(encoding='utf-8')
        for item in approved:
            row = item['row']
            require(f'id="{row["arxiv"]}"' in papers and '#result-'+row['id']+'"' in papers, 'Missing citation')
        stage.mkdir(parents=True)
        for name in DATA + GENERATED:
            if (repo/name).read_bytes() != (ROOT/name).read_bytes():
                (stage/name).parent.mkdir(exist_ok=True)
                shutil.copyfile(repo/name, stage/name)
                print('stage', name)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('candidates', type=Path)
    cli.add_argument('--reviews', type=Path)
    cli.add_argument('--stage', type=Path)
    args = cli.parse_args()
    require(bool(args.reviews) == bool(args.stage), 'Supply --reviews and --stage together')
    rows, catalogue = (read(ROOT/name) for name in DATA)
    approved = prepare(read(args.candidates), read(args.reviews) if args.reviews else [], rows, catalogue)
    if approved:
        build(approved, rows, catalogue, args.stage)
    else:
        print('No approved additions. Nothing staged.')
