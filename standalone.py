"""Bundle the current static build as one portable, offline HTML file."""
from base64 import b64encode
from pathlib import Path
import re
import sys

dist = Path(__file__).resolve().parent / 'docs'
home = (dist / 'index.html').read_text(encoding='utf-8')
pages = [dist / 'index.html', *sorted(p for p in dist.glob('*.html') if p.stem != 'index')]
views = []
for path in pages:
    body = path.read_text(encoding='utf-8').split('<main id="main">', 1)[1].split('</main>', 1)[0]
    views.append(f'<div class="view" id="{path.stem}">{body}</div>')

# Every topic and citation already has its own unique anchor across the atlas.
home = home.split('<main id="main">', 1)[0] + '<main id="main">' + ''.join(views) + '</main>' + home.split('</main>', 1)[1]
lookup = (dist / 'lookup.js').read_text(encoding='utf-8').removeprefix('ftqcLookup(').removesuffix(')')
home = home.replace('</body>', '<script type="application/json" id="offline-data">'+lookup+'</script></body>')
home = re.sub(r'"([a-z]+)\.html(?:#([^"]+))?"', lambda m: '"#' + (m[2] or m[1]) + '"', home)
styles = (dist / 'atlas.css').read_text(encoding='utf-8') + """
.view {display:none}
.view:target, .view:has(:target), main:not(:has(.view:target,.view :target)) #index {display:block}
@supports not selector(:has(*)) { .view {display:block} }
"""
home = home.replace('<script defer src="navigation.js"></script>', '')
script = (dist / 'navigation.js').read_text(encoding='utf-8') + '\n' + (dist / 'search.js').read_text(encoding='utf-8') + """
function markPage() {
  const view = document.querySelector('.view:target,.view:has(:target)') || document.querySelector('#index')
  const home = view.id === 'index'
  document.title = home ? 'FTQC Atlas' : view.querySelector('h1').textContent + ' · FTQC Atlas'
  document.body.className = home ? 'cover' : 'inside'
  for (const link of document.querySelectorAll('.masthead nav a')) {
    if (link.hash === '#' + view.id) link.setAttribute('aria-current', 'page')
    else link.removeAttribute('aria-current')
  }
}
addEventListener('hashchange', markPage)
markPage()
"""
font = b64encode((dist / 'dm-sans.woff2').read_bytes()).decode()
license_text = (dist / 'dm-sans-OFL.txt').read_text(encoding='utf-8')
styles = styles.replace('url("dm-sans.woff2")', f'url("data:font/woff2;base64,{font}")')
home = re.sub(r'<link rel="preload" href="dm-sans\.woff2"[^>]*>', '', home)
home = re.sub(r'<link rel="stylesheet" href="atlas\.css(?:\?[^"]*)?">',
              lambda _: f'<style>/* {license_text} */\n{styles}</style>', home)
home = home.replace('<script defer src="search.js?v=4"></script>', '').replace('</body>', '<script>'+script+'</script></body>')
home = re.sub(r'<picture>.+?</picture>', '<picture><source media="(max-aspect-ratio: 6/5)" srcset="morning-portrait.webp">'
              '<img class="vista" alt="" src="valley-1672.webp"></picture>', home, flags=re.S)
for file in dist.iterdir():
    if file.suffix not in ('.svg', '.webp'):
        continue
    mime = 'svg+xml' if file.suffix == '.svg' else 'webp'
    home = home.replace(file.name + '?v=2', file.name).replace(file.name, f'data:image/{mime};base64,'+b64encode(file.read_bytes()).decode())
Path(sys.argv[1]).write_text(home, encoding='utf-8')
