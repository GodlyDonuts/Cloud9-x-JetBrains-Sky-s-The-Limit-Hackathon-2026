import { portrait } from './map.js'
import { link, video } from './proof.js'
import { modelView, stressView, settings, readInputs, formula } from './infernal-model.js'
import { practice, sheet, protocol, entry, readTrial, notes } from './infernal-practice.js'

const clip = (t) => video('iFmz2yFuQbw', t)
const eventLog = 'https://gol.gg/game/stats/83599/page-timeline/'
const film = [
  {
    clock: '24:16',
    at: 13230,
    name: 'Mid lane',
    title: 'The first time <em>Vi falls.</em>',
    status: 'Tactical kills Yike',
    label: 'Mid fight',
    description:
      'Tactical’s Kalista gets the kill on Yike’s Vi near mid. Ten minutes later, the same two champions meet at Infernal Drake.',
    cue: 'The broadcast banner at 24:17 credits Tactical with killing Yike. The event log gives 24:16.',
  },
  {
    clock: '34:05',
    at: 13819,
    name: 'Resurrection',
    title: 'Can you finish <em>before Vi returns?</em>',
    hp: 3716,
    status: 'Vi is resurrecting',
    label: 'Infernal Drake',
    description:
      'Cloud9 has three drakes. One more gives them soul. Vi is coming back at the pit mouth. Make the call for Cloud9.',
    cue: 'The level-15 jungler is resurrecting beside the 3,716 HP drake. The four-second timer is already running. We cannot read how much time remains.',
  },
  {
    clock: '34:09',
    at: 13824,
    name: 'Carry down',
    title: 'Take Rend <em>away.</em>',
    hp: null,
    status: 'Tactical falls',
    label: 'Fight at the pit',
    description:
      'Vi is back. Tactical dies. Cloud9 can no longer count on a new Rend from Kalista. Kyeahoo also dies in this logged second.',
    cue: 'Observer footage shows Vi reappearing at the pit, then the Kalista shutdown. Both deaths are listed at 34:09. Spell order within the second is unresolved.',
  },
  {
    clock: '34:16',
    at: 13831,
    name: 'Last approach',
    title: 'Still <em>402 HP</em> short.',
    hp: 1802,
    status: 'No new Rend',
    label: 'Infernal Drake',
    description:
      'The drake shows about 1,802 HP. Even with a fully upgraded 1,400 Smite, Cloud9 still needs 402 more damage. Vi is back.',
    cue: '1,802 is a health-bar reading. The 402 difference assumes a ready 1,400 Smite. We have no exact spell readiness or range data.',
  },
  {
    clock: '34:17',
    at: 13836,
    name: 'The steal',
    title: 'Vi steals <em>Infernal.</em>',
    status: 'Yike takes the drake',
    label: 'Three drakes each',
    description:
      'Karmine Corp denies Cloud9 soul. The log credits Yike. It cannot tell us which spell secured the drake, or whether another call would have worked.',
    cue: 'At 34:21 the red-side steal banner shows Vi and Infernal Drake. The event log credits Yike at 34:17. KC reaches three drakes.',
  },
]
const calls = [
  ['Finish', 'Commit Kalista and Wukong to the drake.'],
  ['Turn', 'Stop hitting and contest the entrance.'],
  ['Give', 'Leave together and preserve the next setup.'],
]
const label = (t) => `<span class="inLabel">${t}</span>`
const num = (n) => n.toLocaleString('en-US')
function mast(s, ctx) {
  const { button, icon } = ctx
  const chapter = s.page
  const titles = [
    'The second life <em>of Vi.</em>',
    'Calibrate the <em>finish.</em>',
    'One call, <em>two trials.</em>',
    'The margin <em>for error.</em>',
  ]
  const group = (team, cs) =>
    `<div><strong>${team}</strong>${cs.map((c) => `<span title="${c}">${portrait(c)}<span class="srOnly">${c}</span></span>`).join('')}</div>`
  return `<div class="inTop">
    <div class="inkDate">Worlds 2026<i></i>Game 2<i></i>Patch 26.20</div>
    <div class="inTools">
      <a href="#returns">${icon('arrow', 15)} Draft replay</a>
      ${button('inSources', icon('book', 16) + ' Observer notes', 'plain')}
      ${button('inReset', icon('reset', 15) + ' Replay', 'plain')}
    </div>
  </div>
  <div class="inTitle"><h1>${titles[chapter]}</h1>
   <div class="inRoster" role="group" aria-label="Played lineups by role">
    ${group('Cloud9', ['Camille', 'Wukong', 'Akali', 'Kalista', 'Renata Glasc'])}
    <em>vs</em>
    ${group('KC', ['Jayce', 'Vi', 'Cassiopeia', 'Varus', "Vel'Koz"])}
   </div>
  </div>`
}

function scene(s, ctx) {
  const { button, icon } = ctx
  const b = s.frame,
    r = film[b]
  const locked = s.call === null
  const panelTitle = b === 1 && !locked ? 'The clock <em>is running.</em>' : r.title
  const text =
    b === 1 && !locked
      ? 'The four-second resurrection starts on trigger. At this freeze, some of it is already gone. No fresh kill is credited for triggering it.'
      : r.description
  const move = (index, t, style = 'inPrimary') => button('inFrame', t + ' ' + icon('arrow', 19), style, index)
  const choices = `<div class="inChoices">${calls.map(([name, detail], i) => button('inCall', `<span><b>${name}</b><small>${detail}</small></span>${icon('arrow', 20)}`, 'plain', i)).join('')}</div>`
  const selected = s.call >= 0 ? calls[s.call]?.[0] : null
  const next =
    b === 0
      ? move(1, 'Go to the pit')
      : b === 1 && locked
        ? choices
        : b === 4
          ? button('inModel', 'Test the finish ' + icon('arrow', 17), 'inPrimary', '0')
          : move(b + 1, b === 1 ? 'Four seconds later' : b === 2 ? 'Check the dragon' : 'Who gets it?')
  const art = b === 0 ? 'board.webp' : 'infernal.webp'
  return `<div class="inSpread">
    <div class="inPicture ${b === 0 ? 'inMid' : ''}">
      <img src="${art}" alt="${b === 0 ? 'Illustrated Rift overview' : 'Bronze Infernal Drake on a model of the pit'}">
      <div class="inClock">${label('Observer · Game clock')}<strong>${r.clock}</strong></div>
      ${b !== 0 ? `<div class="inCount">${label('Drakes taken')}<div>C9 <strong>3</strong> <em>/</em> <strong>${b === 4 ? '3' : '2'}</strong> KC</div></div>` : ''}
      <div class="inStack">${label(r.label)}<strong>${r.hp ? num(r.hp) + ' <i>HP</i>' : r.status}</strong></div>
      ${r.hp ? `<span class="inStatus">${portrait(b === 1 ? 'Vi' : 'Kalista')}${r.status}</span>` : ''}
      <div class="inArtNote">Illustrated relief　/　No player coordinates</div>
    </div>
    <section class="inPaper">
      ${label(b === 1 && locked ? 'Your call　/　Cloud9' : b === 3 ? 'Observed HP　/　Modelled gap' : 'Observed　/　' + r.clock)}
      <h2>${panelTitle}</h2>
      <p>${text}</p>
      ${selected && b > 0 ? `<p class="inCallLine">Your call　<b>${selected}</b>　·　${['Check the damage and Vi’s access.', 'Name who keeps Vi out of range.', 'Check the exit and the cost of giving.'][s.call]}</p>` : ''}
      ${next}
      ${b === 1 && locked ? button('inSkip', 'Reveal without choosing', 'plain inSkip') : ''}
    </section>
  </div>
  <div class="inStrip">
    ${film
      .map((f, i) => {
        const shown = !locked || i <= 1
        const content = `<span>${f.clock}</span><b>${shown ? f.name : 'Hidden'}</b>`
        return shown
          ? `<button class="plain" data-do="inFrame" data-val="${i}" aria-pressed="${b === i}">${content}</button>`
          : `<span>${content}</span>`
      })
      .join('')}
  </div>
  <div class="inBottom"><div>${link(clip(r.at), 'Official broadcast · ' + r.clock)} ${button('inSources', 'Read the evidence', 'plain')}</div>
    <div>${!locked && b > 1 && b !== 4 ? move(4, 'See the outcome', 'plain') : ''} ${button('inModel', (locked ? 'Skip to damage test ' : 'Damage test ') + icon('arrow', 16), 'plain', b === 3 ? 1 : 0)}</div>
  </div>`
}
function sources(s, ctx) {
  return `<div class="inNotes">
    ${label('Karmine Corp × Cloud9　/　15 October 2026')}
    <p>Manual readings of the LoL Esports Latinoamérica broadcast. Observer visibility can differ from each player’s. The painted board identifies the objective. It supplies no positions or ranges.</p>
    ${film
      .slice(0, s.call === null ? 2 : 5)
      .map((r) => `<h3 class="subhead">${link(clip(r.at), r.clock + ' · ' + r.name)}</h3><p>${r.cue}</p>`)
      .join('')}
    ${s.call === null ? '<p>The remaining film notes open after your call.</p>' : `<p>Cross-check against the ${link(eventLog, 'event timeline')}. An ${link('https://news.zhibo8.com/game/2026-10-16/6ad0568815502native.htm', 'independent recap')} describes a clean wipe. The broadcast and log also show a KC death. We leave the detail of the proposed Bailout interaction unresolved.</p>`}
    <h3 class="subhead">Timing and spell limits</h3>
    <p>${link('https://wiki.leagueoflegends.com/en-us/Guardian_Angel', 'Guardian Angel')} has a four-second resurrection. A ${link('https://wiki.leagueoflegends.com/en-us/Resuscitate', 'resurrection')} grants no takedown. A ${link('https://wiki.leagueoflegends.com/en-us/Summoner_spells', 'knockup or stun')} alone cannot rule out Smite. Check sight, range, charge and other burst in a controlled session.</p>
    <p>See <code>docs/INFERNAL.md</code> for the exact evidence boundary. No footage, audio or frames are packaged.</p>
    ${s.call !== null ? ctx.button('inFormula', 'Open the calculation ' + ctx.icon('arrow', 16), 'primary') : ''}
   </div>`
}

export function infernalDesk({ api, active, close, focus, render, show, save, ctx }) {
  const s = { frame: 1, call: null, data: null, page: 0, log: [] }
  let serial = 0
  function paint(page, selector = '.inTitle h1') {
    const moving = s.page !== page
    close()
    s.page = page
    render()
    if (moving) window.scrollTo(0, 0)
    focus(selector, true)
  }
  async function query(opts, done) {
    const token = ++serial
    const result = await api('secure', opts)
    if (token !== serial || !active()) return
    s.data = result
    done()
  }
  const update = (opts) => query(opts, () => paint(1, '.inAnswer h2'))
  const edit = () => show('Edit assumptions', settings(s.data, ctx))
  const proof = () => show('How to read the test', formula(s.data, ctx), true)
  function act(k, v) {
    const t = s.data?.settings
    serial++
    switch (k) {
      case 'inFrame':
        s.frame = +v
        if (s.frame > 1 && s.call === null) s.call = -1
        return paint(0, '.inPaper h2')
      case 'inReset':
        s.frame = 1
        s.call = null
        s.data = null
        return paint(0)
      case 'inSources':
        return show('Observer notes', sources(s, ctx), true)
      case 'inCall':
      case 'inSkip':
        s.call = k === 'inSkip' ? -1 : +v
        s.frame = 2
        return paint(0, '.inPaper h2')
      case 'inModel':
      case 'inBack': {
        if (s.call === null) s.call = -1
        if (s.data && (k === 'inBack' || v === 'keep' || Number(v) === t.frame)) return paint(1)
        return update({ frame: Number(v) })
      }
      case 'inSample':
        if (t.frame !== +v) return update({ frame: +v })
        return
      case 'inAccess':
        return update({ ...t, access: +v === 1 })
      case 'inRaise':
        return update({ ...t, damage: s.data.nextDamage })
      case 'inBaseline':
        return update({ frame: t.frame })
      case 'inEdge':
        return update({ ...t, rend: +v })
      case 'inStress':
        s.radius = +v
        return paint(3, '[data-do=inStress][aria-pressed=true]')
      case 'inCalibrate': {
        const probe = s.data.precision.probes.find((p) => p.radius === +v)
        if (probe?.required) return query({ ...t, ...probe.required }, () => paint(3, '.inAnswer h2'))
        return
      }
      case 'inSettings':
        if (!s.data) return query({}, edit)
        return edit()
      case 'inFormula':
        if (!s.data) return query({}, proof)
        return proof()
      case 'inApply': {
        const opts = readInputs(s.data)
        if (opts) return update(opts)
        return
      }
      case 'inPractice':
        return paint(2)
      case 'inEntry':
        return show('Record a rehearsal', entry(s, ctx, +v))
      case 'inLog': {
        const record = readTrial(t.enemy)
        if (record) {
          const p = protocol(s)
          s.log.push({ ...record, setup: p.setup, initial: p.now, script: p.rows[+v].title })
          paint(2, '.inSession h2')
        }
        return
      }
      case 'inUndo':
        s.log.pop()
        return paint(2, '.inSession h2')
      case 'inSave':
        return save('metis-infernal-log.txt', notes(s))
    }
  }
  function view() {
    const body =
      s.page === 0
        ? scene(s, ctx)
        : s.page === 1
          ? modelView(s.data, ctx)
          : s.page === 3
            ? stressView(s.data, s.radius, ctx)
            : practice(s, ctx)
    return `<article class="inRoom">${mast(s, ctx)}${body}</article>${s.page === 2 ? sheet(s) : ''}`
  }
  return { view, act }
}
