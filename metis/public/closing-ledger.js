// The 435 marks are maps. Each series is one chronological column.
import { shortDay } from './partners.js'

export const filters = {
  all: 'All games',
  model: 'MĒTIS only',
  role: 'Role only',
  both: 'Both hit',
  neither: 'Both missed',
  missing: 'No call',
}
export function keyFor(r) {
  if (!r.key) return 'missing'
  const model = r.hits.includes('model'),
    role = r.hits.includes('role')
  return model ? (role ? 'both' : 'model') : role ? 'role' : 'neither'
}
const matches = (r, s) => s === 'all' || keyFor(r) === s
const sorted = (rows) =>
  [...rows].sort((a, b) => a.day.localeCompare(b.day) || a.series.localeCompare(b.series) || a.game - b.game)
const pct = (n) => (100 * n).toFixed(1) + '%'
const diff = (n) => (n > 0 ? '+' : '') + (100 * n).toFixed(2)
const who = (r) =>
  `${r.league} · ${shortDay(r.day)} · G${r.game} · ${r.opponent} last · ${filters[keyFor(r)]}`
function timeline(name, d, filter, chosen) {
  const list = sorted(d.ledger.filter((r) => r.league === name))
  const league = d.summary.leagues[name]
  const series = new Map(list.map((r) => [r.series, []]))
  for (const r of list) series.get(r.series).push(r)
  let last = ''
  const columns = Array.from(series.values()).map((games, i) => {
    const month = new Date(games[0].day + 'T12:00Z').toLocaleString('en-GB', {
      month: 'short',
      timeZone: 'UTC',
    })
    const tick = last !== month
    last = month
    return `<div class="fcColumn ${tick ? 'fcTick' : ''}">
    ${games
      .map((r) => {
        const selected = r === chosen
        return `<button class="plain fcMark ${keyFor(r)} ${matches(r, filter) ? '' : 'faint'}" data-do="fcSpot" data-val="${r.ref}" tabindex="${selected ? 0 : -1}" title="${who(r)}" aria-label="${who(r)}" aria-pressed="${selected}"></button>`
      })
      .join('')}
    ${tick ? `<small>${month}</small>` : ''}
   </div>`
  })
  return `<section class="fcLine">
  <div class="fcRegion"><b>${name === 'LCP' ? 'LCP' : 'LTA South'}</b><span>${league.series} series · ${league.n} games</span>
  <span aria-label="MĒTIS ${league.model.hit} hits, role rule ${league.role.hit}"><i>${league.model.hit}</i> vs ${league.role.hit}</span></div>
  <div class="fcScroll">
   <div class="fcTimeline" role="group" aria-label="${name} games" style="--columns:${columns.length}">
   <div class="fcGameKey" aria-hidden="true">${[1, 2, 3, 4, 5].map((i) => `<span>G${i}</span>`).join('')}</div>${columns.join('')}
   </div>
  </div>
 </section>`
}
function cursor(ctx, selected) {
  const { button, icon } = ctx
  const action = selected.key
    ? button('fcTarget', 'Open this draft ' + icon('arrow', 16), 'primary', selected.ref)
    : button('fcTestMethod', 'Why no call?', 'textlink')
  return `<div class="fcCursor">
  ${button('fcStep', icon('back', 18) + '<span class="srOnly">Previous game in this filter</span>', 'plain', '-1')}
  <div aria-live="polite">
   <span class="fcSymbol ${keyFor(selected)}"></span>
   <b>${selected.opponent} last</b><span>${selected.league}　/　${shortDay(selected.day)}　/　G${selected.game}</span>
   <b>${filters[keyFor(selected)]}</b>
  </div>
  ${button('fcStep', icon('arrow', 18) + '<span class="srOnly">Next game in this filter</span>', 'plain', '1')}
  ${action}
 </div>`
}
export function selectedGame(d, f, ref, step = 0) {
  const rows = d.ledger.filter((r) => matches(r, f))
  const i = Math.max(
    0,
    rows.findIndex((r) => r.ref === ref),
  )
  return rows[(i + step + rows.length) % rows.length]
}
export function testPage(ctx, d, filter, ref) {
  const { button, icon } = ctx,
    summary = d.summary,
    p = summary.pooled,
    selected = selectedGame(d, filter, ref)
  const role = summary.comparisons.role
  const count = (k) => d.ledger.filter((r) => matches(r, k)).length
  return `<article class="fcDesk fcTest">
 <div class="fcMast"><a href="#read">${icon('back', 16)} Two names</a>
 <span>Retrospective test　/　LCP + LTA South　/　2025</span>
 ${button('fcMenu', 'Change draft ' + icon('down', 15), 'plain')}${button('fcTestMethod', 'Test design ' + icon('book', 16), 'plain')}</div>
 <div class="fcStudy">
 <div class="fcFigure">
 <div class="fcTiny">Last pick hits　/　Two names at turn 17</div>
 <h1>${p.model.hit}<em> / ${p.n}</em></h1>
 <p>MĒTIS got ${pct(p.model.hit / p.n)}. Picking the two leaders in the inferred role got ${p.role.hit} of ${p.n}.</p>
 </div>
 <div class="fcDelta"><strong>+${role.extra} <em>games.</em></strong>
 <p>MĒTIS caught ${count('model')} the role rule missed. The reverse happened ${count('role')} times. <b>${p.n - p.model.hit} MĒTIS misses</b> in all.</p></div>
 <div class="fcBound"><span>${diff(role.gain)} <i>pp</i></span><b>Gain over recent role</b><p>${diff(role.lower)} pp lower bound across four comparisons. ${button('fcTestMethod', 'How we tested', 'plain')}</p></div>
 </div>
 <div class="fcChartHead"><div><b>One column per series.</b> Read up from game one. Select a game, then open its draft.</div>
 ${button('fcBrowse', 'List games ' + icon('arrow', 16), 'plain')}</div>
 <div class="fcKey" role="group" aria-label="Filter by outcome">${Object.entries(filters)
   .map(
     ([f, name]) =>
       `<button class="plain" data-do="fcFilter" data-val="${f}" aria-pressed="${filter === f}">${f === 'all' ? '' : `<span class="fcSymbol ${f}"></span>`}${name} <b>${count(f)}</b></button>`,
   )
   .join('')}</div>
 <div class="fcTimeSet">${['LCP', 'LTA S'].map((name) => timeline(name, d, filter, selected)).join('')}</div>
 ${cursor(ctx, selected)}
 <div class="fcFoot">
 <span>Cloud9 separately　/　${d.c9.opponents.model} of ${d.c9.opponents.n} opponents’ final picks</span>
 ${button('fcTestNote', 'Save results', 'plain')}
 ${button('fcBlind', 'Try a blind draft ' + icon('arrow', 15), 'textlink')}
 </div></article>`
}
export function gameList(ctx, d, f) {
  return `<div class="fcChoose">
 <p>${filters[f]}. Each row names the team with the last pick. Missing actions cost every rule a miss.</p>
 <input type="search" class="fcSearch" aria-label="Filter test games" placeholder="Find a team, league or date">
 <div class="fcCaseList">${d.ledger
   .filter((r) => matches(r, f))
   .map(
     (
       r,
     ) => `<button class="plain" data-do="${r.key ? 'fcTarget' : 'fcTestMethod'}" data-val="${r.ref}" data-lookup="${r.day}">
 <span>${r.league} · ${shortDay(r.day)} · G${r.game}</span>
 <b>${r.opponent}</b>
 <span><span class="fcSymbol ${keyFor(r)}"></span> ${filters[keyFor(r)]}　${ctx.icon('arrow', 14)}</span></button>`,
   )
   .join('')}
 </div><p class="fcNone" hidden>No matching game.</p>
 </div>`
}
function groups(d) {
  const { pooled, later, leagues } = d.summary
  return [
    ['LCP', leagues.LCP],
    ['LTA South', leagues['LTA S']],
    ['Both', pooled],
    ['G2 onward', later],
    ['Opponents vs C9', d.c9.opponents],
    ['C9 last', d.c9.ourselves],
  ].map(([name, row]) => [
    name,
    row.n,
    ...['model', 'role', 'comfort', 'field', 'team'].map((m) => row[m]?.hit ?? row[m]),
  ])
}
const columns = ['Sample', 'Games', 'MĒTIS', 'Role', 'Team in role', 'Field', 'Team']
export function testMethod(ctx, d) {
  const s = d.summary,
    p = s.pooled,
    x = s.comparisons.role
  return `<div class="fcNotes">
  <div class="fcTiny">Two frozen names　/　One observed answer</div>
  <h3>Guess before the last pair.</h3>
  <p>Stop at turn 17. Give every rule the same champions seen in earlier eligible history, minus bans, picks and series locks. Keep two names even if one gets taken before 20. Score one hit when either matches the actual final pick.</p>
  <div class="tablewrap"><table class="fcEvidence"><thead><tr>${columns.map((c) => `<th>${c}</th>`).join('')}</tr></thead>
  <tbody>${groups(d)
    .map(
      (g, i) =>
        `<tr class="${i === 2 ? 'lead' : i === 4 ? 'separator' : ''}">${g.map((v) => `<td>${v}</td>`).join('')}</tr>`,
    )
    .join('')}</tbody></table></div>
  <p>The two Cloud9 rows are separate 2026 rehearsals with known examples. Of ${2 * d.c9.opponents.n} names proposed against Cloud9, only ${d.c9.opponents.supported} completed a five under default player rules.</p>
  <h4>The test was retrospective</h4>
  <p>Only other leagues entered fitting in 2025. At a fixture’s start, use the latest prior fit, historic role and player evidence, and earlier eligible games from these leagues. Each series waits six hours from its final map timestamp. The current series contributes locks and expired bans only.</p>
  <p>MĒTIS scored ${pct(p.model.hit / p.n)} against ${pct(p.role.hit / p.n)} for the strongest registered baseline. On each comparison the target was five percentage points overall and a positive difference in both leagues and on later maps.</p>
  <p>All four simultaneous one-sided 95% lower bounds cleared zero. We drew whole series within league ${s.draws.toLocaleString('en-US')} times and adjusted for four tests. Teams and patches recur. Removing ${x.excluded} from the closing seat cuts the lead to ${diff(x.worstLeaveOut)} points.</p>
  <h4>Misses stay in view</h4>
  <p>${p.model.taken} of ${p.model.slots} suggestions were taken before the last turn. Five series with missing bans cost all methods ${p.quarantined} misses. One LCP fixture lacked its opening map. Counting those three as misses too gives ${p.model.hit}/${p.n + 3}. The study measures recall on a recorded path. It cannot score a different pair or establish a winning draft.</p>
  <p>Sources · ChainCC and Leaguepedia. The build includes the decision rules, predictions, outcomes and independent check under docs/CLOSING.md.</p>
  ${ctx.button('fcTestNote', 'Save results', 'primary')}
 </div>`
}
export function testNote(d) {
  const x = d.summary.comparisons.role
  return [
    'MĒTIS   /   TWO NAMES',
    'Retrospective · turn 17 · 2025 LCP and LTA South',
    'Hit if either fixed name matches the actual turn 20. No refills. All 15 quarantined maps count as misses.',
    '',
    columns.join(' | '),
    ...groups(d).map((g, i) => (i === 4 ? '\nSeparate Cloud9 rehearsal · 2026\n' : '') + g.join(' | ')),
    '',
    'Model vs recent role · ' +
      diff(x.gain) +
      ' pp · simultaneous one-sided 95% lower bound ' +
      diff(x.lower) +
      ' pp',
    'Paired within-league series bootstrap · ' + d.summary.draws + ' draws. Teams and patches recur.',
    'Sources and limitations · docs/CLOSING.md · metis/open/NOTICE.md',
    '',
    'ID | League | Day | Game | Last seat | Rules that hit | Replay',
    ...d.ledger.map((r) =>
      [
        r.ref,
        r.league,
        r.day,
        r.game,
        r.opponent,
        r.hits.join(', ') || 'none',
        r.key ? '#read/' + r.key : 'No forecast',
      ].join(' | '),
    ),
  ].join('\n')
}
