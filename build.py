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
index = [*topics.values(), ('connections.html', feature, 'Connections'), ('papers.html', 'Papers', 'Index')]
index += [(s['id']+'.html', s['name'], 'Research areas', s['summary']) for s in sections]
for aid, rows in papers.items():
    for row in rows:
        index.append((destination(row), row['heading'], topics[row['primary']][1], row['authors']))
    paper = rows[0]
    index.append(('papers.html#'+aid, paper['title'], f"{paper['authors']} · {paper['year']}",
                  ' '.join(row['heading'] for row in rows)))


def page(slug, title, description, body):
    home = slug == 'index'
    menu = [(s['id'], s['name']) for s in sections] + [('about', 'About')]
    links = []
    for key, name in menu:
        current = ' aria-current="page"' if key == slug else ''
        links.append(f'<a href="{key}.html"{current}>{h(name)}</a>')
    html = layout.substitute(
        title=h(title if home else title+' · FTQC Atlas'), description=h(description),
        layout='cover' if home else 'inside', navigation=''.join(links), body=body,
        index=json.dumps(index, ensure_ascii=False).replace('<', r'\u003c'))
    (SITE / (slug+'.html')).write_text(html, encoding='utf-8')


def mast(title, lead):
    return f'''<div class="pagehead"><div class="wrap">
      <a class="wordmark" href="index.html">FTQC <i>Atlas</i></a>
      <h1>{h(title)}</h1><p>{h(lead)}</p></div></div>'''


def column(section):
    url = section['id'] + '.html'
    links = ''.join(f'<li><a href="{topics[t][0]}">{h(name)}</a></li>'
                    for t, name, _ in section['topics'])
    return f'''<section><h3><a href="{url}">{section["name"]}</a></h3>
        <p>{h(section["summary"])}</p><ul>{links}</ul></section>'''


page('index', 'FTQC Atlas', 'Fault-tolerant quantum computing research across codes, protocols and systems.', f'''
  <section class="hero" aria-labelledby="heading">
    <img class="vista" alt="" fetchpriority="high" src="valley-1672.webp"
      srcset="valley-1672.webp 1672w, valley-3840.webp 3840w"
      sizes="(max-aspect-ratio: 1/1) 145vw, (max-aspect-ratio: 16/9) 178vh, 100vw">
    <div class="hero-copy">
      <h1 id="heading">FTQC <i>Atlas</i></h1>
      <p>Fault-tolerant quantum computing</p>
      <a class="enter" href="#atlas">Explore the atlas</a>
    </div>
  </section>
  <div class="wrap contents" id="atlas" tabindex="-1">
    <div class="section-title"><h2>Research areas</h2><a class="text-link" href="papers.html">Paper index</a></div>
    <div class="columns">{''.join(map(column, sections))}</div>
    <aside><span>Connections</span><a href="connections.html">{feature}</a></aside>
  </div>''')


def result(row):
    return f'''<article id="result-{row['id']}">
       <span>{row['year']} · {h(row['kind'].capitalize())}</span>
       <h3>{h(row['heading'])}</h3>
       <p>{h(row['statement'])}</p><p>{h(row['scope'])}</p>
       <a href="papers.html#{h(row['arxiv'])}">{h(row['authors'])}, {h(row['title'])}</a>
       <small>{h(row['locator'])}</small>
    </article>'''


def result_link(row):
    return f'<li><a href="{destination(row)}">{h(row["heading"])}</a></li>'


def topic_row(key, title, text):
    entries = ''.join(map(result, by_topic[key]))
    if related[key]:
        links = ''.join(map(result_link, related[key]))
        entries += f'<div class="related"><h3>Related results</h3><ul>{links}</ul></div>'
    return f'''<section id="{key}" class="topic">
      <h2><a href="#{key}">{h(title)}</a></h2>
      <div><p>{h(text)}</p>{entries}</div></section>'''


for layer in sections:
    title, summary = layer['name'], layer['summary']
    rows = ''.join(topic_row(*t) for t in layer['topics'])
    page(layer['id'], title, summary, mast(title, summary) +
         f'<div class="wrap topics">{rows}</div>')


def publication(aid, rows):
    paper = rows[0]
    links = ''.join(map(result_link, rows))
    return f'''<article id="{h(aid)}">
      <span>{paper['year']} · {h(paper['authors'])}</span>
      <h2><a href="https://arxiv.org/abs/{h(aid)}">{h(paper['title'])}</a></h2>
      <ul>{links}</ul></article>'''


note = 'The first set of references is under review. Papers will appear here with links to their research areas.'
catalogue = ''.join(publication(aid, rows) for aid, rows in papers.items())
page('papers', 'Papers', 'A bibliography of fault-tolerant quantum computing research from 1996 onwards.',
     mast('Papers', 'Literature from 1996 onwards.') +
     '<div class="wrap papers">' + (catalogue or f'<p>{note}</p>') +
     '<a class="text-link" href="index.html#atlas">Browse research areas</a></div>')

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
