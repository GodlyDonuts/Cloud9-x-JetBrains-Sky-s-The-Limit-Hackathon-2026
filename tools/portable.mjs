// The file edition mounts the same desk as run.py. Each answer is computed
// locally and the only external navigation is a reader opening a source link.
import { relayDesk } from '../metis/public/relay.js'
import { embedAssets, decodeBytes, asset } from '../metis/public/asset.js'
import {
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
} from '../metis/public/shell.js'
import { createRelayApi } from './portable-solver.mjs'

function unpack(id) {
  const element = document.getElementById(id)
  const result = element.textContent
  element.remove()
  return result
}

function mount(study) {
  const solve = createRelayApi(study)
  const credits = JSON.parse(unpack('licenses'))
  function guide() {
    const files = Object.entries(credits)
      .map(
        ([title, body]) =>
          `<details><summary>${esc(title)}</summary><pre style="white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.55 var(--ui)">${esc(body)}</pre></details>`,
      )
      .join('')
    return `<div class="rlPaper">
    <div class="rlKicker">MĒTIS　 /　 Offline edition</div>
    <h3>The missing <em>ban.</em></h3>
    <p>Take Cloud9’s seat against Team Liquid. The draft starts in June 2026. Both sides have their announced 2027 rosters. Every change from the played game is a model exercise.</p>
    <p><b>01　The ban</b>　A link joins two champions Liquid could pick together. Cut all eight with only two bans. If you get stuck, rewind the draft.</p>
    <p><b>Decision clock</b>　Open the clock from the first chapter. Compare calling before and after Liquid’s final pick. Ban a champion, test a draft order or change how K’Sante can fight.</p>
    <p><b>Attack the bans</b>　On the clock select <b>Wait one pick</b>, then <b>Can Liquid stop us?</b> Try Taliyah. Return and choose <b>Deny Poppy</b> to test a new priority.</p>
    <p><b>02　Draft tree</b>　Change either third pick, any ban or the role evidence. Select a fourth pick to see which plans survive <em>every</em> supported last pick.</p>
    <p><b>03　Last pick</b>　Start an alternate opening with Sejuani. Lock the five, call early and let Liquid try to beat it. Then wait for their last pick.</p>
    <p><b>Wall test</b>　On the Rift, try Taliyah mid against Poppy. Rotate the wall, widen Poppy’s possible starting area and find a backstep for both players. This is a synthetic setup. Record a rep only after an in-client test.</p>
    <p><b>April tape</b>　After the Pantheon ban face Poppy fourth and K’Sante last. Step between eight observations. The markers show approximate zones from a different game. Video links are optional.</p>
    <p><b>04　The Rift</b>　Rehearse a call. Withhold a spell to see how it breaks. These are proposed steps, with no claim about a fight’s outcome.</p>
    <p><b>05　Practice</b>　Set a lineup budget. Choose a missed call to find another lineup. Print the coach sheet or save a replay.</p>
    <p>All five chapters run in this file. Keep it to reopen saved positions. Staff notes stay in this tab until you close or reload it. Export the journal to keep them. Source links open online only when you follow them.</p>
    <details><summary>Full research archive</summary><p>The separate source package includes the Fearless series room, historical scouting, match studies and independent checks. Extract it, then start <code>python3 run.py</code> from its folder.</p></details>
    <h4>Data and art</h4>
    <p>The embedded match tables are filtered and normalized from the open sources credited below, under CC BY-SA 4.0. Champion artwork and Map 11 are unmodified Riot Games Data Dragon assets. The relief models and instruments are original to MĒTIS.</p>
    ${files}</div>`
  }

  const desk = relayDesk({
    api: async (name, payload) => {
      if (name !== 'relay') throw Error('This study is only in the research archive.')
      return solve(payload)
    },
    active: () => true,
    ctx: { button, icon, esc, date, choices, guide },
    save: downloadText,
    notify,
    render,
    show,
    focus: (selector) => focusHeading(main.querySelector(selector)),
    close: () => dialog.close(),
  })
  function render() {
    const restore = restoreFocus(main)
    main.innerHTML = desk.view()
    restore()
  }
  document.addEventListener('click', (event) => {
    const target = event.target.closest('[data-do]')
    if (target) {
      if (target.dataset.do === 'close') dialog.close()
      else
        desk.act(target.dataset.do, target.dataset.val).catch((err) => {
          console.error(err)
          notify(err.message)
        })
    }
    if (event.target === dialog && event.clientX < dialog.getBoundingClientRect().left) dialog.close()
  })
  $('.skip').addEventListener('click', (event) => {
    event.preventDefault()
    main.focus()
  })
  window.addEventListener('hashchange', () => {
    notify()
    dialog.close()
    render()
    window.scrollTo(0, 0)
    focusHeading(main.querySelector('h1,h2') || main)
  })
  render()
}

async function openStudy() {
  embedAssets(JSON.parse(unpack('illustrations')), unpack)
  document.documentElement.style.setProperty('--relief-image', `url(${asset('survey.webp')})`)
  const bytes = decodeBytes(unpack('study'))
  const input = new Blob([bytes]).stream()
  const decoded = input.pipeThrough(new DecompressionStream('deflate'))
  mount(await new Response(decoded).json())
}

openStudy().catch((error) => {
  console.error(error)
  main.textContent =
    'This copy could not open. Use a current browser, or run python3 run.py in the full source package.'
})
