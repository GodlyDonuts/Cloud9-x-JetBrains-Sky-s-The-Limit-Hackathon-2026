import { plate, strip } from './fifth-art.js'
import { pages, replay } from './fifth-play.js'
import {
  caps,
  rule,
  lead,
  pair,
  plain,
  cta,
  title,
  icon,
  next,
  back,
  redo,
  chevron,
  face,
  phrase,
} from './relay-ui.js'

const dataKey = (c) => [c.top, c.jungle]
const jump = (ctx, where, label) => cta(ctx, 'rlFScene', label, where)
const digits = (n) => n.toLocaleString('en-US')
const gold = (n) => (n < 0 ? '−' : n ? '+' : '') + digits(Math.abs(n))
const work = (ctx, r) =>
  r.fallback ? cta(ctx, 'rlFField', 'On the Rift', 2) : plain(ctx, 'rlFReset', 'Restore bans ' + redo)
const rowName = (r) => pair(dataKey(r.c))
const bold = (n) => `<b>${title(n)}</b>`
const rowAfter = (r) => r.rows.filter((x) => x.stop < 0 && !x.c.unavailable)

function words(eyebrow, heading, body, actions, under = '') {
  return `<div class="fpCopy">${rule(eyebrow)}${lead(heading)}
 <div class="fpBody"><p>${body}</p></div>
 <div class="fpButtons">${actions}</div>
 ${under ? `<div class="fpAssist">${under}</div>` : ''}</div>`
}
function foreword(ctx, r) {
  return words(
    'Fearless　/　Game 3　/　Model',
    'Break<br><em>all four.</em>',
    `Take Liquid’s seat. Cloud9 prepared four top–jungle pairs for a river fight. Can you erase them all with two picks and two bans?`,
    jump(ctx, 'try', 'Take ' + title(r.third)) + plain(ctx, 'rlEditTurn', 'Another pick ' + chevron, 0),
    plain(ctx, 'rlFifthProof', 'Why four pairs? ' + chevron),
  )
}
function attempt(ctx, r) {
  const alive = rowAfter(r)
  const total = r.assessed.length
  const intact = r.orderSafe.length === total
  const alone = alive.length === 1
  const survivor = alone ? rowName(alive[0]) : ''
  const text = intact
    ? alone
      ? `${bold(survivor)} survives all ${total} of Liquid’s possible fourth picks under the current role filter.`
      : `Cloud9 still has a river answer to every supported fourth pick. Try a different ban or check the games left out of the filter.`
    : `Liquid can already break this set. ${total - r.orderSafe.length} of ${total} possible fourth picks leave no river reply. Try the listed bans again.`
  return words(
    'Turn 17　/　Liquid picks',
    !intact
      ? 'A gap<br><em>already.</em>'
      : alone
        ? 'One pair<br><em>left.</em>'
        : `${alive.length} pairs<br><em>left.</em>`,
    text,
    (intact ? jump(ctx, 'file', 'Check the archive') : cta(ctx, 'rlFReset', 'Restore bans')) +
      plain(ctx, 'rlEditTurn', 'Try a fourth ' + chevron, 5),
    plain(ctx, 'rlFifthRoster', 'Who was left out? ' + chevron),
  )
}
function source(ctx, s, r) {
  const game = s.data.fifth.game
  const liquid = game.sides.find((side) => side.team === 'Team Liquid')
  const seats = liquid.roles.filter(([p]) => ['Yeon', 'CoreJJ', 'Josedeodo'].includes(p))
  return `<div class="fpMain fpSource">
 ${words(
   'One 2026 start　/　Recorded',
   'Ask your<br><em>bot lane.</em>',
   'Josedeodo played Skarner once. A two-game cutoff hides it. Yeon and CoreJJ were his teammates that day. Now they’re in Cloud9’s seats.',
   jump(ctx, 'cut', 'Allow Skarner') + plain(ctx, 'rlFifthRoster', 'The record ' + chevron),
   plain(ctx, 'rlStarts', 'Josedeodo’s games ' + chevron, 'Josedeodo|Skarner'),
 )}
  <div class="fpHistorical">
    <div class="fpSplash">${face('Skarner', 'Skarner')}<div class="fpFact">
      ${caps(ctx.date(game.at) + '　·　' + game.league + '　/　Game ' + game.game)}
      <strong>Team Liquid <em>vs</em> LYON</strong>
    </div></div>
    <div class="fpMatch">${seats.map(([p, n]) => ctx.button('rlStarts', icon(n) + `<span>${p}<small>${n}</small></span>`, 'plain', p + '|' + n)).join('')}</div>
  </div></div>
  <div class="fpInfo"><span>${liquid.won ? 'Liquid won.' : 'Liquid lost.'} This game establishes the role. It doesn’t tell us when Liquid would pick Skarner.</span>
  ${plain(ctx, 'rlFScene', back + ' Back to the draft', 'try')}</div>`
}
function fracture(ctx, r) {
  const { f, customBan, moves, fourth } = r
  const lost = !r.legalRows.length
  const where = moves.indexOf('Skarner')
  const self = [2, 4].includes(where)
  const selfCut = self && r.four.some((c) => c.jungle === 'Skarner')
  const proof = r.proof.valid.length
  const noun = proof === 1 ? 'set' : 'sets'
  const line = lost
    ? selfCut
      ? 'Cloud9’s own ban takes Skarner away from Blaber. The last pair is gone.'
      : where === 5
        ? 'Liquid takes Skarner. Blaber can no longer pick him.'
        : r.four.some((c) => c.unavailable)
          ? 'The new rules exclude part of your original set.'
          : `After ${title(fourth)}, none of the original pairs covers every last pick.`
    : `${rowName(r.legalRows[0])} answers ${title(fourth)} here. ${r.assessed.some((t) => !t.safe.length) ? 'Liquid has a stronger fourth.' : 'Other draft orders still matter.'}`
  const count = !proof
    ? `None of the ${digits(r.proof.total)} possible sets of four can cover every draft.`
    : `${digits(proof)} ${noun} of four cover every supported draft under these rules.`
  const nextStep = proof ? cta(ctx, 'rlFBest', 'Find four') : cta(ctx, 'rlFBest', 'Add a fifth')
  const skarner = r.legal[2].includes('Skarner') && f.bits & 1 && !self
  return words(
    'Draft test　/　Turn 17',
    lost ? 'All four<br><em>gone.</em>' : 'You kept<br><em>a pair.</em>',
    line + ' ' + count,
    nextStep +
      (skarner && lost
        ? plain(ctx, 'rlFPlay', 'Ban Skarner', '2|Skarner')
        : customBan || !lost || f.custom.some(Boolean)
          ? plain(ctx, 'rlFReset', 'Restore attack ' + redo)
          : plain(ctx, 'rlEditTurn', 'Try a ban ' + chevron, 2)),
    plain(ctx, 'rlFifthProof', 'Show the search ' + chevron),
  )
}
function repair(ctx, r) {
  const { plan, short, fallback, customBan, legalRows } = r
  const four = plan === short
  const used = plan.selected.length
  const added = used - plan.retained
  const rest = legalRows.length
  const first = fallback ? rowName(fallback) : ''
  const line = !rest
    ? 'Your edits remove every prepared answer in this position. Reset the bans to follow the certified policy.'
    : `${bold(first)} ${rest > 1 ? 'is one of ' + rest + ' ways to answer ' : 'covers '}${title(r.fourth)}${fallback.hit.live.length === 3 ? ' into ' + phrase(fallback.hit.live) : ' into every supported last pick'}.`
  const status = customBan
    ? 'This ban is outside the verified policy.'
    : four && fallback?.c.jungle === 'Lillia'
      ? 'Lillia has to start independently. Blaber played her once in 2026.'
      : used === 5 && added === 1
        ? 'Keep all four original pairs. Train one more.'
        : `Keep ${plan.retained} of the original four. Prepare ${added} ${added === 1 ? 'new pair' : 'new pairs'}.`
  const examples = matchingGames(r)
  const seen = examples.length === 2
  const nextLabel = seen ? 'Compare both games' : 'On the Rift'
  const heading = !rest
    ? 'No pair<br><em>left.</em>'
    : four
      ? 'Hold at<br><em>four.</em>'
      : added === 1
        ? 'A fifth<br><em>pair.</em>'
        : 'Rework<br><em>the five.</em>'
  return words(
    'Cloud9　/　Before turn 12',
    heading,
    line + (rest ? ' ' + status : ''),
    (seen ? jump(ctx, 'echo', nextLabel) : work(ctx, r)) +
      (seen
        ? plain(ctx, 'rlFField', 'On the Rift ' + next, 2)
        : plain(ctx, 'rlFifthProof', 'Why this set? ' + chevron)),
    (r.eligible.length > 1 ? plain(ctx, 'rlFifthAlternatives', 'Swap pair ' + chevron) : '') +
      (four
        ? plain(ctx, 'rlFRepair', 'Try five pairs', 'add')
        : plain(ctx, 'rlFRepair', 'Try Lillia', 'short')) +
      plain(ctx, 'rlFScene', 'Require precedent' + next, 'limit'),
  )
}
function stronger(ctx, r) {
  const { archive, f, moves, fallback } = r
  const n = archive.ceiling.limit
  const now = f.high ? n + 1 : n
  const sharp =
    moves.slice(0, 2).join('|') === [archive.ceiling.third, archive.ceiling.removed[0]].join('|') &&
    moves.includes(archive.ceiling.removed[1])
  const status = !fallback
    ? 'None of these five covers your edit.'
    : `${bold(rowName(fallback))} holds against ${title(r.fourth)}.`
  const text = f.high
    ? `Demand ${now} prior games for every pair and even an unlimited list fails. Jax and Vi miss by one game.`
    : !sharp || r.customBan
      ? status + ' Try the original bans to see the weakest link.'
      : `Each pair played together at least ${n} times before June 13. Liquid can force ${bold('Jax and Vi')}. Only one of their games was on patch 26.11.`
  const h = f.high
    ? 'One too<br><em>many.</em>'
    : !fallback
      ? 'No pair<br><em>left.</em>'
      : `${now} games<br><em>each.</em>`
  return words(
    'Rebuild　/　Prior appearances',
    h,
    text,
    cta(ctx, 'rlFRaise', f.high ? 'Return to ' + n : 'Require ' + (n + 1)) +
      (!sharp || r.customBan
        ? plain(ctx, 'rlFReset', 'Restore bans ' + redo)
        : f.high
          ? plain(ctx, 'rlFifthProof', 'Why? ' + chevron)
          : plain(ctx, 'rlFField', 'On the Rift ' + next, 2)),
    plain(ctx, 'rlFRelax', (f.inclusive ? 'Require' : 'Relax') + ' club IDs ' + ctx.icon('swap', 17)) +
      plain(ctx, 'rlFifthSources', 'Check the games ' + chevron),
  )
}
function matchingGames(r) {
  const c = r.fallback?.c
  if (c?.top !== 'Jayce' || c.jungle !== 'Wukong') return []
  return r.data.fifth.archive.games.filter((g) =>
    g.roles.every((p, i) => p[1] === [c.top, c.jungle, 'Annie', 'Yunara', 'Lulu'][i]),
  )
}
function chart(ctx, r, rows) {
  const { guess, minute } = r.f
  const time = minute === 10 ? 0 : 1
  const colors = ['fpAmber', 'fpBlue']
  const delta = rows.map((g) => g.gold[time])
  const total = (values) => values.reduce((a, b) => a + b, 0)
  const max = Math.max(...delta.flat().map(Math.abs))
  const bars = rows[0].roles
    .map(
      ([, n], i) => `<div class="fpChartRow">
  ${delta
    .map(
      (
        v,
        j,
      ) => `<span class="fpBar ${colors[j]} ${v[i] < 0 ? 'debt' : ''}" style="--fraction:${Math.abs(v[i]) / max}">
   <b>${gold(v[i])}</b><i></i></span>`,
    )
    .join('')}
  <span class="fpWho">${icon(n)}${n}</span></div>`,
    )
    .join('')
  const result = rows.map(
    (g, i) => `<span class="${colors[i]}">${gold(total(delta[i]))}<small> Team</small></span>`,
  )
  const button = (
    n,
    i,
  ) => `<button class="plain fpVote ${colors[i]}" data-do="rlFVote" data-val="${i ? 'second' : 'first'}" aria-pressed="${guess === (i ? 'second' : 'first')}">
   <span>${n}</span> ${guess ? `<b>${rows[i].won ? 'Won' : 'Lost'}</b>` : chevron}
   <small>${ctx.date(rows[i].at)}</small></button>`
  return `<section class="fpChart" aria-label="Gold difference by role">
 <div class="fpChartTitle">${button('LYON', 0)}
   <div>${[10, 15].map((n) => `<button class="plain" aria-pressed="${n === minute}" data-do="rlFTime" data-val="${n}">${n}:00</button>`).join('')}</div>
   ${button('Nongshim', 1)}</div>
 ${bars}
 <div class="fpSum">${result[0]}<b>Gold lead</b>${result[1]}</div>
 </section>`
}
function echoes(ctx, r) {
  const examples = matchingGames(r)
  if (examples.length !== 2 || examples.some((g) => !g.gold)) return null
  const { minute, guess } = r.f
  const index = minute === 10 ? 0 : 1
  const played = examples.map((g) => g.gold[index])
  const jg = (v) => gold(v[1] + v[2])
  const question = `Both teams drafted the same five into Viktor. Both led at ${minute} minutes. Which team won its game?`
  const body = `Nongshim’s Yunara led by ${gold(played[1][3])}. Their Annie and Wukong combined were ${jg(played[1])}. LYON’s were ${jg(played[0])}.`
  return `<div class="fpMain fpTwins">
   ${words(
     'EWC qualifiers　/　Recorded',
     guess ? 'The richer<br><em>carry lost.</em>' : 'Same five.<br><em>Who won?</em>',
     guess ? body : question,
     guess
       ? work(ctx, r) + plain(ctx, 'rlFifthSources', 'Both drafts ' + chevron)
       : cta(ctx, 'rlFVote', 'Reveal games', 'show') + plain(ctx, 'rlFifthSources', 'Both drafts ' + chevron),
     guess
       ? plain(ctx, 'rlFVote', 'Hide results ' + redo, '')
       : plain(ctx, 'rlFScene', back + ' Back to the five', 'fix'),
   )}
   ${chart(ctx, r, examples)}</div>
   <div class="fpInfo"><span>${guess ? 'Test the entry when Annie and Wukong are behind. Two different opponents and patches can’t isolate a cause.' : 'Gold versus the opponent in the same role. Red marks a deficit. Select a team or reveal both results.'}</span>
    ${plain(ctx, 'rlFifthSources', 'Match records ' + chevron)}</div>`
}
function before(ctx, r) {
  const group = (team, names) =>
    `<span class="fpLine"><b>${team}</b>${names.map((n) => `<span>${icon(n)}${n}</span>`).join('')}</span>`
  return `<div class="fpStart">
   <button class="plain fpLocked" data-do="rlFifthDraft">${group('C9', ['Lulu', 'Yunara', 'Annie'])}${group('TL', r.study.s.liquid)}${chevron}</button>
   <div>${plain(ctx, 'rlFifthDraft', 'View the opening ' + next)}</div>
 </div>`
}
function toolbar(ctx, r) {
  const { page } = r.f
  const prev = { try: 'open', file: 'try', cut: 'try', fix: 'cut', echo: 'fix', limit: 'fix' }[page]
  const trail = {
    open: 'Opening',
    try: 'Draft',
    file: 'May 10',
    cut: 'Fourth pick',
    fix: 'Rebuild',
    echo: 'Match study',
    limit: 'Precedent',
  }
  return `<div class="fpTrail">
   ${prev ? plain(ctx, 'rlFScene', back + trail[prev], prev) : plain(ctx, 'rlFifthDraft', 'Turn 11 · Annie ' + chevron)}
   <div class="fpPath">${['open', 'try', 'file', 'cut', 'fix'].map((n, i) => `<button class="plain" aria-label="${trail[n]}" data-do="rlFScene" data-val="${n}" ${n === page ? 'aria-current="step"' : ''}><i class="${i <= pages.indexOf(page) ? 'lit' : ''}"></i></button>`).join('')}</div>
   ${plain(ctx, 'rlFifthSettings', ctx.icon('settings', 16) + ' Role filter ' + chevron)}
 </div>`
}
export function fifthView(ctx, s) {
  const r = replay(s.data, s.fifth)
  r.data = s.data
  const page = r.f.page
  const intro = page === 'open'
  const options = { open: foreword, try: attempt, cut: fracture, fix: repair, echo: repair, limit: stronger }
  const scene = page === 'file' ? source(ctx, s, r) : page === 'echo' ? echoes(ctx, r) : null
  return `<div class="fpHome fp-${page}">
   ${!intro ? toolbar(ctx, r) : ''}
   ${
     scene ||
     `<div class="fpMain">
      ${options[page](ctx, r)}
      ${plate(ctx, r)}
   </div>
   ${intro ? before(ctx, r) : strip(ctx, r)}`
   }
 </div>`
}
