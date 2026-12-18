import { relatedOrder } from './relay-recall.js'
import { asset } from './asset.js'
import { decisionClock } from './relay-clock.js'
import {
  rule,
  caps,
  title,
  num,
  count,
  lead,
  icon,
  champ,
  face,
  plain,
  cta,
  next,
  back,
  chevron,
  sourceNames,
  caption,
  format,
  pair,
  link,
  phrase,
} from './relay-ui.js'

const anchor = "K'Sante"
const contest = 'Team Liquid'
const pickGroup = (s, team, champion) => {
  const d = s.line
  const club = team === contest ? 'S' : 'F'
  return s.data.roles.flatMap((r, i) => {
    const player = s.data.players[team][i]
    if (!d.pools[club][r].includes(champion)) return []
    return [{ name: player, role: r, starts: s.data.counts[player].champs[champion]?.[0] || 0 }]
  })
}
export const conditions = [
  'pin',
  'pin-ksante',
  'pin-init',
  'pin-top',
  'pin-both',
  'pin-shove',
  'pin-zone',
  'pin-split',
  'pin-senior',
  'pin-no-poppy',
  'signal',
]
const edits = {
  pin: 'Count K’Sante as peel. Poppy can initiate with a wall stun.',
  'pin-ksante': 'Give K’Sante an entry as well as an exit.',
  'pin-init': 'Give K’Sante an entry and take away his exit.',
  'pin-top': 'Allow Morgan’s older top role as well as jungle for Liquid.',
  'pin-both': 'Give K’Sante both jobs. Allow both Poppy roles.',
  'pin-shove': 'Taliyah has no W left for the retreat.',
  'pin-zone': 'Withhold Taliyah’s area control in the river fight.',
  'pin-split': 'Use two different players to clear mid and rotate.',
  'pin-senior': 'Exclude academy and promotion games on both rosters.',
  'pin-no-poppy': 'No older or one-start exceptions for Liquid.',
  signal: 'Poppy can disengage. No credit for a wall stun.',
}
export function clockRules(ctx, s) {
  const d = s.line
  return `<div class="rlPaper">${rule('Draft rules　 /　 One change at a time')}
 <h3>Can K’Sante <em>start?</em></h3>
 <p>Holding all 15 actions fixed, <b>${d.clock.early.length}</b> of ${d.path[3].available} bans work with the call locked before Liquid’s fifth. <b>${d.path[3].holds.length}</b> work if the call can wait. Select a test to rerun both searches.</p>
 ${conditions.map((k) => `<button class="plain rlSetting ${k === d.case ? 'active' : ''}" aria-pressed="${d.case === k}" data-do="rlClockRule" data-val="${k}"><span>${k === 'pin' ? 'Base · ' + sourceNames[k] : sourceNames[k]}<small>${edits[k]}</small></span>${k === d.case ? '<b>Active</b>' : next}</button>`).join('')}
 ${s.page === 5 ? `<div class="rlActions">${plain(ctx, 'rlClockWhy', 'How it works ' + chevron)}${plain(ctx, 'rlPressure', 'Attack the bans ' + next)}</div>` : ''}<h4>Can one champion do both jobs?</h4>
 <p>In ${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/KSante.json', 'Riot’s June spell data')}, K’Sante can pull with a charged Q and displace with W before All Out. Test him at the entrance to river. Can he turn on the four when Jax leaves? Can he instead stop Jax when all five commit? The tests ask about different situations. He never has to do both at once.</p>
 <p>Each test is relative to the base. Changes apply to both teams where relevant and reset local practice edits. Jax and Ambessa count as initiators. ${caption(d.case)}</p>
 <p>Morgan’s Poppy evidence is from 2024. Josedeodo’s 2026 sample is one game at MSI. A start is evidence of a pick, never proof of readiness.</p>
 <div class="rlActions">${plain(ctx, 'rlStarts', 'Morgan · Poppy ' + next, 'Morgan|Poppy')}${plain(ctx, 'rlStarts', 'Josedeodo · Poppy ' + next, 'Josedeodo|Poppy')}</div></div>`
}
const stage = (s) => {
  const d = s.line,
    a = d.path[3]
  const early = s.phase === 'early'
  const legal = d.available.filter((n) => !d.bans.slice(0, 3).includes(n))
  const allowed = early ? d.clock.early : a.holds
  const n = a.chosen
  return { n, early, legal, allowed, secure: allowed.includes(n), late: a.holds, short: d.clock.early }
}
const dialPlaces = {
  [anchor]: [27, 19, 135],
  Pantheon: [46, 15, 116],
  Poppy: [72, 26, 206],
  Gragas: [44, 28, 180],
  Gnar: [75, 53, 200],
  Maokai: [65, 30, 210],
  Taliyah: [61, 31, 199],
  'Xin Zhao': [48, 35, 206],
}
function instrument(ctx, s, item) {
  const { legal, allowed, early, n, secure } = item
  const count = allowed.length,
    at = legal.indexOf(n)
  const [px, py, z] = dialPlaces[n] || [56, 34, 110]
  const ticks = legal
    .map((k, i) => {
      const lit = allowed.includes(k)
      const body = `<path d="M326 54v20" class="${lit ? 'on' : ''}" />`
      return `<g transform="rotate(${(i * 360) / legal.length} 326 322)">${body}</g>`
    })
    .join('')
  return `<div class="rlTimeArt">
  <button class="plain rlWatch" data-do="rlClockNames">
    <span class="rlWatchImage" style="--fx:${px}%;--fy:${py}%;--zoom:${z}%;">${face(n)}</span>
    <img alt="" class="rlTimeBezel" draggable="false" src="${asset('decision.webp')}">
    <svg aria-hidden="true" viewBox="0 0 652 644" fill="none" class="rlTimeMarks">
      <g class="rlPips ${early ? '' : 'rlOpened'}">${ticks}</g>
      <g transform="rotate(${(at * 360) / legal.length} 326 322)">
        <path d="M326 4l10 21-10 24-10-24Z" stroke="#ffde9d" fill="#0b1320" stroke-width="1.8"/>
        <path d="M326 10l5.7 15-5.7 16-5.7-16Z" fill="${secure ? '#ffde9d' : '#fe9185'}"/>
      </g>
    </svg>
    <span class="rlTimeCount"><b>${count}</b> <i>/</i> <span>${legal.length}</span> <small>Covered bans</small></span>
    <span class="rlTimeName" style="--name-size:${Math.min(4.85, 57 / n.length)}cqw">${title(n)} ${chevron}</span><span class="srOnly">Inspect every legal ban</span>
  </button>
 </div>`
}
function headline(s, a) {
  const { n, early, allowed, secure, short, late } = a
  const gap = late.length - short.length
  if (!allowed.length)
    return [
      'No ban<br><em>holds.</em>',
      early && late.length
        ? 'Liquid can break every early call. See what changes if Cloud9 waits through the final pick.'
        : 'No single Cloud9 ban protects a call against every reply. Find a pick that defeats both plans.',
    ]
  if (early && secure && allowed.length === 1 && gap > 0)
    return [
      'Ban<br><em>' + title(n) + '?</em>',
      'If we call river or side before Liquid’s last pick, ' +
        title(n) +
        ' is the only ban that covers every reply.',
    ]
  if (early && !secure)
    return [
      'Too<br><em>early.</em>',
      'Ban ' +
        title(n) +
        ' and Liquid can break a fixed call. ' +
        (late.includes(n)
          ? 'Keep the ban and wait until their last pick to call river or side.'
          : 'Try another ban or inspect the counter.'),
    ]
  if (!early && !secure)
    return [
      'A gap<br><em>remains.</em>',
      title(n) +
        ' off the board leaves a reply that defeats both calls. ' +
        (allowed.length === 1
          ? 'Only banning ' + title(allowed[0]) + ' protects the draft.'
          : 'Choose a covered ban or try to reproduce the failure.'),
    ]
  if (!early && gap > 0) {
    const players = pickGroup(s, contest, n)
    const evidence = players.sort((a, b) => b.starts - a.starts)[0]
    return [
      gap + ' more<br><em>' + (gap === 1 ? 'choice.' : 'choices.') + '</em>',
      (short.includes(n)
        ? 'We can already ban '
        : 'Lock our five, then wait for their last pick to call the map. That frees us to ban ') +
        title(n) +
        '. ' +
        (evidence?.starts
          ? evidence.name + ' has ' + count(evidence.starts, 'start') + ' on it.'
          : 'Test the replies.'),
    ]
  }
  if (allowed.length === 1)
    return [
      'Only<br><em>' + title(n) + '.</em>',
      edits[s.line.case] + ' Even with the call delayed, only one ban keeps an answer against every reply.',
    ]
  return [
    gap === 0 ? 'No ban<br><em>gained.</em>' : 'More than<br><em>one ban.</em>',
    edits[s.line.case] +
      ' ' +
      count(allowed.length, 'ban') +
      (early ? ' cover an early call.' : ' allow the call to wait.'),
  ]
}
function history(ctx, s, item) {
  const d = s.line
  const locked = [...d.bans.slice(0, 3), item.n]
  const roles = s.data.lastSeats.filter((g) => g.team === contest)
  return `<div class="rlPrior">
  <div class="rlPairsAt"><span>${caps('11 · Cloud9')}${champ(d.opener)}</span><span>${caps('12 · Liquid')}${champ(d.third)}</span></div>
  ${locked.map((n, i) => plain(ctx, i === 3 ? 'rlClockNames' : 'rlClockChange', icon(n) + `<span>${caps(13 + i + ' · ' + (i % 2 ? 'C9' : 'TL') + ' ban')}<b>${title(n)} ${chevron}</b></span>`, i, 'rlPriorBan ' + (i === 3 ? 'current' : ''))).join('')}
  ${plain(ctx, 'rlPattern', `<span>${caps('Observed　 /　 Liquid')}<b>Top last　${roles.filter((r) => r.roles[1] === 'Top').length}/${roles.length} ${chevron}</b></span>`, '', 'rlHistoryCount')}
 </div>`
}
export function timepiece(ctx, s) {
  if (s.phase === 'program') return program(ctx, s)
  const item = stage(s)
  const { n, early, secure, late, short } = item
  const [label, body] = headline(s, item)
  const key = s.line.case
  const canWait = early && late.length > short.length && (secure || late.includes(n))
  const nextAction = canWait
    ? cta(ctx, 'rlTiming', 'Wait one pick', 'late')
    : cta(ctx, 'rlClockBan', secure ? 'Ban ' + title(n) : 'Find the counter', n)
  const sub =
    canWait && secure
      ? plain(ctx, 'rlClockBan', 'Ban ' + title(n) + ' ' + next, n)
      : plain(ctx, 'rlClockNames', 'All bans ' + chevron)
  return `<section class="rlTimeFace rlCanvas">
 <div class="rlTimeHero"><div class="rlTimeWords">
   ${rule('Turn 16　 /　 Cloud9 to ban')}
   <div aria-live="polite" aria-atomic="true">${lead(label)}<p>${body}</p></div>
   <div class="rlWhen" role="group" aria-label="Call deadline">
    <span>Commit</span>
    ${[
      ['early', 'Before last'],
      ['late', 'After last'],
    ]
      .map(
        ([k, m]) =>
          `<button class="plain" aria-pressed="${s.phase === k}" data-do="rlTiming" data-val="${k}">${m}</button>`,
      )
      .join('')}
   </div>
   <div class="rlTimeActions">${nextAction}${sub}</div>
   <div class="rlTimeModel">${plain(ctx, 'rlClockRules', ctx.icon('settings', 16) + (key === 'pin' ? 'K’Sante · peel only' : sourceNames[key]) + ' ' + chevron)}${early ? plain(ctx, 'rlClockWhy', 'How it works ' + chevron) : plain(ctx, 'rlPressure', 'Can Liquid stop us? ' + next)}</div>
 </div>
 ${instrument(ctx, s, item)}
 </div>
 ${history(ctx, s, item)}
 </section>`
}

export function namedBans(ctx, s) {
  const item = stage(s),
    { legal, allowed, n, short, late } = item
  const sorted = legal
    .map((name) => {
      const pl = pickGroup(s, contest, name)
      return {
        name,
        p: pl.sort((a, b) => b.starts - a.starts)[0],
        early: short.includes(name),
        late: late.includes(name),
      }
    })
    .sort(
      (a, b) =>
        Number(b.early) - Number(a.early) ||
        Number(b.late) - Number(a.late) ||
        (b.p?.starts ?? 0) - (a.p?.starts ?? 0),
    )
  const buttons = sorted
    .map(
      (row) =>
        `<button class="plain rlNamed" data-do="rlInspectBan" data-val="${row.name}" aria-pressed="${n === row.name}">${champ(row.name)}<span>${row.p ? row.p.name + '　' + row.p.starts : '—'}</span><span>${row.early ? 'Holds' : 'Gap'}</span><b>${row.late ? 'Holds' : 'Gap'}</b></button>`,
    )
    .join('')
  return `<div class="rlPaper">${rule('Cloud9　 /　 Turn 16')}
 <h3>${allowed.length} of ${legal.length} <em>covered.</em></h3>
 <p>Preview any ban. With the five locked, “Before” commits to a call before Liquid picks last. “After” lets the instruction change after the reveal.</p>
 <p>Starts use the 2026 sample and show the most recorded Liquid player in the allowed roles. A dash means no eligible player in this exercise. Many legal bans do nothing. The priority of a target remains a staff decision.</p>
 <div class="rlNamed head"><span>Ban</span><span>Starts</span><span>Before</span><span>After</span></div>
 ${buttons}
 </div>`
}

const teamRows = (s, name = contest) => s.data.lastSeats.filter((g) => g.team === name)
export function pattern(ctx, s, filter = '') {
  const [team = 'S', first = '', last = ''] = filter ? filter.split('|') : []
  const name = team === 'F' ? 'Cloud9' : contest
  const group = teamRows(s, name)
  const roles = s.data.roles
  const cells = (a, b) => group.filter((g) => (!a || g.roles[0] === a) && (!b || g.roles[1] === b))
  const selected = cells(first, last)
  const ordered = cells('Jungle', 'Top')
  const reverse = cells('Top', 'Jungle')
  const tag = (f, n, label) =>
    `<button data-do="rlPattern" data-val="${team}|${f}|${n}" class="plain" aria-pressed="${first === f && last === n}">${label}</button>`
  const cell = (a, b) => {
    const matches = cells(a, b)
    const text = (a || 'All') + ' fourth and ' + (b || 'all') + ' last · ' + matches.length
    return `<button class="plain ${a && b ? (matches.length >= 6 ? 'many' : '') : 'sum'}" aria-label="${text}" data-do="rlPattern" data-val="${team}|${a}|${b}" aria-pressed="${a === first && b === last}" style="--amount:${matches.length >= 6 ? Math.min(100, 46 + 4 * matches.length) : 7 * matches.length}%">${a === b && a ? '–' : matches.length}</button>`
  }
  return `<div class="rlPaper">${rule('Observed　 /　 Second selection　 /　 2026')}
 <h3>${cells('', 'Top').length} / ${group.length} <em>top last.</em></h3>
 <div class="rlActions">${plain(ctx, 'rlPattern', 'Team Liquid ' + next, 'S||')}${plain(ctx, 'rlPattern', 'Cloud9 ' + next, 'F||')}</div>
 <p>${name} saved jungle and top for the last two picks on ${count(ordered.length + reverse.length, 'map')}. Jungle came first in <b>${ordered.length} of ${ordered.length + reverse.length}</b>. Top came first in ${reverse.length}. These are roles at game start.</p>
 <div class="rlRoleHeat">
  <span>17 ↓　20 →</span>${[...roles, 'All'].map((r) => `<span>${r}</span>`).join('')}
  ${[...roles, ''].map((a) => `<span>${a || 'All'}</span>` + [...roles, ''].map((b) => cell(a, b)).join('')).join('')}
 </div>
 <p>Select a count to see every contributing pick. Rows show the fourth pick. Columns show the last.</p>
 <div class="rlRoleFilters">${tag('', '', 'All maps')}${tag('Jungle', 'Top', 'Jungle then top')}${tag('', 'Jungle', 'Jungle last')}</div>
 <p><b>${first || 'Any role'} → ${last || 'any role'}</b>　/　${count(selected.length, 'map')}</p>
 ${selected.map((g) => `<div class="rlProofRow rlPastSeat"><span>${g.day} · ${g.league}<small>vs ${g.vs} · G${g.game}</small></span>${champ(g.actions[16])}${champ(g.actions[19])}</div>`).join('')}
 <p>Public team and player files from ${link('https://chaincc.lol/free/data', 'ChainCC')}. All second-selection drafts for each team in the January–October sample. Roles and prior teams changed. This is not a forecast of draft order.</p>
 </div>`
}
export function rationale(ctx, s) {
  const d = s.line,
    item = stage(s)
  return `<div class="rlPaper">${rule('Decision test　 /　 16–20')}
 <h3>Five locked. <em>One call.</em></h3>
 <p>Use the first ten actions from June 13 on the new rosters. Take Sejuani instead of Twisted Fate. Keep Liquid’s Ezreal. At turns 13 to 15 in June, the bans were Gnar, Renekton and Jayce. Change any of the three here. Later choices stay in place until a champion is repeated.</p>
 <p>For each of ${item.legal.length} legal bans, let Liquid take any supported fourth. Pick two on Cloud9, assign the five roles and prepare the jobs for each available call. Every possible last pick must have an answer.</p>
 <div class="rlProofRow"><b>Declare the map call before the last pick</b><span>${item.short.length} bans</span></div>
 <div class="rlProofRow"><b>Wait to see Liquid’s last pick</b><span>${item.late.length} bans</span></div>
 <p><b>River</b> takes two entries and area control. Beat their reset count or bring more backline threats than frontliners. <b>Side</b> sends a solo laner away. The four must clear, rotate and match every credited entry with an exit.</p>
 <p>Each tick is a legal ban in alphabetical order, clockwise from the top. Lit ticks preserve a call by the selected deadline. Banning an unused champion can leave the entire position unchanged. A pass says nothing about winning the fight.</p>
 <p>${caption(d.case)} ${edits[d.case]}</p>
 <p>Rehearse off stage. The ${link('https://cdn.sanity.io/files/dsfx7636/news_live/5f4a00d2b4d9c76e2944d1d207f33abb4d0ce55a.pdf#page=33', '2026 LCS rulebook')} gave teams 60 seconds to trade after picks and bans and called for coaches to leave with five seconds left. Check current event rules.</p>
 <div class="rlActions">${cta(ctx, 'rlPressure', 'Attack the bans')}${plain(ctx, 'rlClockRules', 'Change the rules ' + next)}${plain(ctx, 'rlPattern', 'Observed drafts ' + next)}</div>
 </div>`
}

function directions(d, proof) {
  const q = proof.cue
  if (!q) return 'No single champion separates the calls here. Inspect the individual orders.'
  const say = (m) => (m === 'river' ? 'bring five to river' : 'play side')
  if (!q.name) return (q.yes === 'river' ? 'Bring five to river' : 'Play side') + ' against every last pick.'
  return (
    'If Liquid ' +
    (q.where === 'either' ? 'have ' : q.where === 'last' ? 'finish with ' : 'use their fourth on ') +
    title(q.name) +
    ', ' +
    say(q.yes) +
    '. Otherwise ' +
    say(q.yes === 'river' ? 'side' : 'river') +
    '.'
  )
}
const plans = (proof) => {
  const [first, second] = proof.scripts
  if (!second) return 'Finish with ' + pair(first.pair) + '.'
  const backup = second.pair.find((n) => !first.pair.includes(n))
  const absent = first.pair.find((n) => !second.pair.includes(n))
  if (
    proof.scripts.length === 2 &&
    second.after.length === 1 &&
    second.after[0] === absent &&
    second.pair.some((n) => first.pair.includes(n))
  )
    return (
      'Pick ' + pair(first.pair) + '. If they take ' + title(absent) + ' first, use ' + title(backup) + '.'
    )
  return count(proof.scripts.length, 'lineup') + ' cover every fourth. Check who plays each.'
}

function grid(ctx, s, report) {
  const d = s.line,
    p = report.proof
  const enemy = d.pools.S
  const first = s.reverse ? 'Top' : 'Jungle',
    last = s.reverse ? 'Jungle' : 'Top'
  const labels = (r) => enemy[r].filter((n) => report.names.includes(n))
  const rows = labels(first),
    cols = labels(last)
  const position = new Map(p.orders.map((o) => [[o.fourth, o.last].join('|'), o]))
  let start = true
  function cell(f, n) {
    const tag = f + '|' + n
    const o = position.get(tag)
    if (!o)
      return `<span class="rlLockedOut" title="${f === n ? 'Same champion' : 'Unavailable after the Cloud9 finish'}">${f === n ? '·' : '×'}</span>`
    const word = o.call === 'river' ? 'River' : 'Side'
    const choice = o.river && o.side
    const hint = title(f) + ' → ' + title(n) + ' · ' + word + (choice ? ' by rule, either works' : ' only')
    const tab = start ? 0 : -1
    start = false
    return `<button class="plain rlOrderSpot ${o.call}${choice ? ' optional' : ''}" data-do="rlUseOrder" data-val="${tag}" data-r="${rows.indexOf(f)}" data-c="${cols.indexOf(n)}" aria-label="${word[0]} · ${hint}" data-read="${hint}" tabindex="${tab}"><span>${word[0]}</span></button>`
  }
  return `<div class="rlAllOrders">
 <div class="rlReverse"><span>Liquid’s last two picks</span><div class="rlAlternates">${[
   ['0', 'Jungle first'],
   ['1', 'Top first'],
 ]
   .map(
     ([i, l]) =>
       `<button class="plain" data-do="rlReverse" data-val="${i}" aria-pressed="${(+i === 1) === !!s.reverse}">${l}</button>`,
   )
   .join('')}</div></div>
 <div class="rlOrdersBox"><div class="rlOrders" role="group" aria-label="Liquid fourth by last. Use arrow keys to explore and Enter to test an order." style="--columns:${cols.length}">
   <span>17 ↓　20 →</span>${cols.map((c) => `<span class="rlColumn" data-axis="${cols.indexOf(c)}" title="${title(c)}">${icon(c)}<span class="srOnly">${title(c)}</span></span>`).join('')}
   ${rows.map((f) => `<span class="rlPickLabel" data-axis="${rows.indexOf(f)}">${champ(f)}</span>` + cols.map((n) => cell(f, n)).join('')).join('')}
 </div></div>
 <div class="rlOrderKey"><span>R　River</span><span>S　Side</span><span>×　Unavailable</span>${plain(ctx, 'rlClockProof', 'All ' + p.total + ' orders ' + next)}</div>
 <div class="rlOrderReading"><span>Bright cells require that call. In dim cells either works.</span><b></b></div>
 </div>`
}

function breakView(ctx, s, b) {
  const d = s.line
  const attack = b.blocked.find((x) => x.killers.length) || b.blocked[0]
  const ban = s.fixed ? d.clock.early[0] : d.path[3].holds[0]
  const timingOnly = s.fixed && d.path[3].holds.includes(d.bans[3])
  if (timingOnly)
    return `<div class="rlBrokenClock">
   <div>${rule('Fixed call　 /　 ' + title(d.bans[3]) + ' banned')}${lead('Too<br><em>early.</em>')}
   <p>Liquid can force a change of plan after ${phrase(b.waits)}. Pick a fourth to test the early call, or let Cloud9 wait one more turn.</p>
   <div class="rlTimeActions">${cta(ctx, 'rlLater', 'Wait one pick')}${plain(ctx, 'rlClockProof', 'See the proof ' + next)}</div>
   <div class="rlTimeModel">${ban ? plain(ctx, 'rlClockBan', 'Ban ' + title(ban) + ' instead ' + next, ban) : plain(ctx, 'rlClockRules', 'Review rules ' + chevron)}</div></div>
   <div class="rlLosses ${b.blocked.length > 2 ? 'rlCrowded' : ''}">${b.blocked.map((r) => plain(ctx, 'rlUseOrder', face(r.f) + `<span>${caps('Liquid · 17')}<b>${title(r.f)} ${next}</b><small>Call after last</small></span>`, r.f + '|', 'rlLoss')).join('')}</div>
  </div>`
  const read =
    attack &&
    (attack.killers.length
      ? title(attack.f) +
        ' fourth, then ' +
        phrase(attack.killers) +
        '. Every Cloud9 finish fails both calls.'
      : title(attack.f) + ' fourth forces a gap. Liquid can choose its last after seeing the five.')
  return `<div class="rlBrokenClock">
 <div>${rule('After the ' + title(d.bans[3]) + ' ban')}${lead('No call<br><em>survives.</em>')}<p>${read || 'No supported continuation remains.'}</p>
 <div class="rlTimeActions">${ban ? cta(ctx, 'rlClockBan', 'Ban ' + title(ban), ban) : cta(ctx, 'rlClockRules', 'Review the rules')}${plain(ctx, 'rlClockProof', 'See the proof ' + next)}</div>
 <div class="rlTimeModel">${plain(ctx, 'rlClockRules', ctx.icon('settings') + sourceNames[d.case] + chevron)}</div></div>
 <div class="rlLosses ${b.blocked.length > 2 ? 'rlCrowded' : ''}">${b.blocked.map((row) => plain(ctx, 'rlUseOrder', face(row.f) + `<span>${caps('Liquid · 17')}<b>${title(row.f)} ${next}</b><small>${row.killers.length ? format(row.killers) + ' last' : 'Counter depends on Cloud9'}</small></span>`, row.f + '|' + (row.killers[0] || ''), 'rlLoss')).join('')}</div>
 </div>`
}
export function program(ctx, s) {
  const d = s.line,
    book = decisionClock(d, undefined, s.fixed),
    p = book.proof
  const closest = relatedOrder(s, book)
  const sample =
    p &&
    (closest?.fourth ||
      (book.waits.includes('Xin Zhao')
        ? 'Xin Zhao'
        : book.waits.includes(d.fourth)
          ? d.fourth
          : book.waits[0] || d.fourth))
  const name = p?.cue?.name
  const calls = !!p && book.waits.length > 0
  const header = name
    ? 'Read<br><em>' + title(name) + '.</em>'
    : !p?.cue
      ? 'Call by<br><em>order.</em>'
      : p.cue.yes === 'river'
        ? 'Bring<br><em>five.</em>'
        : 'Play<br><em>side.</em>'
  return `<section class="rlScript">
 <div class="rlTrail">${plain(ctx, 'rlTiming', back + ' Ban ' + title(d.bans[3]), s.fixed ? 'early' : 'late')}
 ${plain(ctx, 'rlClockRules', ctx.icon('settings', 16) + sourceNames[d.case] + ' ' + chevron)}
 <div class="rlTrailEnd">${plain(ctx, 'rlPressure', 'Attack the bans ' + next)}</div></div>
 ${
   p
     ? `<div class="rlAcross">
 <div class="rlScriptLead">
   ${rule((s.fixed ? 'Before last' : 'After last') + '　 /　 ' + count(p.scripts.length, 'lineup'))}
   ${lead(header)}
   <p>${plans(p)} <b>${directions(d, p)}</b></p>
   <div class="rlTimeActions">${cta(ctx, 'rlUseOrder', 'Face ' + title(sample), sample + '|')}${plain(ctx, 'rlClockProof', 'Why it works ' + next)}</div>
   <div class="rlTimeModel">${plain(ctx, 'rlClockRules', (d.case === 'pin' ? 'What if K’Sante starts?' : 'Change a rule') + ' ' + chevron)}${closest?.tape ? plain(ctx, 'rlFilmOrder', 'April tape · ' + closest.overlap + '/5 ' + next, closest.fourth + '|' + closest.last) : ''}</div>
 </div>
 ${grid(ctx, s, book)}
 </div>
 <div class="rlClockSummary"><div>${caps('Liquid · 17')}<b>${count(book.names.length, 'choice')}</b></div><div>${caps('River only')}<b>${p.river}</b></div><div>${caps('Side only')}<b>${p.side}</b></div><div>${caps('Either call')}<b>${p.either}</b></div><div>${caps('Must wait after')}<b>${calls ? format(book.waits) : 'None'}</b></div></div>`
     : breakView(ctx, s, book)
 }
 </section>`
}

export function scriptProof(ctx, s) {
  const d = s.line,
    b = decisionClock(d, undefined, s.fixed),
    p = b.proof
  if (!p && s.fixed && d.path[3].holds.includes(d.bans[3]))
    return `<div class="rlPaper">${rule('Commitment　 /　 Turn 19')}
    <h3>${count(b.waits.length, 'fourth')} <em>force a wait.</em></h3>
    <p>For every lineup we try fixing the river call, then the side call. After each of these fourth picks Liquid can see that decision and choose a final champion that stops it. These are the only fourths where no early call holds.</p>
    ${b.blocked.map((r) => `<div class="rlProofRow">${plain(ctx, 'rlUseOrder', champ(r.f) + next, r.f + '|')}<b>${count(r.legal, 'possible last')}</b></div>`).join('')}
    <p>A later call works for this ban. It never changes Cloud9’s picks or player assignments.</p>
    <div class="rlActions">${cta(ctx, 'rlLater', 'Wait one pick')}</div>
   </div>`
  if (!p)
    return `<div class="rlPaper">${rule('Failures　 /　 After ' + title(d.bans[3]))}
 <h3>${count(b.blocked.length, 'fourth')} <em>break cover.</em></h3>
 <p>For each Liquid pick at 17, try every eligible Cloud9 lineup and both calls. These fourths have no complete answer. A common counter remains legal whichever pair Cloud9 chooses.</p>
 ${b.blocked.map((r) => `<div class="rlProofRow">${plain(ctx, 'rlUseOrder', champ(r.f) + next, r.f + '|' + (r.killers[0] || ''))}<b>${r.killers.length ? format(r.killers) + ' last' : 'Depends on the lineup'}</b></div>`).join('')}
 ${d.case === 'pin-both' && ['Annie', 'Kennen'].every((n) => d.bans[0] === n || d.bans[2] === n) ? `<h4>The two-ban limit</h4><p>Leave Annie and Kennen banned. Liquid can end on K’Sante → Maokai, Maokai → Poppy or K’Sante → Poppy. Those three threats alone need two bans. Gragas → Xin Zhao shares no champion with them. It costs a third ban.</p>` : ''}
 <p>${edits[d.case]} Selecting a fourth opens a local test. Some lineups cannot be fielded at all.</p>
 ${plain(ctx, 'rlClockNames', 'Try another ban ' + next)}</div>`
  return `<div class="rlPaper">${rule('Last two picks　 /　 ' + title(d.bans[3]) + ' banned')}
 <h3>${p.total} <em>orders.</em></h3>
 <p>${count(d.clock.edges.length, 'possible pair')} for Liquid in either order. Cloud9 may take a champion between those picks. The chosen lineups leave <b>${p.total} of ${2 * d.clock.edges.length}</b> orders legal. Each is tested once. These are possible drafts, not observed games.</p>
 <p><b>${directions(d, p)}</b> ${p.either} orders permit either call. The instruction is a convention for those, subject to coach judgment.</p>
 <p>${b.minimum === 1 ? 'One five can cover every reply.' : 'The smallest menu needs ' + count(b.minimum, 'lineup') + '.'} ${b.constant ? 'A constant call passes.' : b.cues.length ? (s.fixed ? 'We tested both directions for each champion in the fourth slot. ' : 'We tested both call directions for each champion in the fourth slot, last slot or either slot. ') + count(b.cues.length, 'test') + ' passed.' : 'No constant or single-name call covers all orders.'} Each test may choose the best available five after each fourth. The lineup stays fixed through the last.</p>
 ${p.scripts.map((x, i) => `<h4>${num(i + 1)}　${pair(x.pair)}</h4><p>${format(x.key.split('|'))}<br>After ${format(x.after)}.</p>`).join('')}
 <p>${b.waits.length ? 'After ' + phrase(b.waits) + ', every early call has a counter.' : 'No fourth requires waiting.'} Select any fourth to try its last picks.</p>
 ${p.rows.map((r) => `<div class="rlProofRow">${plain(ctx, 'rlUseOrder', champ(r.f) + next, r.f + '|')}<span>${pair(r.pair)}</span><b>${r.wait ? 'Read last' : r.lasts[0].call === 'river' ? 'River' : 'Side'}　·　${r.lasts.length}</b></div>`).join('')}
 <p>Counts use draft assumptions before practice edits. ${caption(d.case)} No scrim results are assumed.</p>
 ${plain(ctx, 'rlClockRules', 'Change a rule ' + chevron)}
 </div>`
}

// A single tab stop keeps the entire order space keyboard-reachable.
// Rows and columns remain stable as the cursor skips drafted champions.
export function previewOrders(active) {
  const spot = '.rlOrderSpot'
  const show = (root, target) => {
    const reading = root.querySelector('.rlOrderReading')
    reading.querySelector('b').textContent = target?.dataset.read || ''
    reading.classList.toggle('active', !!target)
    for (const axis of root.querySelectorAll('[data-axis]')) {
      const along = axis.classList.contains('rlColumn') ? 'c' : 'r'
      axis.classList.toggle('trace', target?.dataset[along] === axis.dataset.axis)
    }
  }
  function trace(ev) {
    if (!active()) return
    const grid = ev.target.closest?.('.rlAllOrders')
    if (!grid) return
    const item = ev.target.closest(spot)
    if (!item) return
    if (ev.type === 'focusin') {
      const previous = grid.querySelector(spot + '[tabindex="0"]')
      if (previous) previous.tabIndex = -1
      item.tabIndex = 0
    }
    if (ev.type === 'pointerout' || ev.type === 'focusout') {
      const next = ev.relatedTarget?.closest?.(spot)
      if (!next) show(grid, null)
    } else show(grid, item)
  }
  for (const name of ['pointerover', 'pointerout', 'focusin', 'focusout'])
    document.addEventListener(name, trace)
  document.addEventListener('keydown', (event) => {
    if (!active() || event.altKey || event.ctrlKey || event.metaKey) return
    const cell = event.target.closest?.(spot)
    if (!cell || !['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key))
      return
    const row = +cell.dataset.r
    const col = +cell.dataset.c
    const rowWise = !['ArrowUp', 'ArrowDown'].includes(event.key)
    const members = [...cell.closest('.rlOrders').querySelectorAll(spot)].filter((x) =>
      rowWise ? +x.dataset.r === row : +x.dataset.c === col,
    )
    const i = members.indexOf(cell)
    event.preventDefault()
    const step = ['ArrowDown', 'ArrowRight'].includes(event.key) ? 1 : -1
    const next = event.key === 'Home' ? members[0] : event.key === 'End' ? members.at(-1) : members[i + step]
    if (!next) return
    next.focus({ preventScroll: true })
    const frame = next.closest('.rlOrdersBox')
    const margin = cell.closest('.rlOrders').firstElementChild.getBoundingClientRect().width
    const rect = next.getBoundingClientRect()
    const box = frame.getBoundingClientRect()
    if (rect.left < box.left + margin) frame.scrollLeft += rect.left - box.left - margin - 4
    else if (rect.right > box.right) frame.scrollLeft += rect.right - box.right + 4
    if (rect.top < 0 || rect.bottom > innerHeight)
      next.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  })
}
