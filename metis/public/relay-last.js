// A playable commitment test. Both teams see the draft in full. Before
// 20 only the tested Cloud9 call is hidden. No likelihood is assigned.
import { pastFor } from './relay-recall.js'
import { clockCase } from './relay-clock.js'
import { artOrder, at, certificate, isExample, resolve } from './relay-response.js'
import { calls, compare, flags } from './relay-budget.js'
import {
  caps,
  rule,
  champ,
  icon,
  title,
  pair,
  count,
  lead,
  phrase,
  plain,
  cta,
  next,
  chevron,
  diamond,
  redo,
  face,
  sourceNames,
  modeTitle,
  link,
  caption,
} from './relay-ui.js'

export const brief = (view) => {
  const { five } = view
  if (!five) return 'No assignment meets the draft rules.'
  const word = (m) => (m === 'river' ? 'fight river' : 'play side')
  const neutral = word(five.base)
  const start = neutral[0].toUpperCase() + neutral.slice(1)
  if (five.commit && !five.hits) return 'The fixed call fails against every remaining pick.'
  if (!five.hits) return 'Neither call passes against any remaining pick.'
  if (five.lost.length)
    return (
      start +
      (five.flip.length ? ' unless they show ' + phrase(five.flip) + '. Then ' + word(five.other) : '') +
      '. No answer to ' +
      phrase(five.lost) +
      '.'
    )
  if (!five.flip.length) return start + ' against every remaining pick.'
  return 'If Liquid take ' + phrase(five.flip) + ', ' + word(five.other) + '. Otherwise, ' + neutral + '.'
}
function setup(view) {
  const { call, fail, last, row } = view
  if (call === 'open') return ['Their pick.', 'Your call.']
  if (fail && (call === 'react' || call === 'wall')) return ['Both calls', 'fail.']
  if (fail) return [title(last) + ' stops', row.mode === 'river' ? 'the fight.' : 'the split.']
  if (calls.includes(call))
    return [row.mode === 'river' ? 'River holds' : 'Side holds', 'vs ' + title(last) + '.']
  return [title(last) + '?', row.mode === 'river' ? 'Fight river.' : 'Play side.']
}
function headline(view) {
  const phrases = setup(view)
  const size = Math.max(...phrases.map((x) => x.length))
  return lead(
    `<span class="rlAnswer${size > 13 ? ' rlWideWord' : size > 11 ? ' rlLongWord' : ''}">${phrases[0]}<br><em>${phrases[1]}</em></span>`,
  )
}
const entries = (n) => (n === 1 ? '1 entry' : n + ' entries')
const joined = (champions) => champions.map(title).join(' + ') || 'None'
function reason(s, view) {
  const { call, five, last, row, fail } = view
  const { mapping: m } = five
  const line = s.line
  const seat = row.a
  const foe = line.enemies[last].tools
  const trial = line.trials[row.trial]
  const result = compare(trial, seat, foe, s.plan)
  const locked = 'Cloud9’s five are locked. '
  if (call === 'open') {
    if (!five.can.length)
      return 'No call on this five fits the practice settings. Change the lineup or revisit the assumptions.'
    const jungle = five.lasts.every((n) => line.enemies[n].seats.every((x) => x.Jungle === n))
    if (five.can.length !== 2)
      return (
        locked +
        'Test ' +
        modeTitle[five.base].toLowerCase() +
        ' against ' +
        count(five.lasts, 'remaining pick') +
        '. This lineup has only one eligible call.'
      )
    return (
      locked +
      (jungle ? 'Liquid still needs a jungler. ' : 'Liquid still has one pick. ') +
      'Bring five to river or let ' +
      title(five.side.a.solo) +
      ' push alone?'
    )
  }
  if (!result.eligible)
    return 'Your practice settings rule out this assignment. Inspect the other lineups or change the settings.'
  if (
    fail &&
    call === 'react' &&
    five.can.length === 2 &&
    line.case === 'pin' &&
    last === 'Poppy' &&
    isExample(line) &&
    !s.plan.tests.length
  ) {
    const all = view.rows.every((x) => x.lost.includes(last))
    return (
      'A Poppy wall stun gives Liquid a third entry against two exits. She can still stop the river fight.' +
      (all ? ' All ' + view.rows.length + ' instructions fail.' : '')
    )
  }
  if (
    call === 'rule' &&
    !fail &&
    five.side?.ready &&
    !five.side.lost.includes(last) &&
    five.river?.ready &&
    !five.river.lost.includes(last)
  ) {
    return (
      'Either call works. To keep one rule for all orders, ' +
      (row.mode === 'river'
        ? 'bring ' + title(m.Top) + ' to river. Stagger the two entries.'
        : 'let ' + title(seat.solo) + ' push. Keep the four together.')
    )
  }
  if (
    (call === 'react' || call === 'rule') &&
    !fail &&
    five.flip.length === 1 &&
    five.hits === five.lasts.length &&
    five.flip.includes(last) &&
    !s.plan.tests.length &&
    seat.holder === 'Taliyah' &&
    seat.mover === 'Taliyah'
  )
    return (
      title(seat.solo) +
      ' pushes. Loki clears mid, then rotates with Shove ready. Against every other pick, bring five to river.'
    )
  if (row.mode === 'river') {
    if (fail) {
      if (result.start.length < 2)
        return (
          'Cloud9 needs two ways to start the fight. Only ' +
          (result.start.length ? title(result.start[0]) + ' qualifies.' : 'one or fewer remain.')
        )
      return (
        joined(foe.reset) +
        ' can stop ' +
        joined(result.start) +
        '. Cloud9 has no spare entry or edge in backline threats.'
      )
    }
    const edge = result.start.length > foe.reset.length
    const why = edge
      ? joined(result.start) +
        ' give Cloud9 ' +
        result.start.length +
        ' entries against ' +
        count(foe.reset.length, 'reset') +
        '.'
      : count(result.reach.length, 'backline threat') +
        ' against ' +
        count(foe.anchor.length, 'frontliner') +
        '.'
    return why + ' Bring ' + title(m.Top) + ' to river and stagger the engage.'
  }
  if (fail)
    return (
      entries(foe.start.length) +
      ' from ' +
      joined(foe.start) +
      '. The four have ' +
      count(result.reset.length, 'exit') +
      '. Can the carry get out?'
    )
  return (
    title(seat.solo) +
    ' keeps pushing. ' +
    (result.reset.length
      ? joined(result.reset) + ' cover ' + entries(foe.start.length) + '. '
      : 'Liquid has no credited entry. ') +
    (seat.holder === seat.mover ? title(seat.holder) + ' must clear and rotate.' : 'Keep the four together.')
  )
}

// Each of the large diamonds is one legal remaining champion. The
// engraving is indexed in the same order as the portraits below.
function dial(names, choice, view) {
  const { five, call } = view
  const ticks = names
    .map((n, i) => {
      const angle = names.length === 1 ? 0 : (154 * i) / (names.length - 1) - 77
      const bad = at(five, n, call).lost.includes(n)
      const state = n === choice ? 'lit' : !choice ? '' : bad ? 'danger' : 'safe'
      return `<g class="${state}" transform="rotate(${angle} 340 338)"><path d="M340 12l6 10-6 10-6-10z"/><path d="M340 36v8"/></g>`
    })
    .join('')
  return `<svg class="rlHalo" viewBox="0 0 680 430" fill="none" aria-hidden="true">
   <circle cx="340" cy="338" r="324" opacity=".47"/>
   <circle cx="340" cy="338" r="317" opacity=".78"/>
   <circle cx="340" cy="338" r="309" stroke-dasharray="1 5" opacity=".75" stroke-width="4.5"/>
   <circle cx="340" cy="338" r="300" stroke-width="1.6"/>
   ${ticks}
   <path d="M4 338h32m608 0h32M340 0v14" opacity=".9"/>
  </svg>`
}
const focus = {
  "K'Sante": [23, 21, 0, 142],
  Gnar: [80, 34, -48, 160],
  Poppy: [75, 24],
  Vi: [76, 19],
  Wukong: [64, 25],
  Naafiri: [62, 28],
  Qiyana: [73, 22],
  Pantheon: [60, 22],
  Shyvana: [52, 20],
}
function art(ctx, view, names) {
  const { call, last, five } = view
  const open = call === 'open'
  const choice = open ? null : last
  const slots = open ? names.slice(0, 2) : [last]
  const halves = slots.length === 2
  const panels = slots
    .map((n) => {
      const [x, y, top, height] = focus[n] || [55, 30]
      const crop =
        top == null
          ? ''
          : ';--image-shift:' +
            (halves ? top : n === 'Gnar' ? -34 : 0) +
            '%;--image-height:' +
            (halves ? height : 134) +
            '%'
      const image = `<span class="rlCanvasArt" style="--focal:${x}% ${y}%${crop}">${face(n)}</span>`
      const label = `<span class="rlEngraving">${title(n)} ${open ? next : ''}</span>`
      return open
        ? ctx.button('rlOppose', image + label, 'plain rlSubject', n)
        : `<div class="rlSubject">${image}${label}</div>`
    })
    .join('')
  const limit = names.length
  const current = calls.includes(call) ? five[call] : five
  return `<div class="rlPortraits">
 <div class="rlOrrery">
 <div class="rlVault ${halves ? 'rlDiptych' : ''}">${panels}${halves ? `<span class="rlDivision">${diamond}</span>` : ''}</div>
 ${dial(names, choice, view)}
 </div>
 <div class="rlMedal">
 ${open ? `${caps('Liquid　 /　 Last pick')}<span>${count(limit, 'choice')}</span>` : `${caps(calls.includes(call) ? 'Fixed call' : call === 'rule' ? 'Team rule' : 'Late call')}<span>${current.hits} <em>/</em> ${limit} <small>covered</small></span>`}
 </div></div>`
}
function action(ctx, s, view) {
  const { five, call, fail, last, row } = view
  const fixed = calls.includes(call)
  if (!five.can.length) return cta(ctx, 'rlSettings', 'Review tests')
  if (call === 'open') return cta(ctx, 'rlChooseCall', 'Wait for last pick', 'react')
  if (fixed && fail && !five.lost.includes(last)) return cta(ctx, 'rlWait', 'Wait for last pick', last)
  if (!fixed && s.line.case === 'signal' && last === 'Poppy' && row.mode === 'side' && !fail)
    return cta(ctx, 'rlBlock', 'Let Poppy pin', 'pin')
  if (!fixed && s.line.case === 'pin' && last === 'Poppy' && fail)
    return cta(ctx, 'rlBlock', 'Remove the pin', 'signal')
  return cta(ctx, 'rlOnMap', fail ? 'Test the failure' : 'On the Rift')
}
function alternatives(ctx, s, view) {
  const { five, call } = view
  const open = call === 'open'
  const buttons = calls
    .filter((m) => five[m]?.ready || call === m)
    .map(
      (m) =>
        `<button class="plain" data-do="rlChooseCall" data-val="${m}" aria-pressed="${call === m}">${modeTitle[m]}</button>`,
    )
  if (!five.can.length) return ''
  if (!open)
    buttons.push(
      `<button class="plain" data-do="rlWait" data-val="${view.last}" aria-pressed="${call === 'react' || call === 'rule'}">${call === 'rule' ? 'Rule' : 'Wait'}</button>`,
    )
  return `<div class="rlEither">${caps(open ? 'Call now' : 'Call')}<div>${buttons.join('')}</div>${open ? '' : plain(ctx, 'rlChooseCall', redo + '<span class="srOnly">Hide last pick</span>', 'open')}</div>`
}
function finishers(ctx, view, names) {
  const { call, five, last } = view
  const open = call === 'open'
  const selected = names
    .map((n) => {
      const r = at(five, n, call)
      const bad = r.lost.includes(n)
      const mark = open ? '' : bad ? 'Gap' : r.mode === 'river' ? 'River' : 'Side'
      return `<button class="plain rlRespond" data-do="rlOppose" data-val="${n}" aria-pressed="${!open && last === n}">${icon(n)}<span>${title(n)}${mark ? `<small class="${bad ? 'rlBad' : ''}">${mark}</small>` : ''}</span></button>`
    })
    .join('')
  return `<div class="rlLastSet" style="--per-line:${Math.min(7, names.length < 8 ? names.length : Math.ceil(names.length / 2))}" role="group" aria-label="Choose Liquid’s last pick">${selected}</div>`
}
export function locked(ctx, s, v) {
  const { five } = v
  const squad = s.data.roles
    .map((role, i) => {
      const n = five.mapping[role],
        player = s.data.players.Cloud9[i]
      return plain(
        ctx,
        'rlStarts',
        icon(n) + `<span><small>${player}</small>${title(n)}</span>`,
        player + '|' + n,
        'rlLock',
      )
    })
    .join('')
  return `<div class="rlLockRail"><div>${caps('Cloud9　 /　 Locked')}${plain(ctx, 'rlLineups', count(v.lineups.length, 'lineup') + ' ' + chevron)}</div>${squad}${plain(ctx, 'rlBoard', 'Full draft ' + chevron)}</div>`
}
export function lastPick(ctx, s) {
  const view = resolve(s)
  const { five, call } = view
  const d = s.line
  if (!five)
    return `<section class="rlEmpty">${rule('Liquid　 /　 ' + title(d.fourth || d.third))}${lead('No <em>lineup.</em>')}<p>There is no eligible assignment. Change a ban or pick in the draft tree.</p><div class="rlActions">${cta(ctx, 'rlPage', 'Draft tree', 1)}${plain(ctx, 'rlPickSignal', 'Load the Sejuani study ' + next)}</div></section>`
  const names = artOrder(five.lasts)
  const open = call === 'open'
  const prior = open ? null : pastFor(s, view.last)
  const defaultStudy = isExample(d)
  const sealed = d.case === 'pin'
  const model = d.case === 'signal' || sealed
  const activeClock = clockCase(d)
  const settings = s.plan.tests.map((k) => flags[k][0])
  if (s.plan.veto.length) settings.push(count(s.plan.veto.length, 'veto'))
  const link = plain(ctx, 'rlLineups', (open ? 'All lineups' : 'See the proof') + ' ' + next)
  return `<section class="rlLastScene rlCanvas">
 <div class="rlOpera">
  <div class="rlStanza">
    ${rule('Turn 20　 /　 After Liquid’s ' + title(d.fourth))}
    <div aria-live="polite" aria-atomic="true">${headline(view)}<p>${reason(s, view)}</p></div>
    ${alternatives(ctx, s, view)}
    <div class="rlDecision">${prior?.annotated && !view.fail ? cta(ctx, 'rlFilm', 'See April tape') : action(ctx, s, view)}${open && defaultStudy ? plain(ctx, 'rlMSI', 'MSI evidence ' + chevron) : link}</div>
    ${prior ? `<div class="rlMetBefore">${plain(ctx, 'rlOpponents', 'Closest opponent · ' + prior.top.overlap + '/5 picks ' + chevron)}</div>` : ''}
  </div>
  <div class="rlLocket">${art(ctx, view, names)}${finishers(ctx, view, names)}</div>
 </div>
 ${locked(ctx, s, view)}
 <div class="rlLastFoot">
 ${plain(ctx, 'rlPage', ctx.icon('back', 17) + ' ' + (defaultStudy ? 'Sejuani vs Gragas' : 'Edit draft'), 1)}
 ${activeClock ? plain(ctx, 'rlClockRules', sourceNames[d.case] + ' ' + chevron) : model ? plain(ctx, 'rlBlock', 'Poppy wall stun　' + (sealed ? 'On' : 'Off') + ' ' + ctx.icon('swap', 16), sealed ? 'signal' : 'pin') : plain(ctx, 'rlPosition', sourceNames[d.case] + ' ' + chevron)}
 ${activeClock ? plain(ctx, 'rlRecall', 'All orders ' + next) : !defaultStudy ? plain(ctx, 'rlPickSignal', 'Load Sejuani ' + next) : plain(ctx, 'rlClock', 'Why these bans? ' + chevron)}
 ${plain(ctx, 'rlSettings', ctx.icon('settings', 16) + (settings.join(' · ') || 'Assumptions'))}
 ${plain(ctx, 'rlOnMap', 'The Rift ' + next)}
 </div></section>`
}

export function proof(ctx, s) {
  const v = resolve(s)
  if (!v.five) return ''
  const { five, index, lineups, complete, fixed } = v
  const test = certificate(v)
  const unchanged = !(s.plan.tests.length || s.plan.veto.length)
  const game = test?.doubles.length && five.hits === five.lasts.length
  const pairNames = game && test.doubles[0].map(title)
  const refute = !test
    ? 'No assignment meets the practice settings.'
    : test.single.length
      ? 'Liquid can answer every fixed instruction with ' + phrase(test.single) + '.'
      : test.doubles.length
        ? pair(test.doubles[0]) + ' between them refute every fixed instruction. No one last does.'
        : fixed.length
          ? 'At least one instruction covers all remaining picks on its own.'
          : 'No single champion or pair refutes every eligible instruction across the common last picks.'
  const chances = game
    ? `<details><summary>What if Cloud9 hides its call?</summary><p>Imagine choosing at the same time. If Liquid mixes equally between ${pairNames[0]} and ${pairNames[1]}, no fixed instruction can cover more than half. If Cloud9 secretly mixes river and side equally on ${pair(five.pair)}, at least one covers each remaining pick. The value is exactly ½ for this coverage test. Actual play gives Cloud9 the last pick’s name for free.</p>
 <p>Minimum pairs of counters　${test.doubles.map(pair).join('　·　')}</p></details>`
    : ''
  const grade = (q) => (q?.ready ? q.hits + ' / ' + q.lasts.length : '—')
  const rows = lineups
    .map(
      (
        f,
        i,
      ) => `<button class="plain rlCompare" data-do="rlReady" data-val="${i}" aria-pressed="${index === i}">
 <span>${f.pair.map(icon).join('')}<span>${pair(f.pair)}<small>${title(f.mapping.Top)} top　·　${title(f.mapping.Jungle)} jungle　·　${title(f.mapping.Mid)} mid</small></span></span>
 ${calls.map((m) => `<span>${grade(f[m])}</span>`).join('')}<b>${f.can.length ? f.hits + ' / ' + f.lasts.length : '—'}</b></button>`,
    )
    .join('')
  const race = artOrder(five.lasts)
    .map(
      (n) =>
        `<button class="plain rlCompare rlByPick" data-do="rlWitnessLast" data-val="${n}">${champ(n)}${calls.map((m) => `<span>${!five[m]?.ready ? '—' : five[m].lost.includes(n) ? 'Fails' : 'Holds'}</span>`).join('')}<b>${five.lost.includes(n) ? 'Gap' : at(five, n, five.read ? 'rule' : 'react').mode === 'river' ? 'River' : 'Side'}</b></button>`,
    )
    .join('')
  const eligible = test?.rows.length || 0
  const columns = (first) =>
    `<div class="rlCompare rlCompareHead"><span>${first}</span><span>River</span><span>Side</span><span>Wait</span></div>`
  return `<div class="rlPaper">
 ${rule('Last pick　 /　 ' + title(s.line.fourth) + ' fourth')}
 <h3>${pair(five.pair)}<em>.</em></h3>
 <p><b>${brief(v)}</b> These are tests of available tools. They cannot tell us who wins a fight.</p>
 ${columns('Liquid last')}${race}
 <p><b>${fixed.length} of ${eligible} fixed instructions</b> cover every reply. ${complete.length} of ${lineups.length} lineups do so if the call can wait. ${refute}</p>
 ${chances}
 <h4>Change the five</h4>
 <p>Each score counts supported last picks. A dash means no eligible assignment. Select a lineup to lock its roles and try both calls.</p>
 ${columns('Cloud9 finish')}${rows}
 <p>${caption(s.line.case)} ${unchanged ? '' : 'Your practice edits apply here.'}</p>
 <details><summary>How the comparison works</summary><p>Each eligible instruction fixes all assignments, including who clears, rotates and plays away. We pair one assignment per call on identical player picks. We prefer complete cover, then fewer uncovered picks and a shorter list of exceptions. A single champion can occur in more than one role. The available last picks can change when you deny Liquid a champion.</p>
 <p>The large diamonds on the dial follow the row of portraits from left to right. After the reveal, copper marks a gap and gold marks an answer.</p></details>
 <div class="rlActions">${plain(ctx, 'rlSettings', 'Change assumptions ' + chevron)}${plain(ctx, 'rlBoard', 'All turns ' + next)}</div></div>`
}
export function clockDialog(ctx, s) {
  const d = s.line
  const pin = d.case === 'pin'
  const covered = d.guarantees.react
  const seq = d.path
  return `<div class="rlPaper">${rule('Sejuani　 /　 Gragas at 12')}
 <h3>When to <em>commit.</em></h3>
 <p>Keep the first ten June actions. Cloud9 takes Sejuani. Liquid replies with Gragas. Can Cloud9 keep one usable call against every later ban and pick?</p>
 <div class="rlProofRow"><span>Decide before Liquid’s last</span><b>${d.guarantees.either ? 'Yes' : 'No'}</b></div>
 <div class="rlProofRow"><span>Lock roles, wait for the last</span><b>${covered ? 'Yes' : 'No'}</b></div>
 <p>${pin ? 'A usable Poppy wall stun breaks even the late guarantee.' : 'With a late call Cloud9 has an answer to all ' + (d.available.length * (d.available.length - 2)).toLocaleString('en-US') + ' ordered Liquid ban histories. The plan can change when Liquid bans. An early commitment cannot cover them all.'} These counts use the draft rules before any practice edits.</p>
 <p><b>Try to beat the bans.</b> Choose an action below. The solver plays the rest.</p>
 ${seq.map(({ turn, chosen, holds }, i) => `<div class="rlProofRow"><span>${turn}　${i % 2 ? 'C9' : 'TL'}</span>${plain(ctx, 'rlPickBan', champ(chosen) + chevron, i)}<span>${i % 2 ? count(holds.length, 'safe ban') : holds.includes(chosen) ? 'Answerable' : 'Forces gap'}</span></div>`).join('')}
 ${!pin ? `<p>At turn 15, banning Taliyah instead of Kennen forces a different reply. If Liquid reveals jungle fourth, Cloud9 can often decide earlier.</p><div class="rlActions">${plain(ctx, 'rlSetBan', 'Try Taliyah ' + next, '2|Taliyah')}${plain(ctx, 'rlPickFourth', 'Change Liquid fourth ' + chevron)}</div>` : ''}
 <p>${caption(d.case)} Josedeodo’s one 2026 Poppy start came alongside Quid’s Taliyah while Yeon and CoreJJ were on Liquid. ${link('https://gol.gg/game/stats/79527/page-fullstats/', 'MSI vs T1')}</p>
 <p>${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Poppy.json', 'Heroic Charge')} stuns on terrain. Can Poppy use your Taliyah wall? A ${link('https://www.mobafire.com/league-of-legends/build/26-21-the-poppy-support-encyclopedia-eleven-years-of-knowledge-613177', 'specialist guide')} lists walls from either team. Verify in practice on the intended patch.</p>
 <div class="rlActions">${cta(ctx, 'rlBlock', pin ? 'Remove the pin' : 'Let Poppy pin', pin ? 'signal' : 'pin')}${plain(ctx, 'rlPage', 'See the tree ' + next, 1)}</div>
 </div>`
}

export function observedLast(ctx) {
  return `<div class="rlPaper">${rule('Observed　 /　 MSI 2026　 /　 28 June')}
 <h3>Liquid took Poppy <em>last.</em></h3>
 <p>Against T1 in game two, Josedeodo got Poppy after T1 showed both solo lane Ambessa and jungle Vi. Yeon and CoreJJ played alongside him. Liquid lost.</p>
 ${[
   ['17', 'Liquid', 'Rumble'],
   ['18', 'T1', 'Vi'],
   ['19', 'T1', 'Ambessa'],
   ['20', 'Liquid', 'Poppy'],
 ]
   .map(([i, club, n]) => `<div class="rlProofRow"><span>${i}　${club}</span>${champ(n)}</div>`)
   .join('')}
 <p>${link('https://pem.lol/msi/2026/matches/t1-vs-team-liquid-2026-06-28?game=2', 'Draft order')}　${link('https://gol.gg/game/stats/79527/page-fullstats/', 'Lineups')}　${link('https://www.youtube.com/watch?v=EhYA11W1qAI', 'Match video')}</p>
 <p>Quid’s Taliyah was on Poppy’s team. This one start on 26.13 shows the pick was available to Josedeodo. It tells us little about future priority and cannot establish a stun against an enemy wall.</p>
 ${rule('Proposed　 /　 June 13 draft　 /　 26.11')}
 <h4>Switch sides.</h4><p>Give Poppy to the same jungler. Now put Yeon, CoreJJ and a Taliyah wall across from him. Can the four retreat before Jax has to come back?</p>
 <div class="rlActions">${cta(ctx, 'rlWait', 'Face Poppy', 'Poppy')}${plain(ctx, 'rlStarts', 'Josedeodo’s starts ' + next, 'Josedeodo|Poppy')}</div>
 </div>`
}
