// A document carries only its topic links. Load the research index on search.
function clean(value) {
  return value.toLowerCase().normalize('NFKD').replace(/\p{M}/gu, '')
    .replace(/https?:\/\/(?:www\.)?(?:arxiv\.org\/(?:abs|pdf)|doi\.org)\/|arxiv:|\.pdf\b/g,' ')
    .replace(/(\d{4}\.\d{4,5}|\/\d{7})v\d+\b/g,'$1')
    .replace(/[^a-z0-9]+/g,' ').trim()
    .replaceAll('colour','color').replaceAll('stabiliser','stabilizer')
    .replaceAll('optimisation','optimization').replaceAll('optimise','optimize')
    .replace(/\bquantum ldpc\b/g,'qldpc').replace(/\bspace time\b/g,'spacetime')
    .replace(/\bdynamic codes?\b/g,'dynamical codes')
}

function prepare(rows) {
  return rows.map(([url, label, caption, keys, id]) => ({
    url, label, caption, id,
    title: clean(label), keywords: clean(keys), paper: clean(keys.split('\t')[1] || ''),
    text: clean([label, caption, keys, id].join(' '))
  }))
}

function find(rows, input) {
  const q = clean(input)
  if (!q) return []
  const terms = q.split(' ')
  const hits = []
  for (const row of rows) {
    if (!terms.every(t => t.length < 3 ? (' '+row.text+' ').includes(' '+t+' ') : row.text.includes(t))) continue
    const rank = row.paper === q ? 9 : row.title === q ? 8 : row.title.startsWith(q) && !/\d/.test(row.id) ? 7 :
      row.keywords.startsWith(q+' ') ? 6 : row.title.startsWith(q) ? 5 :
      row.title.includes(q) ? 4 : row.keywords.includes(q) ? 3 :
      terms.every(t => row.title.includes(t)) ? 2 : 1
    hits.push({row, rank})
  }
  hits.sort((a,b) => b.rank - a.rank)
  const seen = new Set()
  return hits.filter(({row}) => {
    if (seen.has(row.id)) return false
    seen.add(row.id)
    return true
  }).map(hit => hit.row)
}

function start() {
  const dialog = document.querySelector('#search')
  const field = dialog.querySelector('input')
  const status = dialog.querySelector('[role=status]')
  const list = dialog.querySelector('ul')
  const openButton = document.querySelector('#find')
  const base = prepare(JSON.parse(document.querySelector('#catalogue').textContent))
  const offline = document.querySelector('#offline-data')
  let rows, loading = false, batch = 6

  function update() {
    const query = field.value.trim()
    const matches = query ? find(rows || base, query) : base.slice(0, 3)
    const fragment = document.createDocumentFragment()
    for (const r of matches.slice(0, batch)) {
      const item = document.createElement('li')
      const a = document.createElement('a')
      a.href = r.url
      a.textContent = r.label
      const hint = document.createElement('small')
      hint.textContent = r.caption
      a.append(hint)
      item.append(a)
      fragment.append(item)
    }
    if (matches.length > batch) {
      const item = document.createElement('li')
      const more = document.createElement('button')
      more.textContent = 'Show more'
      more.onclick = () => {
        const previous = batch
        batch += 6
        update()
        list.querySelectorAll('a')[previous]?.focus()
      }
      item.append(more)
      fragment.append(item)
    }
    list.replaceChildren(fragment)
    status.textContent = !query ? '' : loading ? 'Searching…' :
      !rows ? 'Paper search unavailable. Browse the research areas.' :
      matches.length ? '' : 'No matches. Try a topic, surname or arXiv ID.'
  }

  function ready(data) {
    rows = base.concat(prepare(data))
    loading = false
    update()
  }

  function open() {
    if (dialog.open) return
    field.value = ''
    list.scrollTop = 0
    batch = 6
    update()
    dialog.showModal()
    field.focus()
    if (rows || loading) return
    if (offline) return ready(JSON.parse(offline.textContent))
    loading = true
    const script = document.createElement('script')
    script.src = dialog.dataset.lookup || 'lookup.js?v=3'
    window.ftqcLookup = ready
    script.onerror = () => { loading = false; update(); script.remove() }
    document.head.append(script)
  }

  openButton.onclick = open
  dialog.querySelector('.search-bar button').onclick = () => dialog.close()
  dialog.onclick = e => {
    const link = e.target.closest('a')
    if (e.target === dialog || link) dialog.close()
  }
  // Following the same fragment again does not fire hashchange.
  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    if (event.target.closest('a')?.href === location.href) reveal()
  })
  field.oninput = () => { batch = 6; list.scrollTop = 0; update() }
  field.onkeydown = e => {
    if (e.isComposing) return
    if (e.key === 'Enter' && field.value.trim() && !loading) list.querySelector('a')?.click()
    if (e.key === 'ArrowDown') { e.preventDefault(); list.querySelector('a')?.focus() }
  }
  document.addEventListener('keydown', e => {
    if (e.key === '/' && !dialog.open && !e.altKey && !e.metaKey && !e.ctrlKey) {
      e.preventDefault()
      open()
    }
  })
  function reveal() {
    // On first load the browser may assign :target only after deferred scripts run.
    const entry = document.getElementById(location.hash.slice(1))
    if (entry?.matches('article, details')) {
      for (let node = entry; node; node = node.parentElement) {
        if (node.tagName === 'DETAILS') node.open = true
      }
      const detail = entry.querySelector(':scope > details')
      if (detail) detail.open = true
      entry.scrollIntoView({block:'start'})
    }
  }
  window.addEventListener('hashchange', reveal)
  reveal()
}

if (typeof document !== 'undefined') start()
if (typeof module !== 'undefined') module.exports = {prepare, find}
