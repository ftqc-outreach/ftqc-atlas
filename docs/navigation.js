// Native disclosures also work by keyboard or touch, even before JS loads.
const menus = [...document.querySelectorAll('.masthead details')]
let leaveTimer
function dismiss(except) {
  clearTimeout(leaveTimer)
  for (const menu of menus) if (menu !== except) menu.open = false
}
for (const menu of menus) {
  const trigger = menu.querySelector('summary')
  const links = [...menu.querySelectorAll('a')]
  // A click after a mouse hover follows the layer link. Touch toggles the menu.
  trigger.onclick = event => {
    if (event.pointerType === 'mouse' && menu.open) {
      event.preventDefault()
      links[0].click()
    }
  }
  menu.onpointerenter = event => {
    if (event.pointerType !== 'mouse') return
    dismiss(menu)
    menu.open = true
  }
  menu.onpointerleave = event => {
    if (event.pointerType === 'mouse') leaveTimer = setTimeout(() => { menu.open = false }, 160)
  }
  menu.ontoggle = () => { if (menu.open) dismiss(menu) }
  menu.onkeydown = event => {
    const key = event.key
    if (key === 'Escape' && menu.open) {
      event.preventDefault()
      menu.open = false
      trigger.focus()
    }
    if (key !== 'ArrowDown' && key !== 'ArrowUp') return
    event.preventDefault()
    menu.open = true
    const index = links.indexOf(event.target)
    const next = index < 0 ? (key === 'ArrowDown' ? 0 : -1) : index + (key === 'ArrowDown' ? 1 : -1)
    links[(next + links.length) % links.length].focus()
  }
}
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && !event.target.closest('.masthead details')) dismiss()
  if (event.key === '/') dismiss()
})
document.addEventListener('focusin', event => dismiss(event.target.closest('.masthead details')))
document.addEventListener('click', event => {
  if (!event.target.closest('.masthead summary')) dismiss()
})
// The old home-page anchor now opens the separate overview.
if (location.hash === '#atlas' && document.querySelector('.enter')) location.replace(document.querySelector('.enter').href)

// The optional blue comparison is available only through the preview URL.
const preview = new URLSearchParams(location.search)
if (preview.has('blues') && document.querySelector('.hero')) {
  const choices = {blend:'渐变', ink:'墨蓝', prussian:'普鲁士蓝', iris:'靛蓝', slate:'雾蓝灰', original:'宝蓝'}
  const picker = document.createElement('div')
  picker.className = 'palette'
  picker.setAttribute('role','group')
  picker.setAttribute('aria-label','选择天空配色')
  picker.lang = 'zh-CN'
  function select(key) {
    document.documentElement.dataset.blue = key
    for (const b of picker.children) b.setAttribute('aria-pressed', b.value === key)
  }
  for (const [key,label] of Object.entries(choices)) {
    const b = document.createElement('button')
    b.value = key
    b.dataset.blue = key
    b.textContent = label
    b.onclick = () => select(key)
    picker.append(b)
  }
  document.querySelector('.hero').append(picker)
  select(Object.hasOwn(choices,preview.get('blues')) ? preview.get('blues') : 'blend')
}
