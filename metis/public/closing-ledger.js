// Every mark is a map. Each series is one chronological column.
import { shortDay, label } from './partners.js'

export const filters = {
  all: 'All games',
  model: 'MĒTIS only',
  role: 'Role only',
  both: 'Both hit',
  neither: 'Both missed',
  missing: 'No call',
  extra: 'Third name after a denial',
  disputed: 'Disputed schedule',
}
export function keyFor(r) {
  if (!r.key) return 'missing'
  const model = r.hits.includes('model'),
    role = r.hits.includes(r.baseline || 'role')
  return model ? (role ? 'both' : 'model') : role ? 'role' : 'neither'
}
const matches = (r, s) =>
  s === 'extra' ? r.added : s === 'disputed' ? r.seat === 'disputed' : s === 'all' || keyFor(r) === s
const mainFilters = ['all', 'model', 'role', 'both', 'neither', 'missing']
const leagueName = (k) => ({ LCKC: 'LCK CL', 'LTA S': 'LTA South' })[k] || k
const baseline = (d) => d.baseline || 'role'
const sequel = (d) => baseline(d) === 'comfort'
const trialName = (d) => (sequel(d) ? '2026 LCK CL and NACL' : '2025 LCP and LTA South')
const ruleName = (d) => (sequel(d) ? 'team in role' : 'recent role')
const decision = (r, f = keyFor(r)) =>
  f === 'role' && r.baseline === 'comfort' ? 'Team in role only' : filters[f]
export const filterLabel = (d, k) => decision(d, k)
const sorted = (rows) =>
  [...rows].sort((a, b) => a.day.localeCompare(b.day) || a.series.localeCompare(b.series) || a.game - b.game)
const pct = (n) => (100 * n).toFixed(1) + '%'
const diff = (n) => (n > 0 ? '+' : '') + (100 * n).toFixed(2)
const who = (r) => `${r.league} · ${shortDay(r.day)} · G${r.game} · ${r.opponent} last · ${decision(r)}`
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
  <div class="fcRegion"><b>${leagueName(name)}</b><span>${league.series} series · ${league.n} games</span>
  <span aria-label="MĒTIS ${league.model.hit} hits, ${ruleName(d)} ${league[baseline(d)].hit}"><i>${league.model.hit}</i> vs ${league[baseline(d)].hit}</span></div>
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
   <b>${decision(selected)}</b>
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
function studyNav(d) {
  const link = (key, year, text, n) => {
    const here = (key === 'retest') === sequel(d)
    return `<a href="#read/${key}"${here ? ' aria-current="page"' : ''}><i>${year}</i> ${text} <small>${n}</small></a>`
  }
  return `<div role="group" class="fcStudies" aria-label="Retrospective draft studies">${link('test', 2025, 'First test', 435)}${link('retest', 2026, 'Replication', 745)}</div>`
}

export function testPage(ctx, d, filter, ref) {
  const { button, icon } = ctx,
    summary = d.summary,
    p = summary.pooled,
    selected = selectedGame(d, filter, ref)
  const control = baseline(d),
    comparison = summary.comparisons[control]
  const count = (k) => d.ledger.filter((r) => matches(r, k)).length
  const active = !mainFilters.includes(filter)
  const comparator = sequel(d) ? 'Team in role' : 'Recent role'
  const options = sequel(d) ? ['LCKC', 'NACL'] : ['LCP', 'LTA S']
  return `<article class="fcDesk fcTest ${sequel(d) ? 'fcRetest' : ''}">
 <div class="fcMast"><a href="#read">${icon('back', 16)} Two names</a>
 ${studyNav(d)}
 ${button('fcMenu', 'Change draft ' + icon('down', 15), 'plain')}${button('fcTestMethod', 'Test design ' + icon('book', 16), 'plain')}</div>
 <div class="fcStudy">
 <div class="fcFigure">
 <div class="fcTiny">${options.map(leagueName).join(' + ')}　/　Last picks identified</div>
 <h1>${p.model.hit}<em> / ${p.n}</em></h1>
 <p>Two names at turn 17. MĒTIS hit ${pct(p.model.hit / p.n)}. The strongest simple rule hit ${p[control].hit} of ${p.n}.</p>
 </div>
 <div class="fcDelta"><strong>+${comparison.extra} <em>picks.</em></strong>
 <p>MĒTIS alone caught ${count('model')} in this comparison. ${comparator} alone caught ${count('role')}. <b>${p.n - p.model.hit} MĒTIS misses</b> in all.</p></div>
 <div class="fcBound"><span>${diff(comparison.gain)} <i>pp</i></span><b>Gain over ${ruleName(d)}</b><p>${diff(comparison.lower)} pp lower bound across ${sequel(d) ? 'eight' : 'four'} comparisons. ${button('fcTestMethod', 'How we tested', 'plain')}</p></div>
 </div>
 <div class="fcChartHead"><div>${active ? `<b>${filters[filter]} · ${count(filter)}</b> ${filter === 'extra' ? 'These remain misses in the two-name test.' : 'The draft display backs the original seat.'}` : '<b>One column per series.</b> Read up from game one. <span class="fcSwipe">Scroll across for later dates.</span> Select a game to inspect it.'}</div>
 ${button('fcBrowse', 'List games ' + icon('arrow', 16), 'plain')}</div>
 <div class="fcKey" role="group" aria-label="Filter by outcome">${mainFilters
   .map(
     (f) =>
       `<button class="plain" data-do="fcFilter" data-val="${f}" aria-pressed="${filter === f}">${f === 'all' ? '' : `<span class="fcSymbol ${f}"></span>`}${filterLabel(d, f)} <b>${count(f)}</b></button>`,
   )
   .join('')}</div>
 <div class="fcTimeSet">${options.map((name) => timeline(name, d, filter, selected)).join('')}</div>
 ${cursor(ctx, selected)}
 <div class="fcFoot">
 ${sequel(d) ? button('fcThird', 'A third name? ' + icon('arrow', 15), 'plain') + button('fcSeats', 'Disputed records', 'plain') + button('fcPairs', 'Before the bans', 'plain') : '<a href="#read/retest">Repeat in two other leagues ' + icon('arrow', 15) + '</a>'}
 <span>Cloud9 separately　/　${d.c9.opponents.model} of ${d.c9.opponents.n} opponents’ final picks</span>
 ${button('fcTestNote', 'Save results', 'plain')}
 ${button('fcBlind', 'Try a blind draft ' + icon('arrow', 15), 'textlink')}
 </div></article>`
}
export function gameList(ctx, d, f) {
  return `<div class="fcChoose">
 <p>${filterLabel(d, f)}. Each row names the team with the last pick. Missing actions cost every rule a miss.</p>
 <input type="search" class="fcSearch" aria-label="Filter test games" placeholder="Find a team, league or date">
 <div class="fcCaseList">${d.ledger
   .filter((r) => matches(r, f))
   .map(
     (
       r,
     ) => `<button class="plain" data-do="${r.key ? 'fcTarget' : 'fcTestMethod'}" data-val="${r.ref}" data-lookup="${r.day}">
 <span>${r.league} · ${shortDay(r.day)} · G${r.game}</span>
 <b>${r.opponent}</b>
 <span><span class="fcSymbol ${keyFor(r)}"></span> ${decision(r)}　${ctx.icon('arrow', 14)}</span></button>`,
   )
   .join('')}
 </div><p class="fcNone" hidden>No matching game.</p>
 </div>`
}
function groups(d) {
  const { pooled, later, leagues } = d.summary
  return [
    ...Object.entries(leagues).map(([name, row]) => [leagueName(name), row]),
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
    x = s.comparisons[baseline(d)]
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
  <p>${sequel(d) ? 'The model stayed frozen at its September 2025 fit. Neither 2026 league entered training.' : 'Only other leagues entered fitting in 2025. Each forecast uses the latest prior fit.'} Earlier eligible maps can supply role and player evidence. Each series waits six hours from its final map timestamp. The current series contributes locks and expired bans only.</p>
  <p>MĒTIS scored ${pct(p.model.hit / p.n)} against ${pct(p[baseline(d)].hit / p.n)} for the strongest registered baseline. On each comparison the target was five percentage points overall and a positive difference in both leagues and on later maps.</p>
  <p>All four simultaneous one-sided 95% lower bounds cleared zero. We drew whole series within league ${s.draws.toLocaleString('en-US')} times and adjusted for ${sequel(d) ? 'eight tests across two questions' : 'four tests'}. Teams and patches recur. Removing ${x.excluded} from the closing seat cuts the lead to ${diff(x.worstLeaveOut)} points.</p>
  <h4>Misses stay in view</h4>
  ${sequel(d) ? `<p>${d.cost.model.denied} drafts lost a model name at turns 18–19. Incomplete or repeated actions cost every method ${p.quarantined} misses. One final pick, Master Yi, had no earlier start in the eligible field. The comparison measures a recorded choice, with no inference about winning the game.</p><p>${buttonFor(ctx, 'fcSeats', 'Check disputed orders')}　${buttonFor(ctx, 'fcThird', 'Cost of a third name')}　${buttonFor(ctx, 'fcPairs', 'First-use pairs')}</p>` : `<p>${p.model.taken} of ${p.model.slots} suggestions were taken before the last turn. Five series with missing bans cost all methods ${p.quarantined} misses. One LCP fixture lacked its opening map. Counting those three as misses too gives ${p.model.hit}/${p.n + 3}. The study measures recall on a recorded path. It cannot score a different pair or establish a winning draft.</p>`}
  <p>Sources · ChainCC and Leaguepedia. The build includes the decision rules, predictions, outcomes and independent check under docs/${sequel(d) ? 'CHALLENGE' : 'CLOSING'}.md.</p>
  ${ctx.button('fcTestNote', 'Save results', 'primary')}
 </div>`
}
export function testNote(d) {
  const x = d.summary.comparisons[baseline(d)]
  return [
    'MĒTIS   /   TWO NAMES',
    'Retrospective · turn 17 · ' + trialName(d),
    `Hit if either fixed name matches the actual turn 20. No refills. All ${d.summary.pooled.quarantined} quarantined maps count as misses.`,
    '',
    columns.join(' | '),
    ...groups(d).map((g, i) => (i === 4 ? '\nSeparate Cloud9 rehearsal · 2026\n' : '') + g.join(' | ')),
    '',
    'Model vs ' +
      ruleName(d) +
      ' · ' +
      diff(x.gain) +
      ' pp · simultaneous one-sided 95% lower bound ' +
      diff(x.lower) +
      ' pp',
    'Paired within-league series bootstrap · ' + d.summary.draws + ' draws. Teams and patches recur.',
    ...(sequel(d)
      ? [
          'In the 2026 repeat, the ChainCC first pick agreed with all 745 draft displays. A separate schedule field disagreed on 43 games. See docs/CHALLENGE_ORDER.md.',
          'Additional preparation · ' +
            d.cost.model.added +
            ' extra hits for ' +
            d.cost.model.prepared +
            ' third names held. Separate from the main score.',
          'Before the series · ' +
            d.pairs.hits.model +
            '/' +
            d.pairs.n +
            ' first-use pair hits, tied with the other-leagues rule. This failed the registered test.',
        ]
      : []),
    'Sources and limitations · docs/' + (sequel(d) ? 'CHALLENGE' : 'CLOSING') + '.md · metis/open/NOTICE.md',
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

const buttonFor = (ctx, key, text) => ctx.button(key, text + ' ' + ctx.icon('arrow', 15), 'textlink')

function summaryTable(head, rows) {
  return `<div class="tablewrap"><table class="fcEvidence"><thead><tr>${head.map((k) => `<th>${k}</th>`).join('')}</tr></thead>
 <tbody>${rows.map((row, i) => `<tr class="${i === 0 ? 'lead' : ''}">${row.map((k) => `<td>${k}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
}

export function seatReview(ctx, d) {
  const groups = [
    ['Registered', 'primary'],
    ['Reverse 43', 'disputed'],
    ['Omit affected series', 'drop'],
    ['Reverse 299', 'allUnknown'],
  ]
  return `<div class="fcNotes">
 <div class="fcTiny">After scoring　/　Check the order</div>
 <h3>Red picked first ${d.split.red.n} times.</h3>
 <p>A team’s side and its draft order can differ. The ChainCC first-pick flag and the Leaguepedia draft display agree on every map. Leaguepedia’s separate schedule field disagrees on 43 and is blank on 256. Games of Legends supports the original seat in all 43 conflicts.</p>
 ${summaryTable(
   ['History', 'Games', 'MĒTIS', 'Role', 'Team in role'],
   groups.map(([name, k]) => {
     const s = d.sensitivity[k]
     return [name, s.n, s.hits.model, s.hits.role, s.hits.comfort]
   }),
 )}
 <p>Each change rebuilds the later histories too. Dropping all 27 disputed series removes 70 games. The last stress test also reverses every blank. Only the first row counts toward the registered comparison.</p>
 <p>See docs/CHALLENGE_ORDER.md for individual game links. The sources may share data.</p>
 ${ctx.button('fcFilter', 'Locate the 43 conflicts ' + ctx.icon('arrow', 16), 'primary', 'disputed')}
 </div>`
}

export function thirdName(ctx, d) {
  const m = d.cost.model
  return `<div class="fcNotes">
 <div class="fcTiny">Preparation cost　/　Separate test</div>
 <h3>Is a third name worth it?</h3>
 <p>Keep the original two. Prepare a third name for every draft. Use it only if one of the first two disappears and the third stays open. In the test, that bought <b>one more hit per ${(m.prepared / m.added).toFixed(1)} extra names prepared</b>.</p>
 <div class="fcCost">${[
   [m.prepared, 'Prepared'],
   [m.denied, 'Lost a name'],
   [m.added, 'Added a hit'],
 ]
   .map(
     ([n, label]) =>
       `<div><b>${label}</b><i style="--extent:${(100 * n) / m.prepared}%"></i><strong>${n}</strong></div>`,
   )
   .join('')}</div>
 ${summaryTable(
   ['Ranking', 'Prepared', 'Denied', 'Available', 'Added hits'],
   [
     ['MĒTIS', 'model'],
     ['Team in role', 'comfort'],
     ['Recent role', 'role'],
     ['Team', 'team'],
     ['Field', 'field'],
   ].map(([label, k]) => {
     const c = d.cost[k]
     return [label, c.prepared, c.denied, c.callable, '+' + c.added]
   }),
 )}
 <p>The recent-role rule gained two more than MĒTIS from the extra slot. All additional hits stay out of the two-name score. Try the game where T1 Academy saved Shen for support.</p>
 <div class="fcButtons">${ctx.button('fcFilter', 'Find all ' + m.added + ' ' + ctx.icon('arrow', 16), 'primary', 'extra')}
 ${ctx.button('fcOpen','T1 Academy · Game 2 '+ctx.icon('arrow',16),'textlink','r722')}</div>
 </div>`
}

export function pairEvidence(ctx, d, choice) {
  const p = d.pairs,
    k = choice === 'alone' ? 'alone' : 'missed',
    s = p.examples[k],
    e = s.evidence
  const who = (key, text) => ctx.button('fcPairs', text, key === k ? 'active' : '', key)
  const teamCalls = (m, title) =>
    `<tr class="${s.hits.includes(m) ? 'lead' : ''}"><td>${title}</td>${s.tips[m].map((pair) => `<td>${pair.join(' + ')}</td>`).join('')}<td>${s.hits.includes(m) ? 'Hit' : 'Miss'}</td></tr>`
  return `<div class="fcNotes">
 <div class="fcTiny">Separate test　/　First use this season</div>
 <h3>${p.hits.model} of ${p.n}. A tie.</h3>
 <p>Before a single ban, name two pairs the team has never fielded together in this competition in 2026. Each champion needs at least two prior picks. A hit requires a pair on the same five this series.</p>
 <p>The model tied a simple rule favoring pairs seen in other leagues. <b>${p.spots.false} of ${p.spots.offered.toLocaleString('en-US')} suggested pairs never appeared in the targeted series.</b> ${p.blank} club appearances offered no eligible pair.</p>
 <div class="fcButtons">${who('missed', 'First miss vs the rule')}${who('alone', 'First model-only hit')}</div>
 <h4>${s.team} · ${shortDay(s.day)}</h4>
 <p>${s.starts} earlier games. ${s.pool} eligible pairs. In game ${s.number} against ${s.vs}, they fielded <strong>${e.pair.join(' and ')}</strong> together.</p>
 <div class="fcDoubles">${e.pair.map((c, i) => `<div>${label(c)} <b>${e.picks[i]} earlier picks</b><small>Last · ${shortDay(e.witness[i].day)} vs ${e.witness[i].vs}, G${e.witness[i].number}</small></div>`).join('')}</div>
 <p>In the previous 42 days, the pair had ${e.home} local appearances and ${e.away} in outside leagues. Prior exposure cannot prove an idea traveled between teams.</p>
 <div class="tablewrap"><table class="fcEvidence"><thead><tr><th>Rule</th><th>First call</th><th>Second call</th><th>Result</th></tr></thead><tbody>${teamCalls('model', 'MĒTIS')}${teamCalls('foreign', 'Other leagues')}${teamCalls('local', 'Local')}${teamCalls('club', 'Club')}${teamCalls('combined', 'Combined')}</tbody></table></div>
 <p>These are the first examples in calendar order that met each condition. The two-name test asks a different question. Source · ${s.ref} · docs/CHALLENGE.md</p>
 ${s.key ? ctx.button('fcOpen', 'Open that draft at turn 17 ' + ctx.icon('arrow', 16), 'primary', s.key) : ''}
 </div>`
}
