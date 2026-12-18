import { portrait } from './map.js'
import { gallery } from './riot/gallery.js'
import { link } from './proof.js'

export const club = (name) =>
  ({
    'Team Liquid': 'TL',
    Cloud9: 'C9',
    'Shopify Rebellion': 'SR',
    FlyQuest: 'FLY',
    Sentinels: 'SEN',
    Dignitas: 'DIG',
  })[name] || name
export const playerRoles = ['Top', 'Jungle', 'Mid', 'Bot', 'Support']
const crop = {
  Ambessa: 50,
  "K'Sante": 33,
  Annie: 93,
  Wukong: 65,
  Gwen: 49,
  Vi: 68,
  Malphite: 60,
  Galio: 42,
  Azir: 73,
  "Rek'Sai": 55,
  Sejuani: 55,
  'Xin Zhao': 54,
  Pantheon: 47,
  Gnar: 54,
  Taliyah: 77,
  Shen: 78,
  'Dr. Mundo': 53,
  Naafiri: 41,
  Jax: 69,
  Nidalee: 73,
  Aatrox: 64,
  Aurora: 54,
  Jayce: 60,
  'Twisted Fate': 73,
}
export const artwork = (name, side = '') =>
  gallery[name]
    ? `<img class="ptPortrait ${side}" style="object-position:${crop[name] || 51}% center" src="riot/${gallery[name]}" alt="" draggable="false">`
    : `<span class="ptMissing">${portrait(name)}</span>`
export const shortDay = (at) =>
  new Date(at.slice(0, 10) + 'T12:00Z').toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  })
const refs = {
  '2026-02-07 21:11': 74168,
  '2026-02-27 21:09': 74852,
  '2026-06-06 21:56': 79159,
  '2026-02-15 21:09': 74238,
  '2026-04-25 23:00': 77017,
}
export const label = (c) => `<span class="lpUnit">${portrait(c)}${c}</span>`
export const quantify = (n, s, p = s + 's') => n + ' ' + (n === 1 ? s : p)
const names = (p) => p.names.join(' + ')
const from = (s, i = s.index) => s.d.pairs[i]
const lead = (s) => from(s).seats[s.assignment]
const duty = (s) => lead(s).table[s.duty]
const menu = (s) => s.d.choices.find((a) => a.fourth === s.d.fourth)
const prior = (s) => (s.same ? s.d.strict.partners : menu(s).partners)
const left = (s, p) => prior(s).filter((c) => !p.names.includes(c))
const display = (s) => s.d.pairs.map((p, i) => ({ p, i, open: left(s, p) }))
const seat = (s, n) => s.d.lineup[0][n]
const starts = (d, m) =>
  playerRoles.map((k) => [k, m[k], d.starts[k]?.[m[k]] || 0]).sort((a, b) => a[2] - b[2])
const regulars = (s) => display(s).filter((r) => !r.open.length)
const holding = (s) => display(s).filter((r) => r.p.holds)
const missMessage = { exit: 'Short of peel', duel: 'Side threatened', river: 'River stopped' }
const title = (x) => (x.mode === 'river' ? 'River collapse' : 'Side pressure')
const combine = (xs) => (xs.length ? xs.join(' + ') : 'none')
function reference(g) {
  const num = refs[g.at]
  const msg = shortDay(g.at) + ' · ' + club(g.vs) + ' G' + g.game
  return num ? link('https://gol.gg/game/stats/' + num + '/page-game/', msg) : msg
}

export function lineup(ctx, mapping, players, highlight = []) {
  return `<div class="ptFive">${playerRoles.map((role) => `<div class="${highlight.includes(mapping[role]) ? 'ptLight' : ''}"><span class="ptPosition">${ctx.icon(role, 15)}${role}</span>${portrait(mapping[role])}<b>${mapping[role]}</b><small>${ctx.esc(players[role])}</small></div>`).join('')}</div>`
}
function routeCopy(r) {
  if (!r) return 'This five has no working division of the map jobs under the current rules.'
  return r.mode === 'river'
    ? `Group all five. Start with ${combine(r.tools.start)}. Look for the river collapse.`
    : `${r.solo} plays side. ${r.holder === r.mover ? r.holder + ' must clear mid before rotating.' : r.holder + ' holds mid and ' + r.mover + ' rotates.'}`
}
function describe(s) {
  const r = duty(s)
  if (!r)
    return {
      short: 'No assigned plan',
      long: 'These roles are playable, but neither the river setup nor the side assignment meets the initial checks.',
    }
  const bad = r.checks.filter((g) => g.miss.length)
  const example = bad[0] || r.checks[0]
  const against = example.enemy
  const issue = example.miss[0]
  const short = bad.length
    ? quantify(bad.length, 'reply breaks', 'replies break') + ' the plan.'
    : quantify(r.checks.length, 'reply', 'replies') + ' covered.'
  let long = routeCopy(r) + ' '
  if (issue === 'exit') long += `Peel from ${combine(r.tools.reset)}. Engages from ${combine(against.start)}.`
  else if (issue === 'duel') long += `${combine(against.side)} can answer side under the veto.`
  else if (issue === 'river') long += `${example.last} last leaves enough resets and anchors to stop it.`
  else if (r.mode === 'side') long += `The four keep ${combine(r.tools.reset)} for peel.`
  else long += `Either engage beats resets or reach beats anchors in every test.`
  return { short, long, example }
}
function choose(s, index, assignment = null, d = undefined) {
  const p = from(s, index)
  let target = assignment ?? p.seats.findIndex((t) => t.passes && t.earlier.length)
  if (target < 0) target = p.seats.findIndex((t) => t.passes)
  if (target < 0) target = p.seats.findIndex((t) => t.earlier.length)
  const role = Math.max(0, target)
  const arr = p.seats[role].table
  s.index = index
  s.assignment = role
  s.duty =
    d ??
    Math.max(
      0,
      arr.findIndex((t) => t.passes),
    )
  s.last = arr[s.duty]?.checks.find((t) => t.miss.length)?.last || p.replies[0]
}
function front(ctx, s) {
  const { d } = s
  const a = lead(s),
    p = from(s)
  const slots = Object.keys(a.roles)
  const main = slots
    .map((role) => {
      const champ = a.roles[role]
      const taken = prior(s).includes(champ)
      return `<button class="ptScene plain" data-do="ptSeats" >${artwork(champ)}
   <span class="ptOrder">${ctx.icon(role, 18)} ${role}</span>
   <span class="ptName"><small>${ctx.esc(seat(s, role))}</small><b>${champ}</b>
   <span>${taken ? 'Taken from ' + club(d.second) : 'Closing pair'}</span></span><span class="srOnly">Inspect role evidence</span>
  </button>`
    })
    .join('')
  return `<div class="ptPlate">${main}<span class="ptVersus" aria-hidden="true"></span>
   <div class="ptCo">${ctx.button('ptSeats', `${quantify(a.earlier.length, 'prior game')} together　/　${quantify(p.seats.length, 'assignment')} ${ctx.icon('arrow', 15)}`, 'plain')}</div>
  </div>`
}
function ribbon(ctx, s) {
  const { button, icon } = ctx,
    d = s.d
  const variants = display(s)
  const groups = [...new Set(variants.map((x) => x.open.length))].sort((a, b) => a - b)
  const held = holding(s)
  const all = regulars(s)
  const current = from(s)
  const n = s.d.pairs.length
  return `<div class="ptRibbon">
  <div class="ptRibbonHead">
    <span class="lpMeta">${quantify(n, 'pair')}　/　${quantify(d.assignments, 'assignment')}</span>
    <span class="ptLegend"><i class="ptWin"></i> Holds one plan <i class="ptHad"></i> Played together</span>
    ${button('ptAll', 'Compare all ' + n + ' pairs ' + icon('arrow', 14), 'textlink', 'all')}
  </div>
  <div class="ptTrack" role="group" aria-label="Pairs grouped by earlier partners left available">${groups
    .map((num) => {
      const rows = variants.filter((x) => x.open.length === num)
      return `<div class="ptTrackGroup" style="flex-grow:${rows.length}">
     <small>${prior(s).length ? (num === 0 ? 'Leave none' : 'Leave ' + num) : 'No matching partners'}　·　${rows.length}</small>
     <div>${rows.map((x) => `<button data-do="ptCell" data-val="${x.i}" class="plain ptCell ${x.p.holds ? 'ptWin' : ''} ${x.p.shown ? 'ptHad' : ''}" aria-pressed="${s.index === x.i}" aria-label="${names(x.p)}. ${num} previous partners left. ${x.p.holds ? 'Holds' : 'Fails'}. ${x.p.shown ? 'Played together' : 'No prior start together'}" title="${names(x.p)} · ${x.p.holds ? 'holds' : 'fails'} · ${x.p.shown ? 'played together' : 'untested pair'}" tabindex="${s.index === x.i ? 0 : -1}"></button>`).join('')}</div>
    </div>`
    })
    .join('')}</div>
  <div class="ptTrackLabels"><span>${names(current)}　·　${s.index + 1} / ${n}</span><span>Use ← and → to compare</span>
    <span>${held.length} ${held.length === 1 ? 'holds' : 'hold'}　·　${prior(s).length ? all.length + (all.length === 1 ? ' takes all partners' : ' take all partners') : quantify(current.replies.length, 'legal reply', 'legal replies')}</span>
  </div>
 </div>`
}
function cost(ctx, s) {
  const d = s.d,
    p = from(s),
    a = lead(s),
    r = duty(s)
  const { button, icon } = ctx
  const prev = prior(s),
    open = left(s, p)
  const answer = describe(s)
  const clear = prev.length && !open.length
  const holds = holding(s)
  const replacement = holds.find((u) => u.p.witnessed) || holds[0]
  const partners = regulars(s)
  const best = partners[0]
  const known = d.partners.filter((x) => prev.includes(x.name))
  const sameRole = known.every((q) => q.roles.every((t) => t.Top === q.name))
  const heading =
    prev.length === 0
      ? 'No familiar <em>partner.</em>'
      : clear
        ? prev.length === 2 && sameRole
          ? 'Take both <em>their tops?</em>'
          : 'Take every <em>partner.</em>'
        : open.length === prev.length
          ? 'Leave them <em>open.</em>'
          : 'Take one, <em>leave ' + open.length + '.</em>'
  const [role, c, plays] = starts(d, a.mapping)[0]
  const price = prev.length
    ? open.length
      ? `${combine(open)} ${open.length === 1 ? 'remains' : 'remain'} available beside ${d.fourth}.`
      : `${partners.length === 1 ? 'Only this pair' : partners.length + ' pairs'} out of ${d.pairs.length} ${partners.length === 1 ? 'takes' : 'take'} every available partner previously played with ${d.fourth}.`
    : `No earlier partner is open under this evidence rule. ${s.same ? 'Try including starts from first selection.' : 'Check the missing partners and their roles.'}`
  return `<div class="ptProof">
  <div class="lpMeta">${d.first}　/　Picks 18 & 19</div>
  <h1>${heading}</h1>
  <p>${price}</p>
  <div class="ptResult" role="status"><div>${button('ptProof', `<b>${answer.short}</b> ${icon('arrow', 18)}`, 'plain')}</div>
    <p>${answer.long}</p>
  </div>
  ${plays < 2 ? button('ptSeats', `${icon(role, 16)} ${c} ${role.toLowerCase()} · ${quantify(plays, 'prior start')} ${icon('arrow', 14)}`, 'plain ptRisk') : ''}
  <div class="ptActions">
   ${replacement && !a.passes ? button('ptPick', 'Keep a working plan ' + icon('arrow', 16), 'primary', replacement.i) : best && prev.length && !clear ? button('ptPick', 'Take the partners ' + icon('arrow', 16), 'primary', best.i) : button('ptProof', r ? 'Test every reply' : 'See the missing jobs', 'primary')}
   ${button('ptProof', r ? 'Inspect ' + quantify(p.replies.length, 'reply', 'replies') : 'Inspect roles', 'textlink')}
  </div>
 </div>`
}
function mast(ctx, s) {
  const d = s.d,
    { icon, button } = ctx
  return `<div class="lpMast ptMast">
  <a href="#${s.origin}">${icon('back', 16)} ${s.back}</a>
  <div class="lpLineup">${d.first} <em>vs</em> ${d.second}</div>
  <div class="lpMeta">G${d.game}　/　LAST BANS　·　${d.prefix.slice(14).join(' ＋ ')}</div>
  ${button('ptMethods', 'Model rules', 'plain')}
  ${button('ptAudit', 'Audit 43 drafts ' + icon('arrow', 14), 'plain')}
 </div>`
}
function board(ctx, s) {
  const d = s.d,
    { button, icon } = ctx
  const fixed = d.occupied
  if (!d.pairs?.length)
    return `<article class="ptDesk">${mast(ctx, s)}<section class="ptEmpty"><h1>No supported close.</h1><p>These rosters and pools leave no simultaneous completion${d.fourth ? ' after ' + d.fourth : ''}. A supported close needs at least one opposing reply after the pair. Adjust the pools or rewind the picks.</p><a href="#${s.origin}">Return to ${s.back}</a></section></article>`
  const open = prior(s)
  return `<article class="ptDesk">
  ${mast(ctx, s)}
  <div class="ptTopline">
    <div>${fixed ? 'Locked at 17　' + label(d.fourth) : button('ptFourth', `<span>Model · ${club(d.second)} at 17</span>${label(d.fourth)} ${icon('down', 19)}`, 'plain')}</div>
    <div>${button('ptHistory', `<span>Earlier partners left</span> ${open.length ? open.map(label).join('') : 'None'} ${icon('arrow', 16)}`, 'plain')}</div>
    <div>${button('ptSame', (s.same ? 'Use all seats' : 'Require same seat') + icon('swap', 16), 'plain')}</div>
  </div>
  <div class="ptBody">${front(ctx, s)}${cost(ctx, s)}</div>
  ${ribbon(ctx, s)}
  <div class="ptBottom">
    ${button('ptHistory', `${d.matchingTurn} / ${d.seated[1]} earlier ${club(d.second)} fourth picks were ${d.fourth} ${icon('arrow', 15)}`, 'plain')}
    ${button('ptSeats', 'Inspect roles & starts', 'plain')}
    ${button('ptLineup', 'See both formations', 'plain')}
    <a href="#switch" class="swPortal">The Xin Zhao switch ${icon('arrow', 15)}</a>
  </div>
  <footer><span>MĒTIS　/　Draft partners · Model</span>${button('about', 'Sources & assumptions　↗', 'plain')}</footer>
 </article>`
}

function priorNotes(ctx, s) {
  const d = s.d
  const observed = d.partners.filter((r) => r.games.length)
  const valid = prior(s)
  return `<div class="lpNotes ptNotes">
  <div class="lpMeta">${d.second}　/　${d.games[1]} prior games</div>
  <h3>Who played beside ${d.fourth}?</h3>
  <p>${d.second} has ${quantify(d.opposing.length, 'earlier game')} with ${d.fourth}. Of ${d.seated[1]} drafts from second selection, ${d.matchingTurn} show ${d.fourth} at this turn. Only current players paired in the relevant roles count below.</p>
  <p class="ptMode">${s.same ? 'Second selection only' : 'Both draft seats'}　·　${ctx.button('ptSameHistory', 'Switch evidence', 'textlink')}</p>
  ${
    observed
      .map(
        (r) => `<div class="lpRecord">
    <h4>${label(r.name)} <span>${r.unavailable || (valid.includes(r.name) ? 'Available' : 'Other seat only')}</span></h4>
    ${r.games.map((g) => `<div class="lpLog ${s.same && g.seat !== 'S' ? 'ptOut' : ''}"><span>${reference(g)}</span><span>${g.seat === 'F' ? 'First' : 'Second'} seat</span><span>Turns ${g.turns[d.fourth]} + ${g.turns[r.name]}</span></div>`).join('')}
  </div>`,
      )
      .join('') || '<p>No role-matched pair in the available records.</p>'
  }
  <p>These are earlier co-starts in either pick order. A pair that is missing here may be well practiced in scrims. A seat change alters who can react to which pick.</p>
 </div>`
}
function assignments(ctx, s) {
  const p = from(s)
  return `<div class="lpNotes ptNotes">
 <div class="lpMeta">${s.d.first}　/　All feasible role assignments</div>
 <h3>${names(p)}</h3>
 ${p.seats
   .map(
     (a, i) => `<section class="lpRecord">
  ${lineup(ctx, a.mapping, s.d.lineup[0], p.names)}
  <div class="ptStarts">${starts(s.d, a.mapping)
    .map(([role, c, n]) => `<span>${c} · ${n} ${role.toLowerCase()} ${n === 1 ? 'start' : 'starts'}</span>`)
    .join('')}</div>
  <h4>${quantify(a.earlier.length, 'prior co-start')} in the two closing roles</h4>
  ${a.earlier.map((g) => `<div class="lpLog"><span>${reference(g)}</span><span>${g.patch} · ${g.seat === 'F' ? 'First' : 'Second'}</span><span>Turns ${p.names.map((c) => g.turns[c]).join(' + ')}</span></div>`).join('')}
  ${a.table.length ? a.table.map((t, j) => ctx.button('ptSeat', `<span><b>${title(t)}　·　${t.passes ? 'Passes' : quantify(t.checks.filter((r) => r.miss.length).length, 'failure')}</b><small>${routeCopy(t)}</small></span>${ctx.icon('arrow', 16)}`, 'plain ptRow', i + ',' + j)).join('') : ctx.button('ptSeat', 'No initial plan · inspect this lineup', 'textlink', i + ',0')}
 </section>`,
   )
   .join('')}
 <p>A role pair can have prior evidence even when the five have never appeared together. A valid plan keeps the same players and duties for every opposing last pick.</p>
 </div>`
}
function formations(ctx, s) {
  const p = from(s),
    d = s.d
  const last = s.last
  return `<div class="lpNotes ptNotes">
  <div class="lpMeta">Hypothetical　/　One legal close</div>
  <h3>${d.first}</h3>${lineup(ctx, lead(s).mapping, d.lineup[0], p.names)}
  <h3>${d.second}</h3>
  <div class="lpTeam">${p.replies.map((c) => ctx.button('ptEnemy', label(c), c === last ? 'active' : 'plain', c)).join('')}</div>
  <p>${d.fourth} at 17　·　${last} at 20</p>
  ${d.enemyLineups[last].map((row) => lineup(ctx, row, d.lineup[1], [d.fourth, last])).join('')}
  <p>Every displayed role assignment is possible under the active pools. The checks use all five champions’ tools for this side of the comparison.</p>
  ${ctx.button('ptProof', 'Inspect map duties', 'textlink')}
 </div>`
}
const tools = (a, b, left, right) =>
  `<div class="ptMeasure"><div><small>${a} · ${left.length}</small>${left.map(label).join('') || 'None'}</div><span>vs</span><div><small>${b} · ${right.length}</small>${right.map(label).join('') || 'None'}</div></div>`
function proof(ctx, s) {
  const p = from(s),
    d = s.d,
    r = duty(s)
  const row = r?.checks.find((c) => c.last === s.last)
  const tags = (names) =>
    names
      .map((c) => `<span>${label(c)}<small>${d.tags[c]?.join(' · ') || 'no credits'}</small></span>`)
      .join('')
  const { button, icon } = ctx
  return `<div class="lpNotes ptNotes">
  <div class="lpMeta">${d.first} · ${r ? title(r) : 'Initial checks'}</div>
  <h3>${names(p)}</h3>
  ${lineup(ctx, lead(s).mapping, d.lineup[0], p.names)}
  <p>${routeCopy(r)}</p>
  ${
    !r
      ? `<h4>Credits for this five</h4><div class="ptCredits">${tags(playerRoles.map((k) => lead(s).mapping[k]))}</div>
   <p>River requires two initiators plus zone control. Side needs a top or mid threat, with the wave and rotation jobs outside that role. ${d.staged ? 'One player may handle both.' : 'Separate players must fill them.'}</p>`
      : `<h4>Pick the last champion for ${club(d.second)}</h4>
  <div class="ptLasts">${r.checks.map((c) => button('ptLast', `${label(c.last)}<small>${c.miss.map((k) => missMessage[k]).join(' + ') || 'Holds'}</small>`, 'plain' + (c === row ? ' ptSeen' : ''), c.last)).join('')}</div>
  <div class="ptTrial">
   <p><strong>${d.fourth} + ${row.last}　·　${row.miss.length ? 'Breaks the plan' : 'Plan holds'}</strong></p>
   ${r.mode === 'side' ? tools('Peel on four', 'Enemy engage', r.tools.reset, row.enemy.start) : tools('Engage', 'Enemy peel', r.tools.start, row.enemy.reset) + tools('Reach', 'Enemy anchors', r.tools.reach, row.enemy.anchor)}
   <p>${r.mode === 'side' ? `One exit per opposing engage. ${r.solo} cannot peel from side.${d.duel ? ' Opposing side threats also veto the plan. Current threats include ' + combine(row.enemy.side) + '.' : ''}` : 'Engage must beat peel, or reach must beat anchors. Both comparisons use strict superiority.'}</p>
  </div>
  <p>One failed reply breaks this assigned plan. This is a staff rule about tools on paper. Timing, target immunity and space still require a scrim.</p>`
  }
  <div class="row">${button('ptSeats', 'Change assignment', 'textlink')}${button('ptLineup', 'See both formations ' + icon('arrow', 16), 'textlink')}</div>
 </div>`
}
function pairs(ctx, s, filter) {
  const d = s.d
  const all = display(s)
  const filters = {
    all: ['All', all],
    cut: ['Take all', prior(s).length ? regulars(s) : []],
    match: ['Prior pair', all.filter((x) => x.p.shown)],
    hold: ['Pass', holding(s)],
    both: ['Pass with prior pair', all.filter((x) => x.p.witnessed)],
  }
  const rows = filters[filter][1]
  return `<div class="lpNotes ptNotes">
  <div class="lpMeta">${d.first}　/　${d.assignments} assignments　/　${d.pairs.length} pairs</div>
  <h3>Into ${d.fourth} fourth</h3>
  <div class="ptFilters">${Object.entries(filters)
    .map(([k, [label, rs]]) =>
      ctx.button('ptAll', label + ' · ' + rs.length, k === filter ? 'active' : '', k),
    )
    .join('')}</div>
  <p>“Pass with prior pair” requires the same role assignment to do both. “Take all” removes every available partner supported by the current seating rule.</p>
  ${rows.map(({ p, i, open }) => ctx.button('ptPick', `<span><b>${p.names.map(label).join(' + ')}</b><small>${p.shown ? 'Prior pair' : 'No prior pair'}　·　${open.length ? 'Leaves ' + open.join(', ') : prior(s).length ? 'Takes every partner' : 'No open prior partner'}</small></span><span>${p.holds ? 'Pass' : 'Fail'} ${ctx.icon('arrow', 14)}</span>`, 'plain ptRow' + (s.index === i ? ' ptSeen' : ''), i)).join('') || '<p>No pair meets this condition.</p>'}
 </div>`
}
function fourths(ctx, s) {
  const d = s.d
  return `<div class="lpNotes ptNotes"><p class="lpMeta">${d.second}　/　Fourth pick</p>
 <h3>Change their answer</h3>
 <p>These picks each leave at least one full five for both teams. The prior partner counts here use both draft seats.</p>
 ${d.choices.map((q) => ctx.button('ptChange', `<span><b>${label(q.fourth)}</b><small>${q.partners.join(' · ') || 'No earlier partner open'}</small></span><span>${q.pairs} pairs ${ctx.icon('arrow', 15)}</span>`, 'plain ptRow' + (q.fourth === d.fourth ? ' ptSeen' : ''), q.fourth)).join('')}
 </div>`
}
function methods(ctx, s) {
  const d = s.d
  return `<div class="lpNotes ptNotes"><p class="lpMeta">Conditional search　/　Patch ${d.patch}</p>
  <h3>What can both teams still field?</h3>
  <p>Scouting freezes at ${d.cutoff} UTC, with a six-hour buffer and whole-series exclusion. There are ${d.games[0]} earlier games for ${d.first} and ${d.games[1]} for ${d.second}.</p>
  <h4>At turn 16</h4>
  ${d.public.map((row) => `<p class="lpTeam">${row.map(label).join('')}</p>`).join('')}
  <p>Last bans in order · ${d.prefix.slice(12).join(' → ')}. Each of ${d.locked.length} earlier picks stays locked for both teams.</p>
  <p>Team minimums on new champions are ${d.pools.join(' and ')} respectively. ${d.depth ? 'Require ' + quantify(d.depth, 'start') + ' by the player in role.' : 'Use the role catalog.'} Explicit staff approvals and exclusions from a Series room draft carry through.</p>
  <p>We enumerate full assignments for both teams. The displayed fourth pick opens a menu of last picks. For each legal pair, we leave at least one last and demand the same five-role assignment and map duties across all remaining answers.</p>
  <p>River needs two engages and zone control. Side needs a solo threat and a way to handle the wave then move. ${d.staged ? 'A single player may do both in sequence.' : 'Two players must handle these jobs.'} The hold test is an assumption about tools. It makes no win prediction.</p>
  ${ctx.button('ptProof', 'Inspect the current pair', 'primary')}
 </div>`
}
function audit(ctx, result, k) {
  const { button } = ctx
  const rows = ['any', 'double', 'legal', 'shown', 'holds']
  const labels = [
    'Supported fourths',
    'Two partners open',
    'Can take both',
    'Played together',
    'Also holds a plan',
  ]
  return `<div class="lpNotes ptNotes">
  <p class="lpMeta">Archive study · ${result.drafts} drafts　/　${result.series} series</p>
  <h3>How often can Cloud9 take both?</h3>
  <p>Replay the recorded bans in every Cloud9 first-selection draft. Use one earlier role start and permit a sequential clear. Change the team pick minimums for C9 and the opponent.</p>
  <div class="ptFilters">${[
    ['base', '2 / 1'],
    ['bothTwo', '2 / 2'],
    ['bothOne', '1 / 1'],
  ]
    .map(([v, label]) => button('ptAudit', label, k === v ? 'active' : '', v))
    .join('')}</div>
  <div class="ptAudit"><div><b>Fourth picks</b><b>All</b><b>Same seat</b><b>Played</b></div>
  ${rows.map((r, i) => `<div><span>${labels[i]}</span>${['all', 'same', 'played'].map((t) => `<b>${result[t][r][0]}</b>`).join('')}</div>`).join('')}</div>
  <p>Only ${result.all.any[1]} of ${result.drafts} openings in ${result.all.any[2]} series have any supported fourth. ${result.drafts - result.all.any[1]} drafts lack simultaneous lineups. The alternatives within one draft are dependent.</p>
  <p>“Same seat” narrows the opposing partner evidence to second selection. “Played” only counts fourth picks actually made, with either seat for prior starts. The June example motivated this test after review.</p>
 </div>`
}

export function partnerDesk({ api, active, render, show, close, focus, ctx, fail }) {
  let s = { origin: 'last', back: 'Last pick', query: { branch: {} }, same: false }
  let gen = 0,
    loading = false,
    error = ''
  function paint(head = false) {
    if (!active()) return
    close()
    render()
    if (head) {
      window.scrollTo(0, 0)
      focus('h1')
    }
  }
  async function boot() {
    if (loading || error) return
    loading = true
    const token = ++gen
    try {
      const d = await api('partners', s.query)
      if (gen !== token) return
      s.d = d
      if (d.pairs?.length) choose(s, 0)
    } catch (e) {
      if (token === gen) {
        error = e.message
        fail(e)
      }
    } finally {
      if (token === gen) {
        loading = false
        if (active()) {
          render()
          if (s.d) focus('h1')
        }
      }
    }
  }
  function start(origin, back, query) {
    gen++
    s = { origin, back, query: structuredClone(query), same: false }
    error = ''
    loading = false
    close()
    if (!active()) location.hash = 'partners'
    else paint(true)
  }
  function view() {
    if (error)
      return `<p class="load">${ctx.esc(error)} ${ctx.button('ptRetry', 'Retry')} <a href="#${s.origin}">Go back</a></p>`
    if (!s.d) {
      boot()
      return '<p class="load">Matching the last three roles…</p>'
    }
    return board(ctx, s)
  }
  function move(index) {
    const cells = [...document.querySelectorAll('.ptCell')]
    if (!cells.length) return
    const i = cells.findIndex((b) => b.tabIndex === 0)
    const n =
      index === 'Home'
        ? 0
        : index === 'End'
          ? cells.length - 1
          : (i + (index === 'ArrowRight' ? 1 : -1) + cells.length) % cells.length
    choose(s, +cells[n].dataset.val)
    paint()
    document.querySelector('.ptCell[tabindex="0"]')?.focus({ preventScroll: true })
  }
  async function act(key, value) {
    const wide = (title, html) => show(title, html, true)
    switch (key) {
      case 'ptRetry':
        error = ''
        await boot()
        break
      case 'ptHistory':
        wide('Earlier partners', priorNotes(ctx, s))
        break
      case 'ptSeats':
        wide('Role assignments', assignments(ctx, s))
        break
      case 'ptSeat': {
        const [i, j] = value.split(',').map(Number)
        choose(s, s.index, i, j)
        render()
        wide('Test the pair', proof(ctx, s))
        break
      }
      case 'ptSameHistory':
        s.same = !s.same
        render()
        wide('Earlier partners', priorNotes(ctx, s))
        break
      case 'ptSame':
        s.same = !s.same
        paint()
        break
      case 'ptProof':
        wide('Test the pair', proof(ctx, s))
        break
      case 'ptLast':
        s.last = value
        wide('Test the pair', proof(ctx, s))
        document.querySelector('dialog .ptTrial')?.scrollIntoView({ block: 'nearest' })
        break
      case 'ptAll':
        wide('All closing pairs', pairs(ctx, s, value || 'all'))
        break
      case 'ptEnemy':
        s.last = value
        wide('Both formations', formations(ctx, s))
        break
      case 'ptLineup':
        wide('Both formations', formations(ctx, s))
        break
      case 'ptMethods':
        wide('Partner search', methods(ctx, s))
        break
      case 'ptFourth':
        wide('Earlier alternatives', fourths(ctx, s))
        break
      case 'ptChange': {
        const q = structuredClone(s.query)
        const to = q.branch || q.wave || q
        to.fourth = value
        start(s.origin, s.back, q)
        break
      }
      case 'ptCell':
      case 'ptPick':
        choose(s, +value)
        paint(key === 'ptPick')
        if (key === 'ptCell') document.querySelector('.ptCell[tabindex="0"]')?.focus({ preventScroll: true })
        break
      case 'ptAudit': {
        const curr = ++gen
        const r = await api('partners-audit', { variant: value || 'base' })
        if (active() && curr === gen) wide('Partner audit', audit(ctx, r, value || 'base'))
        break
      }
      case 'ptMove':
        move(value)
        break
    }
  }
  return { view, act, start }
}
