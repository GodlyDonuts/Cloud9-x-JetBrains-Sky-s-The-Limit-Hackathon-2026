// The local lab and the single-file study share the same UI and focus management.
const $ = (s) => document.querySelector(s)
const main = $('#main'),
  dialog = $('#drawer'),
  status = $('#status')
const esc = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
const date = (d) =>
  new Date(d.slice(0, 10) + 'T12:00Z').toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  })
const roles = {
  Top: 'M4 18V4H18L14 8H8V14Z M11 11H20V20H11Z',
  Jungle: 'M12 21Q4 17 3 7L9 13 7 3 12 10 17 3 15 13 21 7Q20 17 12 21Z',
  Mid: 'M4 15 15 4H20V9L9 20H4Z M4 9V4H9 M15 20H20V15',
  Bot: 'M6 20H20V6L16 10V16H10Z M4 4H13V13H4Z',
  Support: 'M2 6L12 10 22 6 18 12 14 13 12 21 10 13 6 12Z M12 3L14 5 12 7 10 5Z',
}
const icons = {
  ...roles,
  arrow: 'M4 12H20M14 6 20 12 14 18',
  down: 'M5 9 12 16 19 9',
  close: 'M5 5 19 19 M19 5 5 19',
  reset: 'M3 11a9 9 0 1 1 2 7M3 4V11H10',
  settings: 'M3 7H12 M16 7H21 M3 17H7 M11 17H21 M12 4V10H16V4Z M7 14V20H11V14Z',
  target: 'M12 2V7 M12 17V22 M2 12H7 M17 12H22 M20 12A8 8 0 1 1 4 12 8 8 0 1 1 20 12Z',
  book: 'M4 4H20V20H4Z M8 4V20 M11 9H17 M11 13H16',
  swap: 'M3 7H20L16 3 M21 17H4L8 21',
  back: 'M20 12H4L10 6M4 12L10 18',
}
const icon = (name, size = 18) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.6"><path d="${icons[name]}"/></svg>`
const button = (action, label, cls = '', value = '') =>
  `<button class="${cls}" data-do="${action}" data-val="${esc(value)}">${label}</button>`
const choices = (values, selected) =>
  values.map((x) => `<option ${x === selected ? 'selected' : ''}>${esc(x)}</option>`).join('')
let tipTimer
function notify(message = '') {
  clearTimeout(tipTimer)
  status.textContent = message
  if (message) tipTimer = setTimeout(() => (status.textContent = ''), 4200)
}
function focusHeading(target, scroll = false) {
  if (!target) return
  target.tabIndex = -1
  target.focus({ preventScroll: true })
  const box = target.getBoundingClientRect()
  if (scroll && (box.top < 0 || box.bottom > innerHeight)) target.scrollIntoView({ block: 'center' })
}
function restoreFocus(root) {
  const active = document.activeElement
  if (!root.contains(active)) return () => {}
  const id = active.id,
    trigger = active.dataset.do,
    value = active.dataset.val
  return () => {
    const match = id
      ? root.querySelector('#' + CSS.escape(id))
      : trigger
        ? [...root.querySelectorAll('[data-do]')].find(
            (b) => b.dataset.do === trigger && b.dataset.val === value && !b.disabled,
          )
        : null
    if (match) match.focus({ preventScroll: true })
    else if (active.matches('button,input,select')) focusHeading(root.querySelector('h2,h1'))
  }
}
function show(title, html, large = false) {
  const restore = restoreFocus(dialog)
  const old = $('#dialogTitle')?.textContent
  dialog.className = large ? 'wide' : ''
  dialog.innerHTML = `<div class="dialoghead"><h2 id="dialogTitle">${title}</h2><button class="plain" data-do="close" aria-label="Close">${icon('close', 24)}</button></div><div class="dialogbody">${html}</div>`
  if (!dialog.open) dialog.showModal()
  else if (old === title) restore()
  else focusHeading($('#dialogTitle'))
  dialog.scrollTop = 0
}
function downloadText(name, content) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([content], { type: 'text/plain' }))
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}

export {
  $,
  main,
  dialog,
  esc,
  date,
  icon,
  button,
  choices,
  notify,
  focusHeading,
  restoreFocus,
  show,
  downloadText,
}
