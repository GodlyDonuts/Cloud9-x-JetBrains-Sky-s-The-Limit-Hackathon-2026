// Carry a player's public top starts across leagues. No domestic history changes.
import { portrait } from './map.js'
import { label, lineup, quantify, artwork, shortDay } from './partners.js'
import { link } from './proof.js'

const picked = (d, n = 'Gwen') => d.allow.includes(n)
const early = (d) => picked(d) && !d.gwenLast
const timing = (d) => (d.gwenLast ? 'Last pick only' : early(d) ? 'Fourth or last' : 'No Gwen')
const evidence = (d, n) => d.evidence.rows.find((r) => r.name === n)
const item = (d, i) => d.cards.find((c) => c.id === i)
const pair = (c) => c.pair.join(' + ')
const fix = (s) => s.d.repair?.[s.budget]?.[s.choice]
const asList = (a) => new Intl.ListFormat('en').format(a)
const toggle = (a, x) => (a.includes(x) ? a.filter((v) => v !== x) : [...a, x])
const chips = (ns) => ns.map((n) => label(n)).join(' + ')
const model = (d) => ({ allow: d.allow, joins: d.joins, gwenLast: d.gwenLast })
const alertText = (d) =>
  d.joins.length
    ? asList(d.joins) + ' can join Wukong before the four disengage.'
    : 'The four can leave before the opposing top joins Wukong.'
const methods = (s) => (s.d.allow.length ? 'Extra tops · ' + s.d.allow.length : 'Liquid starts only')
const cite = (title, d) => `<div class="lpMeta">${title}　/　Patch ${d.evidence.patch}</div>`
const compared = (d) =>
  d.checks.find((r) => r.name === (d.joins.length ? 'Wukong' : early(d) ? 'Gwen' : 'Wukong'))
const homePlan = (d) => d.base.ids.map((i) => item(d, i)).find((c) => !c.earlier.length)
function header(ctx, s) {
  const { button, icon } = ctx
  return `<div class="lpMast trMast">
  ${s.edit ? button('trBack', icon('back', 16) + ' The choice', 'plain') : `<a href="#prep">${icon('back', 16)} Practice menu</a>`}
  <div class="lpMeta">Cloud9 × Liquid　/　Game 3　/　13 JUN 2026</div>
  ${button('trPool', methods(s) + icon('down', 13), 'plain')}
  ${button('trRules', s.d.joins.length ? 'Engage · ' + s.d.joins.join(' + ') : 'Engage rules', 'plain')}
  ${button('trReset', icon('reset', 15) + ' Reset', 'plain')}
 </div>`
}

function chart(ctx, d, key, team, year, league) {
  const { button, icon } = ctx
  const games = d.evidence.rows
    .flatMap((r) => r[key].map((x) => ({ ...x, name: r.name })))
    .sort((a, b) => a.at.localeCompare(b.at))
  const count = games.filter((g) => g.name === 'Gwen').length
  const marks = games
    .map(
      (g, i) =>
        `<path d="M${i * 6 + 3} ${g.name === 'Gwen' ? 1 : 15}V39" stroke="${g.name === 'Gwen' ? '#ffdb8c' : '#9ebdd1'}" stroke-width="${g.name === 'Gwen' ? 4 : 1.45}"/>`,
    )
    .join('')
  const rail = `<svg aria-hidden="true" viewBox="0 0 ${games.length * 6} 40" preserveAspectRatio="none">${marks}</svg>`
  return button(
    'trHistory',
    `<span><b>${team}</b><small>${league} · ${year}</small></span>
   <span class="trTape" title="One tick per game, oldest first">${rail}</span>
   <span class="trRead"><b>${count}<i> / ${games.length}</i></b>${icon('arrow', 14)}</span>`,
    'plain trYear',
    'Gwen',
  )
}

function canvas(ctx, s) {
  const d = s.d,
    g = evidence(d, 'Gwen'),
    permitted = early(d),
    failed = !d.minimum.familiar
  const { button, icon } = ctx
  const head = failed
    ? 'No safe <em>exit.</em>'
    : permitted
      ? 'TL takes <em>Gwen.</em>'
      : d.gwenLast
        ? 'Gwen <em>waits.</em>'
        : 'Whose <em>Gwen?</em>'
  const text = failed
    ? alertText(d) + ' Test an earlier exit or drop the plan.'
    : permitted
      ? `Liquid can pick Gwen before Cloud9 gets a turn. That breaks the four-plan menu.`
      : d.gwenLast
        ? 'Liquid saves Gwen for last. Cloud9 gets two picks to take her away.'
        : `No Gwen in ${d.evidence.domestic} Liquid games. Morgan played her ${g.korean} times in Korea.`
  const action = failed
    ? button('trRules', 'Review the engage ' + icon('arrow', 17), 'primary')
    : permitted
      ? button('trRepair', 'Repair the menu ' + icon('arrow', 17), 'primary') +
        button('trPermit', 'Undo Gwen', 'plain trUndo', 'Gwen')
      : d.gwenLast
        ? button('trTiming', 'Show her fourth ' + icon('arrow', 17), 'primary', 'both') +
          button('trPermit', 'Undo Gwen', 'plain trUndo', 'Gwen')
        : button('trPermit', 'Give Morgan Gwen ' + icon('arrow', 17), 'primary', 'Gwen')
  return `<div class="trHero ${failed ? 'trHot' : permitted ? 'trAway' : ''}">
    <div class="trImage">${artwork(failed ? d.joins[0] : 'Gwen')}</div>
    <section class="trTitle">
      <div class="lpMeta">${failed ? 'Model · Contest the exit' : permitted ? 'What-if　/　Liquid picks fourth' : d.gwenLast ? 'What-if　/　Liquid waits' : 'Opponent study　/　Top lane'}</div>
      <h1>${head}</h1><p>${text}</p>
      ${action}
    </section>
    <div class="trTapeDesk">
      <div class="trCaption">${icon('Top', 18)} Morgan <small>Gwen starts</small></div>
      ${chart(ctx, d, 'local', 'Team Liquid', '2026', 'LCS')}
      ${chart(ctx, d, 'games', 'BRION', '2025', 'LCK')}
      <div class="trMark"><i></i> One game <i></i> Gwen ${button('trOrder', 'Fourth or last? ' + icon('arrow', 14), 'plain')}</div>
    </div>
 </div>`
}

function branch(ctx, s) {
  const { button, icon } = ctx,
    d = s.d
  const row = compared(d)
  const now = homePlan(d)
  const fail = !d.minimum.familiar
  const dead = !row.original.length
  const chosen = now.pair.includes(row.name)
  const j = selectedJoin(d)
  const take = s.edit ? item(d, fix(s).add[0]) : now
  const step = (t, club, what, champions, kind = '', extra = '') =>
    `<div class="trBeat ${kind}"><small>${t}　/　${club} ${what}</small><b>${chips(champions)}</b>${extra}</div>`
  return `<section class="trGame" aria-label="Proposed response after turn 14">
    <div class="trFlow">
      ${step(15, 'Liquid', 'ban', [d.proof.first])}
      ${step(16, 'C9', 'ban', [d.proof.second])}
      ${step(17, 'Liquid', 'pick', [row.name], 'trTake')}
      ${step('18–19', 'C9', s.edit ? 'repair' : 'plan', take.pair, dead && !s.edit ? 'trBlocked' : '', s.edit || !dead ? '' : `<small class="trVeto">${chosen ? row.name + ' taken' : j + ' breaks it'}</small>`)}
    </div>
    ${button(!fail && !s.edit && !chosen ? 'trRole' : 'trLine', fail ? 'See who can join' : s.edit ? 'Check all last picks' : chosen ? 'Try another ban' : 'Check the lineup', 'plain trCheck')}
 </section>`
}
const selectedJoin = (d) => d.joins[0]
function outcome(ctx, s) {
  const d = s.d,
    { button, icon } = ctx,
    b = d.minimum.familiar
  const failed = !b,
    up = b && b.newPairs > d.base.newPairs
  const title = failed
    ? 'Annie breaks <em>every menu.</em>'
    : up
      ? 'One new pair <em>becomes two.</em>'
      : d.gwenLast
        ? 'One pair <em>works again.</em>'
        : 'One pair <em>fills the gaps.</em>'
  const sentence = failed
    ? `All ${d.cards.length} Cloud9 plans together still lose coverage. Against Wukong, ${asList(d.joins)} can add a third threat to two peel tools.`
    : up
      ? `Even with every prior pair available, one addition cannot cover all ${d.incoming} bans. Change one of the four plans or add a fifth.`
      : d.gwenLast
        ? `The original ${b.ties.length} four-plan menus all work again. Gwen can still answer a different top on turn 20. She can’t displace Cloud9’s pick on 18 or 19.`
        : `After an Annie ban, only banning Gragas covers every fourth. With one new pairing, Gwen + Xin Zhao is the only choice that survives every branch.`
  const main = failed
    ? button('trLine', 'Show the failed last picks ' + icon('arrow', 17), 'primary')
    : button('trProof', (up ? 'Why two pairs?' : 'Why only Gwen?') + ' ' + icon('arrow', 17), 'primary')
  return `<div class="trOutcome" aria-live="polite">
  <div><div class="lpMeta">Model　/　Before the bans</div><h2>${title}</h2></div>
  <p>${sentence}</p>
  <div class="trActions">${main}
   ${failed ? button('trRules', 'Review assumptions', 'textlink') : button('trPool', 'Compare the other picks', 'textlink')}
  </div>
 </div>`
}
function credits(ctx, s) {
  const { button, icon } = ctx
  return `<div class="ptBottom trLinks">
  ${button('trHistory', 'Morgan’s game log ' + icon('arrow', 14), 'plain', 'Gwen')}
  ${button('trStudy', 'What we tested ' + icon('arrow', 14), 'plain')}
  ${button('trSave', 'Export scouting note', 'plain')}
  ${button('trBook', s.edit ? 'Open the repaired menu' : 'Test the original four', 'plain')}
 </div><footer><span>MĒTIS　/　Opponent history · Model</span>${button('about', 'Sources & assumptions　↗', 'plain')}</footer>`
}

function resultStory(s) {
  const d = s.d
  const chosen = fix(s)
  const removed = chosen.drop.map((i) => pair(item(d, i)))
  const next = item(d, chosen.add[0])
  const grouping = next.mode === 'river'
  const risk = next.mapping.Top === 'Twisted Fate'
  const pace = grouping
    ? 'Group five. Start with ' + next.tools.start.join(' and ') + '.'
    : 'Send ' + next.solo + ' top. ' + next.holder + ' clears before rotating.'
  return { next, risk, pace, removed }
}

function change(ctx, s) {
  const { button, icon } = ctx,
    d = s.d
  const chosen = fix(s),
    keep = s.budget === 'preserve'
  const { next, pace, removed } = resultStory(s)
  const added = next.pair.find((x) => x !== 'Wukong' && x !== 'Xin Zhao') || next.pair[0]
  const header = removed.length ? 'Replace ' + removed[0] : 'Keep the original four'
  const choices = d.repair[s.budget]
  return `<div class="trWrite">
   <div class="trRepairArt" data-art="${added}">
     ${artwork(added)}
     <div class="trCall">
       <div class="lpMeta">${header}</div><h1>${added} <em>in.</em></h1>
       <p>${d.players.F.Top} · ${next.mapping.Top} top　/　${d.players.F.Mid} · ${next.mapping.Mid} mid</p>
       <p>${pace}</p>
     </div>
   </div>
   <section class="trPrice">
    <div class="lpMeta">Rehearsal cost　/　${chosen.newPairs} new pairs</div>
    <h2>${keep ? 'Add a <em>fifth.</em>' : 'Keep <em>four.</em>'}</h2>
    <div class="trTerms">
      ${['change', 'preserve'].map((k, i) => `<button data-do="trBudget" data-val="${k}" aria-pressed="${s.budget === k}">${i ? 'Add a plan' : 'Swap a plan'}</button>`).join('')}
    </div>
    <p>${keep ? 'Keep all four assignments. Add one of these pairs.' : 'Keep three assignments. Either swap below covers all ' + d.incoming + ' incoming bans.'}</p>
    <div class="trCandidate">
      ${choices
        .map((row, i) => {
          const c = item(d, row.add[0])
          return `<button class="plain" data-do="trPick" data-val="${i}" aria-pressed="${i === s.choice}"><span class="trDuo">${c.pair.map(portrait).join('')}</span>${pair(c)} ${icon('arrow', 15)}</button>`
        })
        .join('')}
    </div>
    ${button('trBook', 'Use this menu ' + icon('arrow', 16), 'primary')}
   </section>
 </div>
 ${branch(ctx, s)}
 <section class="trRisk">
  <div><span class="lpMeta">Prior starts · C9</span>
   <h2>Who needs <em>practice?</em></h2>
  </div>
  <div class="trRoleStrip">
   ${['Top', 'Jungle', 'Mid', 'Bot', 'Support'].map((k) => `<div><span>${d.players.F[k]}</span><b>${label(next.mapping[k])}</b><small>${quantify(next.starts[k], 'start')}</small></div>`).join('')}
  </div>
  ${button('trRole', 'View evidence ' + icon('arrow', 16), 'textlink')}
 </section>`
}

function page(ctx, s) {
  return `<article class="trDesk">${header(ctx, s)}
   ${s.edit ? change(ctx, s) : canvas(ctx, s) + branch(ctx, s) + outcome(ctx, s)}
   ${credits(ctx, s)}</article>`
}

function chronicle(ctx, s, name, all = false) {
  const d = s.d,
    r = evidence(d, name),
    { esc, button, icon } = ctx
  const games = all ? d.evidence.rows.flatMap((z) => z.games.map((g) => ({ ...g, name: z.name }))) : r.games
  const sources = `${link('https://chaincc.lol/free/data/', 'ChainCC · CC BY 4.0')}　${link('https://gol.gg/players/player-matchlist/2545/season-S15/split-ALL/tournament-ALL/', 'Morgan in 2025')}　${link('https://gol.gg/players/player-matchlist/2545/season-S16/split-ALL/tournament-ALL/', '2026 profile')}`
  const log = (games, showName) =>
    `<div class="trLog">${[...games]
      .sort((a, b) => b.at.localeCompare(a.at))
      .map(
        (g) => `<div>
    <span>${shortDay(g.at)}<small>${g.at.slice(0, 4)}</small></span>
    <span>${esc(g.vs)} · G${g.game}<small>${esc(g.reference)}</small></span>
    ${showName ? label(g.name) : `<span>Patch ${g.patch}</span>`}</div>`,
      )
      .join('')}</div>`
  return `<div class="lpNotes trNotes">
  <div class="lpMeta">Observed　/　Top · Morgan</div>
  <h3>${all ? 'The BRION season' : name + ' across two teams'}</h3>
  <p>${all ? `${d.evidence.prior} LCK games with HANJIN BRION across ${d.evidence.priorSeries} reconstructed series.` : `Morgan made ${quantify(r.korean, 'start')} on ${name} top across ${quantify(r.series, 'LCK series', 'LCK series')} in 2025. He had ${quantify(r.lcs, 'such start')} in ${d.evidence.starts} Liquid games before the June draft.`}</p>
  ${!all && r.state === 'extra' ? button('trPermit', (picked(d, name) ? 'Remove ' : 'Allow ') + name + ' top ' + icon('arrow', 14), 'primary', name) : ''}
  <h4>${d.evidence.team}　/　2025</h4>
  ${games.length ? log(games, all) : '<p>No appearances in this cohort.</p>'}
  ${
    !all
      ? `<h4>Team Liquid　/　2026</h4>${r.local.length ? log(r.local, false) : `<p>No ${name} start at top for Liquid in the scouting window. The cutoff is ${d.evidence.cutoff} UTC, with a six-hour buffer.</p>`}
   ${button('trSeason', 'See all ' + d.evidence.prior + ' LCK starts', 'textlink')}`
      : ''
  }
  <h4>What carries over?</h4>
  <p>The source files link by handle and role. Both seasons match the same independent player profile. Earlier starts warrant asking the staff. Current readiness, priority and practice with this roster remain unknown.</p>
  <p>${sources}</p>
 </div>`
}

// This audit is retrospective. The role labels are visible only in older games.
function order(ctx, s) {
  const d = s.d,
    e = d.evidence,
    o = e.order
  const { esc, icon } = ctx
  const current = d.gwenLast ? 'late' : early(d) ? 'both' : 'never'
  const option = (value, title, turns) =>
    `<button data-do="trTiming" data-val="${value}" class="plain" aria-pressed="${current === value}">${title}<small>${turns}</small></button>`
  const reference = {
    LOLTMNT01_394402: ['hu45rUZfRkY', 10040, 10120],
    LOLTMNT01_382460: ['W47-pMp266Y', 22320, 22400],
  }
  const films = (g) => {
    if (!reference[g.reference]) return esc(g.reference)
    const [id, first, last] = reference[g.reference]
    const still = (at, text) => link('https://www.youtube.com/watch?v=' + id + '&amp;t=' + at + 's', text)
    return still(first, 'Fourth') + '　' + still(last, 'Last')
  }
  const row = (g) =>
    `<div class="trOrdinal">
      <span><b>${esc(g.vs)} · G${g.game}</b><small>${shortDay(g.at)} UTC　/　${g.patch}</small></span>
      <span>${label(g.fourth)}<small>${g.topAt === 17 ? 'Top' : g.jungleAt === 17 ? 'Jungle' : 'Other role'}</small></span>
      <span>${icon('arrow', 16)}</span>
      <span>${label(g.last)}<small>${g.topAt === 20 ? 'Top' : g.jungleAt === 20 ? 'Jungle' : 'Other role'}</small></span>
      <small>${films(g)}</small>
    </div>`
  return `<div class="lpNotes trNotes trOrder">
    <div class="lpMeta">Liquid · 2026　/　Observed order</div>
    <h3>Would they show top fourth?</h3>
    <p>Gwen was available when Liquid picked Morgan’s eventual champion in ${o.eligible} of ${e.starts} games. In just ${o.paired} games, Liquid picked second, Gwen was open and both top and jungle were still due after bans.</p>
    <div class="trTwo" aria-label="Watch the fourth and last picks in the LCS broadcast">
    ${o.games
      .filter((g) => g.both)
      .map(row)
      .join('')}
    </div>
    <p>Liquid took jungle fourth both times. Two games can’t establish a habit. Across all ${o.late} second-pick drafts with Gwen open and top still due, Liquid showed top fourth ${o.at17} times.</p>
    <details><summary>See all ${o.late} drafts</summary>
      ${o.games
        .filter((g) => g.late)
        .map(row)
        .join('')}
      <p>Fourth → last is turn 17 → 20. Roles come from the eventual lineup. An earlier flex could have left more options open. Dates in UTC. ${link('https://chaincc.lol/free/data/', 'ChainCC · CC BY 4.0')}</p>
    </details>
    <div class="lpMeta">What-if　/　Give Liquid Gwen</div>
    <p>Cloud9 picks twice in between. If Liquid waits, Cloud9 can take her away.</p>
    <div class="trChoose">
      ${option('never', 'Exclude Gwen', 'No prior TL start')}
      ${option('late', 'Last only', 'Turn 20')}
      ${option('both', 'Fourth or last', 'Turns 17 or 20')}
    </div>
   </div>`
}

function pool(ctx, s) {
  const d = s.d,
    { button, icon } = ctx
  const e = d.evidence
  const rows = e.extras
    .map((name) => evidence(d, name))
    .sort((a, b) => b.series - a.series || a.name.localeCompare(b.name))
  return `<div class="lpNotes trNotes">
  <div class="lpMeta">Staff decision　/　Extra top permissions</div>
  <h3>How far back do you scout?</h3>
  <p>Of Morgan’s ${e.rows.filter((r) => r.korean).length} LCK champions, ${e.extras.length} are free here and absent from his Liquid top pool. Give him one at a time or test a full window. The other four roles and all recorded starts stay fixed.</p>
  <div class="trTable trPerm">
     <div><span>Top pick</span><span>LCK series</span><span>TL starts</span><span>Allow</span></div>
     ${rows
       .map(
         (row) => `<div>
        ${button('trHistory', label(row.name) + icon('arrow', 13), 'plain', row.name)}
        <span>${row.series}</span><span>${row.lcs}</span>
        <button class="plain" data-do="trToggle" data-val="${ctx.esc(row.name)}" aria-pressed="${picked(d, row.name)}" aria-label="${picked(d, row.name) ? 'On' : 'Off'} for ${ctx.esc(row.name)} top">${picked(d, row.name) ? 'On' : 'Off'}</button>
      </div>`,
       )
       .join('')}
  </div>
  <div class="trOptions">${button('trScope', 'All ' + e.extras.length, 'plain', 'all')}${button('trScope', 'At least two series', 'plain', 'two')}${button('trScope', 'Clear additions', 'plain', 'none')}</div>
  <div class="trQuota" role="status">${d.minimum.familiar ? quantify(d.minimum.familiar.newPairs, 'new pair') + ' · ' + quantify(d.minimum.familiar.plans, 'plan') : 'No covering menu'} <small>${d.allow.length ? 'Morgan can also take ' + asList(d.allow) + '.' : 'Only Liquid starts count.'} ${d.gwenLast ? 'Gwen is held until last.' : ''} ${d.joins.length ? alertText(d) : ''}</small></div>
  ${button('close', 'Use this pool ' + icon('arrow', 15), 'primary')}
  ${button('trSummary', 'Compare all single additions', 'textlink')}
 </div>`
}

function table(ctx, s, rows) {
  return `<div class="lpNotes trNotes">
  <div class="lpMeta">Top pool　/　Sensitivity analysis</div>
  <h3>One pick changes the cost.</h3>
  <p>Start each row from Liquid’s role pool. Allow the named top, keeping the original engage rules. Minimize new role pairs, then plans. Every row checks ${s.d.incoming} legal incoming bans.</p>
  <div class="trTable">
   <div><span>Extra picks</span><span>New pairs</span><span>Plans</span><span>Ties</span></div>
   ${rows
     .map((r) => {
       const b = r.familiar
       return `<div><span>${r.name === 'Domestic' ? 'None' : r.name}</span><span>${b?.newPairs ?? '—'}</span><span>${b?.plans ?? '—'}</span><span>${b?.ties.length ?? 0}</span></div>`
     })
     .join('')}
  </div>
  <p>Two series admits ${asList(s.d.evidence.repeated)}. All starts also admits ${asList(s.d.evidence.extras.filter((x) => !s.d.evidence.repeated.includes(x)))}. These windows cover starts from the prior LCK season, excluding unavailable champions.</p>
  ${ctx.button('trPool', 'Choose permissions', 'primary')}
 </div>`
}

function joinRules(ctx, s) {
  const d = s.d,
    { button, icon } = ctx
  return `<div class="lpNotes trNotes">
   ${cite('Coach challenge · Model', d)}
   <h3>Can their top join?</h3>
   <p>Wukong and Neeko threaten the four. Xin Zhao and Lulu each get one peel credit. If a top laner reaches them before they exit, allow one more engage only when that champion plays alongside Wukong. Both pick orders count.</p>
   ${['Shen', 'Camille']
     .map(
       (
         who,
         i,
       ) => `<button data-do="trJoin" class="plain ptRow" data-val="${who}" aria-pressed="${d.joins.includes(who)}">
    <span><b>${label(who)}</b><small>${i ? 'Hookshot and Hextech Ultimatum reach the back line.' : 'Stand United delivers Shen close enough to taunt.'}</small></span>
    <span>${d.joins.includes(who) ? 'On' : 'Off'}</span></button>`,
     )
     .join('')}
   <div class="trQuota" role="status">${d.forcing.length ? 'No full menu' : 'Coverage holds'} <small>${d.forcing.length ? asList(d.forcing.map((f) => f.name)) + ' forces a gap. Changing Cloud9’s last ban cannot save the full menu.' : 'Check that Gwen can hold side and both groups can disengage.'}</small></div>
   ${button('close', 'Apply this ruling ' + icon('arrow', 15), 'primary')}
   ${d.forcing.length ? button('trLine', 'Which pairs fail?', 'textlink') : ''}
   <p>Only the extra engage changes. Reaching the four depends on positioning, timing, vision and remaining spells. This rule is an objection to test in practice.</p>
   <p>${link('https://www.leagueoflegends.com/en-us/champions/shen/', 'Shen abilities')}　${link('https://www.leagueoflegends.com/en-us/champions/camille/', 'Camille abilities')}</p>
  </div>`
}

function proof(ctx, s, all = false) {
  const { button, icon } = ctx,
    d = s.d,
    p = d.proof
  const subset = p.rows.filter((a) => a.fourthOK)
  const head = !p.literal
    ? 'No reply ban holds.'
    : p.passing.length
      ? 'Why only Gwen?'
      : 'Every top can be taken.'
  if (!p.literal) return failures(ctx, s)
  return `<div class="lpNotes trNotes">
   <div class="lpMeta">One new pairing　/　${d.incoming} bans</div>
   <h3>${head}</h3>
   <p>Give Cloud9 all ${p.prior.length} assignments using prior role pairs. Let them prepare a single new pair, in every permitted assignment. We tried ${p.rows.length} choices.</p>
   <p>Liquid bans Annie. With the full inventory, ${p.literal} of ${p.replyCount} Cloud9 bans works. Cloud9 must ban ${asList(p.possible)}. If Liquid picks Wukong fourth, the shortlist falls to ${subset.length}.</p>
   <div class="trEvidence">
    ${(all ? p.rows : subset)
      .map((r) => {
        const c = item(d, r.ids[0])
        const failure = r.collision.length
          ? `Liquid can take ${asList(r.collision)} fourth.`
          : !r.fourthOK
            ? 'No Wukong answer.'
            : r.firsts.length
              ? `Gaps after ${asList(r.firsts)}.`
              : 'Answers every incoming ban.'
        return `<div><span>${chips(c.pair)}</span><span class="${r.passes ? 'trYes' : ''}">${failure}</span></div>`
      })
      .join('')}
   </div>
   <p>${d.gwenLast ? 'Liquid can take Ambessa or K’Sante fourth. Holding Gwen for last leaves her available to Cloud9 on turns 18 and 19.' : early(d) ? 'Once Gwen is in Morgan’s pool, Liquid can take any of these three tops first. There is no new pairing left that covers every branch.' : 'Cloud9 must pick twice after Liquid picks once. Taking Ambessa or K’Sante first removes that answer. Liquid had no earlier picks on Gwen in the scouting window, so the original model leaves her to Cloud9.'}</p>
   <div class="trOptions">
    ${button('trPermute', all ? 'Show the shortlist' : 'Check all ' + p.rows.length, 'plain', all ? 'short' : 'all')}
    ${button('trBans', 'Compare all bans ' + icon('arrow', 14), 'plain')}
   </div>
   ${button('trPermit', picked(d) ? 'Remove Gwen from Liquid’s pool' : 'Give Morgan Gwen', 'primary', 'Gwen')}
   ${button('trHistory', 'See Morgan’s games', 'textlink', 'Gwen')}
 </div>`
}
function bans(ctx, s) {
  const d = s.d,
    p = d.proof
  const rows = p.bans.slice().sort((a, b) => a.gaps.length - b.gaps.length || a.plan.length - b.plan.length)
  return `<div class="lpNotes trNotes"><div class="lpMeta">After Annie　/　${p.replyCount} Cloud9 bans</div>
  <h3>Can another ban save it?</h3>
  <p>For every outgoing ban, count supported fourth picks that have no complete answer. The middle column gives Cloud9 all ${d.cards.length} plans. The right column uses the original four.</p>
  <div class="trEvidence trBans"><div><span>C9 ban</span><span>Full inventory</span><span>Original four</span></div>
    ${rows.map((r) => `<div><span>${r.name === 'Other' ? 'Other × ' + r.count : label(r.name)}</span>${[r.gaps, r.plan].map((g) => `<span class="${g.length ? '' : 'trYes'}">${!r.fourths ? 'Empty' : !g.length ? 'Covered' : g.length < 3 ? g.join(' · ') : g.length + ' gaps'}</span>`).join('')}</div>`).join('')}
  </div>
  <p>Other covers all names that neither side can use here. The full inventory allows any number of new pairs.</p>
  ${ctx.button('trProof', 'Back to the test', 'primary')}
 </div>`
}
function failures(ctx, s) {
  const d = s.d
  return `<div class="lpNotes trNotes">
   ${cite('Wukong fourth　/　Engage ruling', d)}
   <h3>One threat gets through.</h3>
   <p>After Annie and Gragas, the same three finishes used to survive Wukong. Now each leaves a last pick that can reach the four. All ${d.proof.replyCount} possible ban replies to Annie leave some fourth uncovered.</p>
   ${d.challenged
     .map(
       (r) => `<div class="lpRecord"><h4>${chips(r.pair)}</h4>
     <p>Peel · ${r.resets.join(' + ')}</p>
     ${r.stops.map((t) => `<p>${t.last} last · ${t.tools.join(' + ')} can start.</p>`).join('')}</div>`,
     )
     .join('')}
   <p>Hold the wave and positions fixed. Let the top join in one rep and stay on side in the next. Record when the four exit and whether they escape the second Cyclone. If they cannot, stop investing in the original menu.</p>
   ${ctx.button('trRules', 'Adjust the engage ruling', 'primary')}
   ${ctx.button('trBans', 'Check all bans', 'textlink')}
  </div>`
}

function roles(ctx, s) {
  const d = s.d
  const c = s.edit ? resultStory(s).next : homePlan(d)
  return `<div class="lpNotes trNotes">
  ${cite('Recorded C9 starts　/　Before the series', d)}
  <h3>${pair(c)}</h3>
  ${lineup(ctx, c.mapping, d.players.F, c.pair)}
  <p>Prior starts count each player only in the proposed role. ${c.earlier.length} co-starts for these closers. ${c.coFive} earlier games with these exact five assignments.</p>
  ${['Top', 'Jungle', 'Mid', 'Bot', 'Support']
    .map((role) => {
      const name = c.mapping[role],
        rows = d.priorStarts[role][name]
      return `<div class="lpRecord"><h4>${label(name)} <span>${d.players.F[role]} · ${role} · ${quantify(rows.length, 'start')}</span></h4>
         <p>${rows.map((g) => shortDay(g.at) + ' vs ' + g.vs + ' G' + g.game).join('　/　') || 'No earlier starts.'}</p></div>`
    })
    .join('')}
  <p>All prior role starts are observations. Pair costs ignore how recently they practiced together. Confirm readiness for the specific five.</p>
  ${ctx.button('trBook', s.edit ? 'Use this menu' : 'Open the original menu', 'primary')}
 </div>`
}
function line(ctx, s, result) {
  const { next } = resultStory(s)
  const a = result.line.answers.find((r) => r.assignments.some((t) => t.id === next.id))
  if (!a?.works || !a.trials.length || a.trials.some((t) => t.reasons.length))
    throw Error('This assignment no longer covers the Gwen branch.')
  return `<div class="lpNotes trNotes">
  <div class="lpMeta">Annie → Gragas → Gwen　/　What-if draft</div>
  <h3>${pair(next)}</h3>
  ${lineup(ctx, next.mapping, s.d.players.F, next.pair)}
  <p>Cloud9 locks this five before Liquid chooses from ${a.trials.length} supported last picks. ${next.mode === 'river' ? `${next.tools.start.length} engage tools and ${next.tools.reach.length} sources of reach. Beat either peel or anchors respectively.` : `${next.solo} takes side. ${next.tools.reset.join(' and ')} cover each engage.`}</p>
  <div class="trEvidence">${a.trials
    .map(
      (t) => `<div>
    ${label(t.last)}<span>${next.mode === 'river' ? `${t.tools.reset.length} peel · ${t.tools.anchor.length} anchors` : t.tools.start.join(' + ') + ' engage'}</span></div>`,
    )
    .join('')}</div>
  <p>The model counts tools. It cannot confirm access to a carry or the timing of an exit. Require a scrim against the strongest objection before use.</p>
  ${ctx.button('trRole', 'Inspect player evidence', 'primary')}
 </div>`
}
function methodsNote(ctx, s) {
  const d = s.d
  return `<div class="lpNotes trNotes">
   ${cite('Retrospective challenge', d)}
   <h3>Who did we leave out?</h3>
   <p>Hold the first 14 actions of Cloud9–Liquid game three fixed. All later actions here are hypothetical. The played finish featured Naafiri and Shen. ${link('https://www.youtube.com/watch?v=SO-B2H9Pko4&t=337s', 'Watch the original draft')}</p>
   <p>Start with a prior role appearance by each player, two earlier Cloud9 team picks and one for Liquid. Let Twisted Fate clear before leaving. A plan fixes five positions and the map jobs before the opposing last pick. Every supported last must pass.</p>
   <p>Freeze one four-plan menu with the fewest unseen pairs. Then change only allowed Liquid top picks or the threat posed alongside Wukong. All ${d.incoming} possible earlier Liquid bans are considered. After each, Cloud9 must have a reply that handles every supported fourth. A new pair means these players lack an earlier co-start in these roles. Their private practice, opponent intent and match result remain unknown.</p>
   <h4>Current assumptions</h4>
   <p>Additional top permissions · ${asList(d.allow) || 'none'}. Gwen · ${timing(d)}. ${alertText(d)}</p>
   <p>${d.minimum.familiar ? `${d.minimum.frontier} inclusion-minimal menus. ${d.minimum.familiar.ties.length} tie when minimizing new pairs and then assignments. The absolute minimum of ${d.minimum.compact.plans} plans requires ${d.minimum.compact.newPairs} new pairs.` : 'No set of eligible plans provides complete coverage.'}</p>
   <p>This is a selected case after inspection. The cross-region check uses older games and a different team. No statistical confidence or adoption claim is attached.</p>
   ${ctx.button('trHistory', 'See the records', 'primary', 'Gwen')}
   ${ctx.button('trSummary', 'Compare single additions', 'textlink')}
 </div>`
}

export function scoutingText(s) {
  const d = s.d,
    e = d.evidence,
    r = evidence(d, 'Gwen'),
    b = d.minimum.familiar
  const names = (ids) => ids.map((i) => pair(item(d, i))).join('   /   ')
  const selected = s.edit ? fix(s).ids : d.base.ids
  const note = [
    'MĒTIS    /    Whose Gwen?    /    Cloud9 × Team Liquid',
    'June 13, 2026 · G3, patch ' + e.patch + ' · Proposed actions after turn 14',
    '',
    'OBSERVED    Morgan · Top',
    'Team Liquid    ' + r.lcs + ' Gwen starts in ' + e.starts + ' before ' + e.cutoff + ' UTC.',
    e.team +
      '    ' +
      r.korean +
      ' Gwen starts in ' +
      e.prior +
      ' LCK games across ' +
      r.series +
      ' Gwen series.',
    ...r.games.map(
      (g) => g.at + '    ' + g.vs + ' G' + g.game + '    patch ' + g.patch + '    ' + g.reference,
    ),
    `Gwen available at Morgan’s eventual top pick    ${e.order.eligible} / ${e.starts} Liquid games`,
    `Same seat, Gwen open and top still due    top fourth ${e.order.at17} / ${e.order.late}`,
    `With both top and jungle still due    top fourth ${e.order.topFirst} / ${e.order.paired}`,
    ...e.order.games
      .filter((g) => g.both)
      .map((g) => `${g.at} UTC    ${g.vs} G${g.game}    17 ${g.fourth}    20 ${g.last}    ${g.reference}`),
    'Roles classified after the game. The examples do not establish a preference.',
    'Earlier starts justify a scouting question. Check current patch, matchup and readiness.',
    '',
    'MODEL    Allow these additional Liquid tops    ' + (asList(d.allow) || 'None'),
    'Liquid Gwen timing    ' + timing(d),
    'Additional engage alongside Wukong    ' + (asList(d.joins) || 'None'),
    'Clear then rotate. Fixed assignments must cover every supported enemy last pick.',
    'Original four    ' + names(d.base.ids),
    'Original menu gaps    ' +
      (d.originalGaps
        .map((q) => q.name + ' ban → try ' + q.witness.example + ' → uncovered ' + q.witness.gaps.join(', '))
        .join('    /    ') || 'None'),
    b
      ? `Minimum new pairs    ${b.newPairs} in ${b.plans} plans    /    ${b.ties.length} tied sets`
      : 'No covering set even with all available plans. Revisit the opening or the exit.',
  ]
  if (d.repair && d.originalGaps.length)
    for (const change of [...d.repair.change, ...d.repair.preserve])
      note.push(
        'Repair    Add ' +
          names(change.add) +
          '    ' +
          (change.drop.length ? 'Drop ' + names(change.drop) : 'Retain all four'),
      )
  note.push(
    '',
    s.edit
      ? 'SELECTED REPAIR'
      : 'ORIGINAL MENU    ' + (d.originalGaps.length ? 'INCOMPLETE' : 'Covered under the selected rule'),
  )
  for (const i of selected) {
    const c = item(d, i)
    note.push(
      pair(c) + '    ' + c.earlier.length + ' prior pair starts    ' + c.coFive + ' prior exact fives',
    )
    note.push(
      Object.keys(c.mapping)
        .map((k) => d.players.F[k] + ' on ' + c.mapping[k] + ' ' + k + ' (' + c.starts[k] + ')')
        .join('    /    '),
    )
  }
  note.push(
    '',
    'STAFF CHECK    If Gwen is credible for Morgan, compare the changed menu against Liquid Gwen fourth.',
    'Verify whether Shen or Camille can join Wukong before both groups leave.',
    'Coach __________    Morgan permission __________    First failed call __________',
    'This is a conditional draft test. No win rate or competitive intention is inferred.',
    'Sources    ChainCC · CC BY 4.0 · https://chaincc.lol/free/data/    LoL-Draft via Leaguepedia · CC BY-SA 4.0',
  )
  return note.join('\n')
}

export function travelDesk({ api, ctx, active, render, focus, show, close, save, fail, book }) {
  let s = null,
    version = 0,
    busy = false,
    error = ''
  const wide = (title, html) => show(title, html, true)
  const paint = () => {
    close()
    render()
    focus('h1')
    window.scrollTo(0, 0)
  }
  function drawer(where) {
    if (where === 'pool') wide('Opponent pool', pool(ctx, s))
    if (where === 'rules') wide('Engage conditions', joinRules(ctx, s))
  }
  async function load(situation = {}, where) {
    const token = ++version
    busy = true
    const panel = document.querySelector('dialog')
    const staying = panel?.open
    const root = staying ? panel : document.querySelector('main')
    const origin = staying ? panel.firstElementChild : null
    const pending = [...document.querySelectorAll('button[data-do^="tr"]')]
    for (const b of pending) b.setAttribute('aria-disabled', 'true')
    root.setAttribute('aria-busy', 'true')
    try {
      const data = await api('travel', { situation })
      if (token !== version) return
      s = { d: data, edit: false, budget: 'change', choice: 0 }
      error = ''
      if (!active()) return
      if (panel.open && panel.firstElementChild !== origin) {
        render()
        return
      }
      if (where && staying && panel?.open) {
        const pos = panel.scrollTop
        render()
        drawer(where)
        panel.scrollTop = pos
      } else if (staying && !panel?.open) render()
      else paint()
    } catch (e) {
      if (token === version) {
        error = e.message
        fail(e)
        if (active() && !s) render()
      }
    } finally {
      root.removeAttribute('aria-busy')
      for (const b of pending) b.removeAttribute('aria-disabled')
      if (token === version) busy = false
    }
  }
  function view() {
    if (!s) {
      if (error) return `<p class="load">${ctx.esc(error)} ${ctx.button('trReset', 'Retry')}</p>`
      if (!busy) load()
      return '<p class="load">Comparing Morgan’s two seasons…</p>'
    }
    return page(ctx, s)
  }
  function start() {
    s = null
    error = ''
    close()
    load()
    if (!active()) location.hash = 'travel'
  }
  async function act(k, v) {
    if (busy) return
    if (k === 'trReset') return load()
    if (!s) return
    const d = s.d,
      controls = model(d)
    switch (k) {
      case 'trPermit':
      case 'trToggle':
        return load(
          { ...controls, allow: toggle(controls.allow, v), gwenLast: v !== 'Gwen' && d.gwenLast },
          k === 'trToggle' ? 'pool' : '',
        )
      case 'trOrder':
        return wide('Pick order', order(ctx, s))
      case 'trTiming': {
        const allow = d.allow.filter((n) => n !== 'Gwen')
        if (v !== 'never') allow.push('Gwen')
        return load({ ...controls, allow, gwenLast: v === 'late' })
      }
      case 'trScope':
        return load(
          {
            ...controls,
            gwenLast: false,
            allow: v === 'all' ? d.evidence.extras : v === 'two' ? d.evidence.repeated : [],
          },
          'pool',
        )
      case 'trJoin':
        return load({ ...controls, joins: toggle(controls.joins, v) }, 'rules')
      case 'trPool':
        return drawer('pool')
      case 'trRules':
        return drawer('rules')
      case 'trHistory':
        return wide('Player history', chronicle(ctx, s, v))
      case 'trSeason':
        return wide('LCK season', chronicle(ctx, s, 'Gwen', true))
      case 'trRole':
        return wide('Cloud9 roles', roles(ctx, s))
      case 'trStudy':
        return wide('Study design', methodsNote(ctx, s))
      case 'trProof':
      case 'trPermute':
        return wide('One-pair test', proof(ctx, s, v === 'all'))
      case 'trBans':
        return wide('Outgoing bans', bans(ctx, s))
      case 'trSave':
        return save('metis-morgan.txt', scoutingText(s))
      case 'trSummary': {
        const token = ++version
        wide('Compare pools', '<p class="load" data-tr-pending>Testing every additional top…</p>')
        const rows = await api('travel', { kind: 'summary' })
        if (active() && token === version && document.querySelector('dialog[open] [data-tr-pending]'))
          wide('Compare pools', table(ctx, s, rows))
        break
      }
      case 'trLine': {
        if (!s.edit)
          return wide(
            'Challenge the reply',
            !d.minimum.familiar ? failures(ctx, s) : early(d) ? bans(ctx, s) : proof(ctx, s),
          )
        const token = ++version
        const query = { first: d.proof.first, second: d.proof.second, fourth: compared(d).name }
        const result = await api('travel', { kind: 'hinge', situation: controls, query })
        if (active() && token === version && s.edit) wide('Assigned last-pick test', line(ctx, s, result))
        break
      }
      case 'trRepair':
        if (!d.repair || !d.originalGaps.length) throw Error('No repair is available.')
        s.edit = true
        s.choice = 0
        s.budget = 'change'
        paint()
        break
      case 'trBack':
        s.edit = false
        paint()
        break
      case 'trBudget':
        ++version
        s.budget = v
        s.choice = 0
        render()
        break
      case 'trPick':
        ++version
        s.choice = +v
        render()
        break
      case 'trBook':
        return book(controls, s.edit ? fix(s).ids : d.base.ids)
      default:
        throw Error('Unknown player history action.')
    }
  }
  return { start, view, act }
}
