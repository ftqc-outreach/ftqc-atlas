const panel = document.querySelector('#search')
const field = panel.querySelector('input')
const output = panel.querySelector('ul')
const index = JSON.parse(document.querySelector('#catalogue').textContent)
const normalise = text => text.toLowerCase().replace(/[-‐‑–]/g, ' ')

function update() {
  const words = normalise(field.value).trim().split(/\s+/)
  const matches = index.filter(entry =>
    words.every(word => normalise(entry.join(' ')).includes(word)))
  output.replaceChildren()
  for (const [url, title, section] of matches) {
    const item = document.createElement('li')
    const link = document.createElement('a')
    link.href = url
    link.textContent = title
    const parent = document.createElement('small')
    parent.textContent = section
    link.append(parent)
    link.addEventListener('click', () => panel.close())
    item.append(link)
    output.append(item)
  }
  panel.querySelector('[role=status]').textContent = matches.length
    ? '' : 'No matches. Try a topic such as “spacetime” or “prepare”.'
}
function openSearch() {
  if (panel.open) return
  field.value = ''
  update()
  panel.showModal()
  field.focus()
}
document.querySelector('#find').addEventListener('click', openSearch)
panel.querySelector('button').addEventListener('click', () => panel.close())
panel.addEventListener('click', e => { if (e.target === panel) panel.close() })
field.addEventListener('input', update)
field.addEventListener('keydown', e => {
  if (e.key === 'Enter') output.querySelector('a')?.click()
})
document.addEventListener('keydown', e => {
  if (e.key === '/' && !panel.open && !e.metaKey && !e.ctrlKey && !e.altKey) {
    e.preventDefault()
    openSearch()
  }
})
