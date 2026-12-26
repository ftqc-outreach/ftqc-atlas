"""Generate the Atlas with Python 3 and no third-party dependencies."""
from collections import defaultdict
from html import escape as h
import json
from pathlib import Path
from string import Template

from import_review import validate

ROOT = Path(__file__).resolve().parent
SITE = ROOT / 'docs'
layout = Template((ROOT / 'layout.html').read_text(encoding='utf-8'))


def section(layer):
    return {'id': layer['name'].lower(), 'name': layer['name'], 'summary': layer['question'],
            'topics': [(b['id'], b['label'], b['scope']) for b in layer['branches']]}


taxonomy = json.loads((ROOT / 'content/taxonomy.json').read_text(encoding='utf-8'))
sections = [section(layer) for layer in taxonomy]
results = validate(json.loads((ROOT / 'content/results.json').read_text(encoding='utf-8')))
results.sort(key=lambda r: (-r['year'], r['title'].casefold()))
topics = {key: (s['id'] + '.html#' + key, name, s['name'], text)
          for s in sections for key, name, text in s['topics']}


def destination(row):
    page = topics[row['primary']][0].split('#')[0]
    return page + '#result-' + row['id']


by_topic, related, papers = defaultdict(list), defaultdict(list), defaultdict(list)
for row in results:
    papers[row['arxiv']].append(row)
    by_topic[row['primary']].append(row)
    for topic in row['secondary']:
        related[topic].append(row)

feature = 'From Codes to Circuits and Back'
comparison = 'Teleportation, three ways'
figures = json.loads((ROOT/'content/figures.json').read_text(encoding='utf-8'))
findings = {row['id']: row for row in results}

# Adjacent results in a curated sequence link to each other in both directions.
routes = json.loads((ROOT/'content/reading.json').read_text(encoding='utf-8'))
neighbours = defaultdict(lambda: defaultdict(list))
for heading, ids in routes.items():
    if len(set(ids)) != len(ids) or len(ids) < 2:
        raise ValueError(f'Check reading list: {heading}')
    for a, b in zip(ids, ids[1:]):
        neighbours[a][heading].append(findings[b])
        neighbours[b][heading].append(findings[a])

# Small navigation index only. The paper index is fetched on first search.
catalogue = json.loads((ROOT/'content/catalogue.json').read_text(encoding='utf-8'))
leads = catalogue['highlights']
branch_terms = {'prepare':'state preparation','preserve':'quantum error correction QEC memory',
                'decode':'decoding decoder','transfer':'teleportation','transform':'logical gates',
                'programs':'compilation resource estimation','measure':'logical measurement'}
index = [(s['id']+'.html',s['name'],'Research areas',s['summary'],s['id']) for s in sections]
for key, (url, label, name, scope) in topics.items():
    index.append((url,label,name,branch_terms.get(key,'')+' '+scope,key))
index += [('explore.html','Research areas','Atlas','Overview','explore'),
          ('connections.html',feature,'Connections','','connections'),
          ('teleportation.html',comparison,'Connections','Bell measurements, Knill correction and teleported gates','teleportation'),
          ('papers.html','Papers','Index','Bibliography','papers')]


def reference(row):
    version, doi = catalogue['references'].get(row['arxiv'], ('',''))
    return ('v1' if 'arXiv v1' in row['locator'] else version), doi


def search_payload():
    priority = {rid: i for group in leads.values() for i, rid in enumerate(group)}
    priority['css-preparation-by-rewriting'] = 1
    data = []
    for row in sorted(results, key=lambda x: priority.get(x['id'],3)):
        branch = row['primary']
        # Field boundaries let search recognise a complete title without duplicating it.
        terms = '\t'.join((catalogue['aliases'].get(row['id'],''), row['title'],
                           reference(row)[1], row['kind'], branch, *row['secondary']))
        caption = f"{topics[branch][1]} · {row['authors']} · {row['year']}"
        data.append([destination(row),row['heading'],caption,terms,row['arxiv']])
    return json.dumps(data, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')


(SITE/'lookup.js').write_text('ftqcLookup('+search_payload()+')',encoding='utf-8')


def page(slug, title, description, body):
    home = slug == 'index'
    links = []
    for layer in sections:
        key, name = layer['id'], h(layer['name'])
        current = ' aria-current="page"' if key == slug else ''
        items = ''.join(f'<a href="{topics[t][0]}">{h(label)}</a>' for t, label, _ in layer['topics'])
        links.append(f'<details><summary{current}>{name}</summary><div class="dropdown">'
                     f'<a href="{key}.html">All {name.lower()}</a>{items}</div></details>')
    footer = ('<nav aria-label="Footer"><a href="explore.html">Research areas</a>'
              '<a href="papers.html">Papers</a><a href="about.html">About</a></nav>')
    if home:
        footer = ('<p class="credit origin">Inspired by '
                  '<a href="https://qc-outreach.github.io/rewrite-zoo/">Quantum Circuit Rewrite Zoo</a>.</p>')
    html = layout.substitute(
        title=h(title if home else title+' · FTQC Atlas'), description=h(description),
        layout='cover' if home else 'inside', navigation=''.join(links), body=body,
        footer=footer,
        index=json.dumps(index, ensure_ascii=False).replace('<', r'\u003c'))
    (SITE / (slug+'.html')).write_text(html, encoding='utf-8')


def mast(title, lead, extra=''):
    return f'''<div class="pagehead"><div class="wrap">
      <a class="wordmark" href="index.html">FTQC <i>Atlas</i></a>
      <h1>{h(title)}</h1><p>{h(lead)}</p>{extra}</div></div>'''


def column(section):
    url = section['id'] + '.html'
    links = ''.join(f'<li><a href="{topics[t][0]}">{h(name)}</a></li>'
                    for t, name, _ in section['topics'])
    return f'''<section><h2><a href="{url}">{section["name"]}</a></h2>
        <p>{h(section["summary"])}</p><ul>{links}</ul></section>'''


page('index', 'FTQC Atlas', 'Fault-tolerant quantum computing research across codes, protocols and systems.', f'''
  <section class="hero" aria-labelledby="heading">
    <picture>
      <source media="(max-aspect-ratio: 6/5)" type="image/avif" srcset="morning-portrait.avif">
      <source media="(max-aspect-ratio: 6/5)" srcset="morning-portrait.webp">
      <source type="image/avif" media="(min-resolution: 1.25dppx), (min-width: 1540px), (min-height: 864px)" srcset="morning-4k.avif">
      <img class="vista" alt="" fetchpriority="high" src="valley-1672.webp?v=2"
        srcset="valley-1672.webp?v=2 1672w, valley-3840.webp?v=2 3840w"
        sizes="(max-aspect-ratio: 16/9) 178vh, 100vw">
    </picture>
    <div class="hero-copy">
      <h1 id="heading">FTQC <i>Atlas</i></h1>
      <p>Fault-tolerant quantum computing</p>
      <a class="enter" href="explore.html">Explore the atlas</a>
    </div>
  </section>''')


page('explore', 'Research areas', 'Browse the three layers of FTQC Atlas.',
     mast('Research areas', 'Codes, protocols and systems in fault-tolerant quantum computing.') + f'''
  <div class="wrap contents">
    <div class="columns">{''.join(map(column, sections))}</div>
    <aside class="essays"><a href="connections.html">{feature}</a>
      <a href="teleportation.html">{comparison}</a></aside>
    <a class="text-link" href="papers.html">Paper index</a>
  </div>''')


def reading_links(rid):
    lines = []
    for theme, others in neighbours.get(rid, {}).items():
        links = ' · '.join(f'<a href="{destination(r)}">{h(r["heading"])}</a>' for r in others)
        lines.append(f'<div><b>{h(theme)}</b> {links}</div>')
    if rid in ('logical-teleportation-fidelity', 'error-correcting-teleportation', 'gate-teleportation'):
        lines.append(f'<a href="teleportation.html">{comparison} →</a>')
    return '<div class="continue">' + ''.join(lines) + '</div>' if lines else ''


def diagram(name):
    return (ROOT/'content/figures'/f'{name}.svg').read_text(encoding='utf-8')


def illustration(key):
    item = figures[key]
    source = findings[item['result']]
    if source['primary'] != key:
        raise ValueError(f'Figure and research area disagree: {key}')
    return (f'<figure class="example"><a href="#result-{source["id"]}">{diagram(key)}'
            f'<span>{h(item["label"])} <i aria-hidden="true">→</i></span></a>'
            f'<figcaption>{h(item["caption"])}</figcaption></figure>')


def result(row):
    aid = row['arxiv']
    version, _ = reference(row)
    linked = {r['id'] for group in neighbours.get(row['id'], {}).values() for r in group}
    same = [result_link(other) for other in papers[aid] if other['id'] not in linked | {row['id']}]
    links = '<p>Same paper</p><ul>'+''.join(same)+'</ul>' if same else ''
    return f'''<article class="finding" id="result-{row['id']}">
      <details><summary><strong>{h(row["heading"])}</strong> · {row["year"]}</summary>
       <span>{h(row['kind'])}</span>
       <p>{h(row['statement'])}</p><p>{h(row['scope'])}</p>
       <a href="https://arxiv.org/abs/{h(aid+version)}">{h(row['authors'])}, {h(row['title'])}</a>
       <small>{h(row['locator'])}</small>{links}{reading_links(row['id'])}
      </details></article>'''


def result_link(row):
    return f'<li><a href="{destination(row)}">{h(row["heading"])}</a></li>'


def topic_row(key, title, text):
    group = {r['id']:r for r in by_topic[key]}
    selected = [group.pop(rid) for rid in leads.get(key,[]) if rid in group]
    entries = ''.join(map(result, selected))
    if group:
        entries += (f'<details class="more"><summary>{len(group)} more {"result" if len(group) == 1 else "results"}</summary>'
                    + ''.join(map(result,group.values())) + '</details>')
    if related[key]:
        entries += ('<details class="related"><summary>Related results</summary><ul>'
                    + ''.join(map(result_link,related[key])) + '</ul></details>')
    name = f'<h2><a href="#{key}">{h(title)}</a></h2>'
    if key in figures:
        name = f'<div class="illustrated">{name}{illustration(key)}</div>'
    return f'''<section id="{key}" class="topic">
      {name}
      <div><p>{h(text)}</p>{entries}</div></section>'''


for layer in sections:
    title, summary = layer['name'], layer['summary']
    rows = ''.join(topic_row(*t) for t in layer['topics'])
    extra = ''
    if layer['id'] == 'protocols':
        extra = f'<a class="feature-link" href="teleportation.html">{comparison} →</a>'
    page(layer['id'], title, summary, mast(title, summary, extra) +
         f'<div class="wrap topics">{rows}</div>')


def publication(aid, rows):
    paper = rows[0]
    links = ''.join(map(result_link, rows))
    return f'''<article id="{h(aid)}">
      <span>{paper['year']} · {h(paper['authors'])}</span>
      <h2><a href="https://arxiv.org/abs/{h(aid)}">{h(paper['title'])}</a></h2>
      <ul>{links}</ul></article>'''


note = 'The first set of references is under review. Papers will appear here with links to their research areas.'
annual = defaultdict(list)
for aid, rows in papers.items():
    annual[rows[0]['year']].append(publication(aid, rows))
bibliography = ''.join(f'<details class="year"><summary>{year} · {len(items)} '
                       f'{"paper" if len(items)==1 else "papers"}</summary>{"".join(items)}</details>'
                       for year,items in sorted(annual.items(),reverse=True))
page('papers', 'Papers', 'A bibliography of fault-tolerant quantum computing research from 1996 onwards.',
     mast('Papers', f'{len(papers)} papers from 1996 onwards.' if papers else 'Literature from 1996 onwards.') +
     '<div class="wrap papers">' + (bibliography or f'<p>{note}</p>') +
     '<a class="text-link" href="explore.html">Browse research areas</a></div>')

page('connections', feature, 'How the role of time links codes and circuits.',
     mast(feature, 'Three perspectives on the same error-correction experiment.') + '''
     <div class="wrap reading">
       <h2>From a code to a circuit</h2>
       <p>A <a href="codes.html#static">static code</a> specifies what information a device protects.
       A <a href="protocols.html#preserve">syndrome extraction protocol</a> specifies which checks the device measures,
       in what order and how often. The same code can admit several measurement schedules.</p>
       <h2>When the schedule defines the code</h2>
       <p>In a <a href="codes.html#dynamical">dynamical code</a>, the measurement sequence itself
       can determine which logical information survives from one step to the next.</p>
       <h2>From a circuit to a code</h2>
       <p>Checks across multiple rounds can impose constraints on the measurement record.
       A <a href="codes.html#spacetime">spacetime description</a> treats time as a coordinate,
       connecting circuit faults with the information available to a <a href="protocols.html#decode">decoder</a>.</p>
     </div>''')


def role(key, drawing, result_id, title, text):
    row = findings[result_id]
    if row['primary'] != key:
        raise ValueError(f'Check topic for {result_id}')
    return (f'<section><a class="role" href="{topics[key][0]}">{topics[key][1]}</a>'
            f'<h2>{h(title)}</h2>{diagram(drawing)}<p>{text}</p>'
            f'<a class="source" href="{destination(row)}">{h(row["authors"])} · {row["year"]} →</a></section>')


page('teleportation', comparison, 'Logical transfer, Knill error correction and gate teleportation.',
     mast(comparison, 'What changes when the same Bell measurement serves three different tasks?') +
     '<div class="wrap comparison"><div class="roles">' +
     role('transfer', 'logical', 'logical-teleportation-fidelity', 'Move the state',
          'A Bell measurement consumes the input and half of a Bell pair. The two logical outcome bits '
          '<i>m</i> identify a Pauli byproduct <i>P</i><sub>m</sub> on the other half. '
          'Undoing it, or tracking it in software, recovers the logical state.') +
     role('preserve', 'knill', 'error-correcting-teleportation', 'Read the syndrome',
          'With an encoded Bell pair, the physical record <i>r</i> reveals both the logical outcomes '
          '<i>m</i> and a syndrome <i>s</i>. For correctable errors on the measured blocks, the decoder '
          'can update the Pauli frame. Errors on the output block may remain.') +
     role('transform', 'transform', 'gate-teleportation', 'Apply a gate',
          'Preparing the pair with <i>U</i> on its output half gives <i>UP</i><sub>m</sub>|ψ⟩ before correction. '
          'The correction <i>C</i><sub>m</sub> = <i>UP</i><sub>m</sub><sup>†</sup><i>U</i><sup>†</sup> '
          'can be a Clifford operation even when <i>U</i> is non-Clifford.') +
     '</div><div class="comparison-note">Solid lines carry quantum states. Dashed lines carry classical outcomes.'
     ' Each diagram shows the logical operation or block structure, omitting resource verification.</div>'
     '<p class="bridge">In their trapped-ion experiment, Ryan-Anderson et al. showed how these roles overlap. '
     'Their <a href="https://arxiv.org/pdf/2404.16728#page=6">0QEC variant</a> transfers the state and '
     'performs Knill error correction in the same teleportation step.</p>'
     '<a class="text-link" href="protocols.html">All protocols</a></div>')


page('about', 'About', 'The scope and organisation of FTQC Atlas.',
     mast('About the atlas', 'A catalogue of research in fault-tolerant quantum computing.') + '''
     <div class="wrap reading">
       <h2>Scope</h2>
       <p>FTQC Atlas brings together results from the <a href="papers.html">literature</a> from 1996 onwards.
       Each entry pairs a result with its assumptions and a reference to the original paper.</p>
       <h2>Organisation</h2>
       <p>The atlas groups <a href="codes.html">codes</a> by the role of time,
       <a href="protocols.html">protocols</a> by the task they perform and
       <a href="systems.html">systems</a> by the object of study.
       A paper can contribute several results, and one result can belong to several areas.</p>
       <p><a href="connections.html">From Codes to Circuits and Back</a> traces one such connection.</p>
     </div>''')
print(f'{len(topics)} topics, {len(results)} results, {len(papers)} papers')
