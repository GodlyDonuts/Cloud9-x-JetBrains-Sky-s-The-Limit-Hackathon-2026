// The only public input to Liquid's reply is a champion pair. The game
// history is requested separately, and only when the film chapter is opened.
import { portrait } from './map.js'
import { gallery } from './riot/gallery.js'
import { link } from './proof.js'

const GRAND = "K'Sante"
const RIVER = ['Malphite', 'Qiyana']
const SIDE = ['Ambessa', 'Xin Zhao']
const long = { river: 'River collapse', side: 'Side pressure' }
const names = (a) => a.join(' + ')
const number = (n, noun) => n + ' ' + noun + (n === 1 ? '' : 's')
const title = (s) => s.replaceAll("'", '’')
const medallion = (c) => `<span class="qeName">${portrait(c)}${title(c)}</span>`
const double = (a) => `<span class="qeDouble">${a.map(portrait).join('')}</span>`
const ink = (c) => `<img alt="" draggable="false" src="riot/${gallery[c]}">`
const figures = (s) => `<h1 tabindex="-1">${s}</h1>`
const tag = (s) => `<div class="qeKicker">${s}</div>`
const gaps = (d) => Object.keys(d.counts).filter((f) => d.counts[f] === 0)
const ready = (d) => Object.keys(d.counts).length - gaps(d).length
const quantity = (d) => ready(d) + ' / ' + Object.keys(d.counts).length
const other = (b) => (b === 'Gragas' ? GRAND : 'Gragas')
const variants = {
  none: 'Test a spell',
  jax: 'Jax cannot start',
  neeko: 'Neeko cannot start',
  maokai: 'Maokai cannot peel',
  wall: 'Qiyana cannot zone',
  engage: 'Qiyana cannot start',
  xin: 'Xin Zhao cannot peel',
}
const rationale = {
  none: 'Twisted Fate can clear before moving. Count both Ambessa and Jax as engage.',
  jax: 'Jax never reaches a stun on the four. Keep Ambessa as engage.',
  neeko: 'Keep Neeko out of engage range for the entire setup. Seeing her alone is insufficient.',
  maokai: 'His control is spent getting in. He has nothing left to peel for his carries.',
  wall: 'The fight stays away from river, brush and walls. Withhold her zone credit.',
  engage: 'Count Qiyana as follow-up only. Someone else must force contact.',
  xin: 'His sweep cannot separate these threats from the four.',
}
function label(ctx, c, s) {
  return `<button class="plain qeSmall" data-do="${c}">${s} ${ctx.icon('arrow', 15)}</button>`
}
const main = (ctx, c, s, v = '') => ctx.button(c, s + ' ' + ctx.icon('arrow', 19), 'primary qeMain', v)
const verdict = (d, row) => {
  if (!row) return null
  const available = Object.keys(d.alternatives).filter((n) => !row.pair.includes(n))
  const modes = d.trials.filter((t) => names(t.pair) === names(row.pair))
  const common = available.filter((n) => modes.every((t) => t.lost.includes(n)))
  const proof = d.certificates[0]?.proofs[0] || []
  const last = proof.find((n) => common.includes(n)) || common[0] || row.lost[0]
  return { available, modes, common, last, blocked: common.length > 0 }
}
function plaque(ctx, s) {
  const steps = ['The bet', 'Last pick', 'Later games', 'Practice']
  return `<div class="qeMast">
 <a href="#wave/flex" aria-label="Gragas flex">${ctx.icon('back', 15)}<span>Gragas flex</span></a>
 <div class="qeSteps" role="group" aria-label="Study chapters">${steps.map((v, i) => `<button class="plain" data-do="qePage" data-val="${i}" ${s.page === i ? 'aria-current="step"' : ''}><span>0${i + 1}</span>${v}</button>`).join('')}</div>
 <button class="plain qeRestart" data-do="qeReset" aria-label="Restart">${ctx.icon('reset', 15)}<span>Restart</span></button>
 </div>`
}
function metadata(ctx, d) {
  return `<div class="qeBase"><button class="plain qeId" data-do="qeBoard">Cloud9 <em>vs</em> Liquid <i>·</i> 13 Jun 2026 <i>·</i> G3 ${ctx.icon('down', 14)}</button>
 <div><span>Model bans</span> ${medallion('Annie')} <i>→</i>
 <button class="plain qeBan" data-do="qeBan">${medallion(d.ban)} ${ctx.icon('swap', 17)}<span class="srOnly">Change Cloud9’s ban to ${other(d.ban)}</span></button></div>
 ${ctx.button('qeRules', ctx.icon('settings', 16) + variants[d.veto], 'plain qeRules' + (d.veto === 'none' ? '' : ' qeEdited'))}</div>`
}
function intent(d, s) {
  const sel = s.page === 1 ? d.fourth : null
  const keys = Object.keys(d.counts)
  const max = Math.max(...Object.values(d.counts), 1)
  const show = (f, i) => {
    const n = d.counts[f]
    const tip = title(f) + ' · ' + number(n, 'plan')
    return `<button class="plain qeSignal ${n ? '' : 'qeZero'}" data-do="qeFourth" data-val="${f}" aria-label="${tip}" aria-pressed="${f === sel}" style="--depth:${((100 * n) / max).toFixed(3)}%" tabindex="${(sel ? f === sel : i === 0) ? 0 : -1}">
   <span class="qeStem"></span>${portrait(f)}
   <span class="qeTip ${i < 4 ? 'first' : i > keys.length - 5 ? 'end' : ''}" aria-hidden="true">${tip}</span></button>`
  }
  return `<div class="qeSignalHead">
   <div><strong>${quantity(d)}</strong> Liquid fourth picks covered</div>
   <button class="plain" data-do="qeSignalList">Cloud9 plans by pick <span>↗</span></button>
 </div>
 <div class="qeSignals" role="group" aria-label="Liquid fourth picks, alphabetical. Height shows Cloud9 plans. Use arrow keys to move, then enter.">${keys.map(show).join('')}</div>`
}
function picture(a, b = '', caps = []) {
  return `<div class="qePicture ${b ? 'qeDuo' : 'qeSolo'}" aria-hidden="true">
 ${[a, b]
   .filter(Boolean)
   .map(
     (n, i) =>
       `<div class="qePanel" data-name="${n}">${ink(n)}${caps[i] ? `<div class="qeCaption"><span>${caps[i]}</span>${title(n)}</div>` : ''}</div>`,
   )
   .join('')}</div>`
}
function opening(ctx, d) {
  const failed = gaps(d)
  return `<div class="qeStage qeFirst">
 ${picture('Qiyana', '', ['Blaber　 /　 Jungle'])}
 <div class="qeCopy">
 ${tag('June 2026　 /　 Counterfactual draft')}
 ${figures('Who stops <br><em>Qiyana?</em>')}
 <p>Blaber played her in Korea. His top laner took Rumble both times. Here, Rumble is locked.</p>
 <p>Give Blaber Qiyana and stress-test the draft with one extra Liquid role from the LCS sample. ${failed.length === 1 ? 'One fourth pick leaves Cloud9 without an answer.' : failed.length ? number(failed.length, 'fourth pick') + ' leave Cloud9 without an answer.' : 'Cloud9 now has a plan for every fourth pick.'}</p>
 <div class="qeActions">${main(ctx, 'qeFourth', failed.length ? 'Reveal the pick' : 'Test a fourth pick', failed[0] || 'Maokai')}${label(ctx, 'qeHistory', 'Why Qiyana?')}</div>
 </div></div>`
}
function prefer(d, duo, mode) {
  const opts = d.trials.filter((r) => r.mode === mode)
  return opts.find((r) => names(r.pair) === names(duo)) || opts.find((r) => r.holds) || opts[0]
}
function lock(ctx, row) {
  if (!row) return ''
  return ctx.button(
    'qeLock',
    `${double(row.pair)}<span><small>${long[row.mode]}</small>${title(names(row.pair))}</span>${ctx.icon('arrow', 18)}`,
    'plain qeLock',
    row.id,
  )
}
function evidence(d, row, last) {
  const enemy = d.alternatives[last],
    us = row.tools
  if (row.mode === 'side')
    return `${enemy.start.map(title).join(', ')} can engage. ${title(row.assignment.solo)} is away. ${number(us.reset.length, 'reset')} ${us.reset.length === 1 ? 'is' : 'are'} left with the four${us.reset.length ? ' on ' + title(names(us.reset)) : ''}.`
  return `Liquid match ${number(us.start.length, 'start')} with ${number(enemy.reset.length, 'reset')} and ${number(us.reach.length, 'diver')} with ${number(enemy.anchor.length, 'frontliner')}. Cloud9 need an edge on either count.`
}
function pressured(ctx, d, s) {
  const row = d.trials.find((r) => r.id === s.selected)
  const river = prefer(d, RIVER, 'river'),
    side = prefer(d, SIDE, 'side')
  const f = title(d.fourth)
  const intro = `${tag('Liquid fourth　 /　 Turn 17')}
 ${figures(f + ' in.<br><em>Your move.</em>')}
 <p>Lock two for Cloud9. Liquid sees both champions before taking the last pick.</p>
 <div class="qeOptions">${lock(ctx, river)}${lock(ctx, side)}</div>`
  const all = label(ctx, 'qePairs', 'Inspect all ' + d.pairs + ' pairs')
  if (!row)
    return `<div class="qeStage qeChoose">${picture(d.fourth, '', ['Liquid　 /　 04'])}<div class="qeCopy">${intro}<div class="qeActions">${all}</div></div></div>`
  const { last, blocked, available } = verdict(d, row)
  const swap = row.mode === 'side' ? river : side
  const head = row.holds
    ? 'The ' + row.mode + '<br><em>holds.</em>'
    : blocked
      ? title(last) + ' <br><em>' + (row.mode === 'side' ? 'reaches four.' : 'holds river.') + '</em>'
      : 'Change<br><em>the plan.</em>'
  const explain = row.holds
    ? `${long[row.mode]} covers ${available.length === 1 ? 'the only legal last pick' : 'all ' + available.length + ' legal last picks'} against ${f} fourth. ${d.veto === 'none' ? 'Check the jobs before booking the drill.' : rationale[d.veto]}`
    : blocked
      ? evidence(d, row, last)
      : `${title(last || 'No legal last')} costs this plan. Check every remaining finish before committing.`
  const action = row.holds
    ? main(ctx, 'qePage', 'Plan practice', 3)
    : d.fourth === 'Maokai' && d.ban === 'Gragas' && row.mode === 'side' && last === 'Jax'
      ? main(ctx, 'qeVeto', 'Can Jax reach us?', 'jax')
      : swap
        ? main(ctx, 'qeLock', 'Try ' + (swap.mode === 'river' ? 'river' : 'side') + ' instead', swap.id)
        : main(ctx, 'qePairs', 'Choose again')
  const next = row.holds
    ? label(ctx, 'qeRules', 'Test a spell')
    : d.fourth === 'Maokai' && d.ban === GRAND
      ? label(ctx, 'qeReview', 'Check later games')
      : label(ctx, 'qeBan', 'Ban ' + title(other(d.ban)))
  return `<div class="qeStage qeResult">
 ${picture(d.fourth, last, ['Liquid　 /　 04', blocked ? 'Liquid　 /　 05' : 'One last pick'])}
 <div class="qeCopy">
 ${tag(row.holds ? 'Cloud9　 /　 Model' : 'Liquid answers　 /　 Turn 20')}
 ${figures(head)}
 ${ctx.button('qePairs', double(row.pair) + title(names(row.pair)) + ctx.icon('down', 15), 'plain qeSelection')}
 <p>${explain}</p>
 <div class="qeActions">${action}${next}</div>
 <div class="qeActions qeExtra">${label(ctx, 'qeDetail', 'See the proof')}${label(ctx, 'qeNotice', 'Reveal their last early')}${label(ctx, 'qeQualifier', 'Check the April qualifier')}</div>
 </div></div>`
}

function review(ctx, s) {
  const h = s.history
  const g = h.games[s.game]
  const total = h.total
  const roles = h.pairs.find((p) => p.top === g.top && p.jungle === g.jungle)
  const special = g.foe === 'Cloud9' && g.jungle === 'Qiyana'
  const caption = 'Retrospective · ' + ctx.date(g.at) + '　 /　 ' + g.league + ' · Game ' + g.game
  const mainText = g.match
    ? `With a ${title(roles.ban)} ban in June, this pair stops both Qiyana plans. In October, Liquid showed Maokai early, took Rell fourth and closed with Gragas. They <strong>lost</strong> to ${g.foe}.`
    : special
      ? `Liquid used the same top and jungle duo that Cloud9 had fielded in Korea. This time it was against Cloud9. The June draft had Rumble locked.`
      : `${g.role ? 'Josedeodo used one of the ' + Object.keys(total.byJungle).length + ' jungle additions.' : 'This jungler falls outside the added roles.'} ${title(g.top)} with ${title(g.jungle)} is outside the four pairs flagged in June.`
  const nav = h.games
    .map((r, i) => {
      const tooltip =
        ctx.date(r.at).replace(' 2026', '') + ' · ' + r.foe + ' G' + r.game + ' · ' + title(r.jungle)
      return `<button class="plain qeGame ${r.match ? 'qeHit' : r.role ? 'qeRole' : ''}" aria-label="${tooltip}" data-do="qeGame" data-val="${i}" aria-pressed="${s.game === i}" tabindex="${s.game === i ? 0 : -1}">
 <span class="qeDay"></span><small aria-hidden="true" class="qeTip ${i < 7 ? 'first' : i >= h.games.length - 7 ? 'end' : ''}">${tooltip}</small></button>`
    })
    .join('')
  return `<div class="qeStage qeThen">
 ${picture(g.top, g.jungle, ['Morgan　 /　 Top', 'Josedeodo　 /　 Jungle'])}
 <div class="qeCopy">${tag(caption)}
 ${figures(g.days + ' days<br><em>later.</em>')}
 <div class="qeScore"><span>Liquid vs ${g.foe}</span> <span>${g.won ? 'Win' : 'Loss'}</span></div>
 <p>${mainText}</p>
 <div class="qeActions">${main(ctx, 'qeCompare', 'Compare drafts')} ${label(ctx, 'qePagePractice', 'Plan practice')}</div>
 </div></div>
 <div class="qeReview"><div class="qeSignalHead"><div><strong>${total.matches} / ${total.games}</strong> games with a flagged pair</div>
 ${label(ctx, 'qeWindow', 'Inspect all four pairs')}</div>
 <div class="qeGames" role="group" aria-label="All later games in chronological order. Use left and right arrows to move.">${nav}</div>
 <div class="qeDates"><span>14 Jun</span><div><span>Other</span><span>Added jungle role</span><span>Pair match</span></div><span>04 Oct</span></div></div>
 <div class="qeBase qeNotice"><span>Retrospective · The October final was already known. Roles only. ${h.leagues.LCS.games} LCS and ${h.leagues.MSI.games} MSI games.</span>
 ${ctx.button('qeWindow', 'Open records ' + ctx.icon('arrow', 16), 'plain')}</div>`
}
function rehearsal(ctx, s) {
  const d = s.data
  const m = d.rehearsal
  const current =
    d.veto === 'neeko' && m.size === 2 && !m.chosen.some((i) => d.choices[i].pair.includes('Qiyana'))
  const unsolved = gaps(d)
  const play = m.chosen
    .map((i) => {
      const r = d.choices[i]
      return `<button class="plain qePracticeLine" data-do="qePlan" data-val="${i}">${double(r.pair)}
  <span><small>${long[r.mode]}</small>${title(names(r.pair))}</span>
  <strong>${Object.values(m.use).filter((v) => v === i).length}</strong>${ctx.icon('arrow', 17)}</button>`
    })
    .join('')
  const baseline = s.baseline
  return `<div class="qeStage qeTrain">
 ${picture('Neeko', '', ['CoreJJ　 /　 Liquid in June'])}
 <div class="qeCopy">
 ${tag('Scrim test　 /　 LCS role stress test')}
 ${figures(current ? 'Two plans.<br><em>No Qiyana.</em>' : 'Keep <em>Neeko</em><br>out of range.')}
 <p>${current ? `The four must deny her an engage. Spotting her disguise alone is insufficient. One clean start and we restore the original ${baseline.rehearsal.size}-plan menu.` : `Can the four deny Neeko an engage without calling top back? Test the cost of counting her out of the fight.`}</p>
 <div class="qeActions">${main(ctx, 'qeVeto', current ? 'Restore Neeko' : 'Deny her engage', current ? 'none' : 'neeko')}
 ${label(ctx, 'qeOcean', 'See 13:17 on the Rift')}</div>
 </div></div>
 <div class="qePractice">
 <div class="qeSignalHead"><div><strong>${quantity(d)}</strong> fourth picks covered · ${m.size} plans</div>
 <div class="qeActions qePracticeActions">${label(ctx, 'qeDrill', 'Set up the drill')}${label(ctx, 'qeQualifier', 'Check the April qualifier')}</div></div>
 <div class="qeProgram">${play}</div>
 <div class="qeBase"><span>${unsolved.length ? 'No plan against ' + unsolved.map(title).join(', ') + ' fourth.' : 'Every fourth has a reply under this ruling.'} ${m.options} minimum menus.</span>
 ${ctx.button('qeExport', 'Save practice sheet ' + ctx.icon('book', 15), 'plain')}</div></div>
 ${metadata(ctx, d)}`
}
function desk(ctx, s) {
  const d = s.data
  return `<article class="qeDesk" aria-label="The fourth pick">
 ${plaque(ctx, s)}
 ${
   s.page === 3
     ? rehearsal(ctx, s)
     : s.page === 2
       ? review(ctx, s)
       : (s.page === 1 ? pressured(ctx, d, s) : opening(ctx, d)) + intent(d, s) + metadata(ctx, d)
 }
 </article>`
}
function displayBoard(ctx, d) {
  const stack = (side, team) => `<div class="qeRoster"><b>${team}</b> ${side.map(medallion).join('')}</div>`
  return `<div class="qeInfo">
 ${tag('Observed · LCS　 /　 13 June 2026　 /　 26.11')}
 <h3>The first 14 turns</h3>
 ${stack(
   [6, 9, 10].map((n) => d.observed[n]),
   'Cloud9',
 )}
 ${stack(
   [7, 8, 11].map((n) => d.observed[n]),
   'Liquid',
 )}
 <p>Earlier bans · ${d.observed
   .filter((c, i) => i < 6 || i > 11)
   .map(title)
   .join(', ')}.</p>
 <details><summary>${d.locked.length} locked across games one and two</summary><p>${d.locked.map(title).join(', ')}.</p></details>
 <hr>${tag('Modeled　 /　 Turns 15–20')}
 <p>Liquid bans Annie. Cloud9 bans ${title(d.ban)}. Liquid picks fourth. Cloud9 must pick twice before Liquid closes.</p>
 <p>Cloud9 need two earlier team appearances and one matching player start. Liquid need one of each. Let Blaber jungle on Qiyana. Liquid can add any one of ${d.grants.length} free champion and role combinations previously played in the LCS sample.</p>
 <p>${d.veto === 'none' ? rationale.none : 'Twisted Fate can clear before moving. ' + rationale[d.veto]}</p>
 <p>Recorded close · Sejuani and Ambessa against Naafiri and Shen. ${link('https://gol.gg/game/stats/79297/page-fullstats/', 'Game record')}</p>
 <div class="row">${main(ctx, 'qeHistory', 'Why Qiyana?')} ${label(ctx, 'qeRules', 'Test a spell')}</div></div>`
}
function lore(ctx, d, r) {
  const games = [
    [72985, 'Gen.G', 'Win'],
    [72988, 'Hanwha Life', 'Loss'],
  ]
  return `<div class="qeInfo">
 ${tag('Observed　 /　 KeSPA Cup · 06 Dec 2025')}
 <h3>Blaber’s two starts</h3>
 <p>Thanatos, Blaber, APA, Zven and Vulcan played Rumble top with Qiyana jungle in Korea. Rumble is unavailable in this third game. Blaber has zero Qiyana starts in the ${d.prior.F} earlier Cloud9 games in our 2026 LCS sample.</p>
 <p>${games.map(([id, foe, k]) => link(`https://gol.gg/game/stats/${id}/page-fullstats/`, k + ' · ' + foe)).join('　')}</p>
 <hr>${tag('Separate model　 /　 Two older Liquid roles')}
 <h3>Who replaces Rumble?</h3>
 <p>Let Liquid have either jungle Gragas or top Kennen. Cloud9 must choose before learning which role was added. Of ${r.tested} single Cloud9 additions from earlier league games, ${r.winning.length} work.</p>
 <div class="qeGridRows">${r.winning.map((g) => `<div>${medallion(g.champion)} <span>${g.player} · ${g.role}</span><b>${g.leagueStarts} league</b></div>`).join('')}</div>
 <p>Each works after banning Gragas or K’Sante. With Qiyana, either finish below covers all the fourth picks. This narrower test predates the ${d.grants.length}-role search in the main view.</p>
 ${r.menus
   .map((m) => {
     const rows = m.cards.concat(m.otherSingletons)
     return `<details ${m.ban === d.ban ? 'open' : ''}><summary>Ban ${title(m.ban)} · ${m.fourths} fourth picks · ${rows[0].ordered} orders</summary>
   ${rows
     .map(
       (c) =>
         `<p>${double(c.pair)} <strong>${names(c.pair)}</strong><br>${Object.entries(c.starts)
           .map(([role, n]) => role + ' ' + c.assignment.mapping[role] + ' (' + n + ')')
           .join(' · ')}</p>`,
     )
     .join('')}
   <p>Starts by player and role before June 13. The same ending in two possible pools counts once. Neither finish here is an observed result.</p>
   <details><summary>Every fourth → remaining fifth picks</summary><div class="qeRecords">${Object.entries(
     rows[0].use,
   )
     .map(
       ([f, w]) =>
         `<p><b>${title(f)}</b> · ${Array.from(new Set(Object.values(w).flat()))
           .sort()
           .map(title)
           .join(', ')}</p>`,
     )
     .join('')}</div></details>
   </details>`
   })
   .join('')}
 <p>Start with Malphite. Check whether Qiyana can threaten a wall and Malphite can force separately. Galio requires an ally to join. ${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Qiyana.json', 'Spell data')}</p>
 ${main(ctx, 'qePage', 'Play the wider test', 1)}</div>`
}
const qualifierCases = [
  { scenario: 'both-qiyana', ban: 'Maokai', fourth: 'Wukong', label: 'Ban Maokai · Wukong fourth' },
  { scenario: 'both-qiyana', ban: 'Gragas', fourth: 'Maokai', label: 'Ban Gragas · Maokai fourth' },
  { scenario: 'gragas-qiyana', ban: 'Maokai', fourth: 'Gragas', label: 'Allow Liquid jungle Gragas' },
  { scenario: 'poppy-qiyana', ban: 'Maokai', fourth: 'Gragas', label: 'Allow Liquid jungle Poppy' },
]
function qualifierNotes(ctx, q, i, detail) {
  if (!q) return '<p role="status">Checking the earlier competition pools…</p>'
  const { scenarios, testedBans } = q
  const poolRows = [
    ['LCS only', 'lcs'],
    ['Add Cloud9’s earlier non-LCS games', 'cloud9'],
    ['Add Liquid’s earlier qualifier games', 'liquid'],
    ['Add both teams’ earlier non-LCS games', 'both'],
    ['Both teams + Liquid jungle Gragas permission', 'gragas'],
    ['Both teams + Liquid jungle Poppy permission', 'poppy'],
  ]
  const featured = scenarios['both-qiyana']
  const preferred = q.survivingPlans.find((plan) => names(plan.pair) === names(RIVER))
  const split = (key) => {
    const row = scenarios[key]
    return row.winningCount === 1 ? title(row.winningBans[0]) + ' only' : row.winningCount + ' / ' + testedBans
  }
  const pairs = detail?.routes.filter((r) => r.holds) || []
  const menu = detail?.counterMenus[0] || []
  return `<div class="qeInfo">
 ${tag('Observed · EWC qualifier · 28 Apr 2026')}
 <h3>Liquid already played Maokai.</h3>
 <p>Josedeodo played Maokai jungle with Morgan on Gnar in game three against FlyQuest. Liquid lost. The draft model uses the player roles. ${link(q.source, 'Qualifier game record')}</p>
 <hr>${tag('Modeled · Same June locks and draft order')}
 <h3>Ban Maokai with Blaber’s Qiyana.</h3>
 <p>With Blaber’s Qiyana permission, ${scenarios['lcs-qiyana'].winningCount} of ${testedBans} legal bans covered every Liquid fourth in the LCS-only pool. Adding the earlier games leaves ${title(featured.winningBans[0])} as the sole answer. Of the ${q.history.S.length} Liquid qualifier games, only the April 28 game changes the legal endings when added on its own.</p>
 <table class="qePoolTable"><caption>Cloud9 bans covering all legal Liquid fourths</caption>
 <thead><tr><th scope="col">Evidence used</th><th scope="col">Without Qiyana</th><th scope="col">With Qiyana</th></tr></thead>
 <tbody>${poolRows.map(([label, key]) => `<tr><th scope="row">${label}</th><td>${split(key)}</td><td>${split(key + '-qiyana')}</td></tr>`).join('')}</tbody></table>
 <p>After banning Maokai, ${title(names(preferred.pair))} covers ${preferred.answers.length} fourth picks with the river call. Rehearse the top and jungle entrances and check whether both can threaten the backline before Liquid resets. If staff grant Liquid either extra jungle role below, test Gragas fourth before allocating that practice time.</p>
 <div class="qeSwitches" role="group" aria-label="Qualifier draft cases">${qualifierCases.map((c, n) => `<button class="plain" data-do="qeQualifierCase" data-val="${n}" aria-pressed="${n === i}">${c.label} ${ctx.icon('arrow', 15)}</button>`).join('')}</div>
 ${detail ? `<section class="qeQualifierCase" aria-label="Selected qualifier case">
 <h4 tabindex="-1">Ban ${title(detail.ban)} · ${title(detail.fourth)} fourth</h4>
 ${pairs.length ? `<p>${number(pairs.length, 'plan')} ${pairs.length === 1 ? 'covers' : 'cover'} all legal last picks for the selected pair.</p>
 <ul>${pairs.map((r) => `<li>${title(names(r.pair))} · ${long[r.mode]} · ${number(r.lasts.length, 'legal last pick')}</li>`).join('')}</ul>` : `<p>One smallest Liquid menu is <strong>${title(menu.join(' and '))}</strong>. Liquid chooses between those last picks after Cloud9 locks its two champions.</p>
 <ul>${menu.map((pick) => `<li>${title(pick)} last · ${detail.enemy[pick].map((roles) => title(roles.Top) + ' top and ' + title(roles.Jungle) + ' jungle').join(' or ')}</li>`).join('')}</ul>`}
 </section>` : ''}
 </div>`
}
function rules(ctx, d) {
  return `<div class="qeInfo"><p>Change one assumption. Cloud9 must still answer every legal last pick after the same visible fourth. The search repeats for every fourth pick.</p>
 <div class="qeSwitches">${Object.entries(variants)
   .map(
     ([v, k]) =>
       `<button class="plain" data-do="qeVeto" data-val="${v}" aria-pressed="${d.veto === v}"><span>${k}<small>${rationale[v]}</small></span>${d.veto === v ? 'Active' : ctx.icon('arrow', 15)}</button>`,
   )
   .join('')}</div>
 <p>On side, hold mid and rotate. The four need a reset per opposing start. At river, bring zoning and two starts. Outnumber their resets with starts or their front line with divers. Counts assume access. No win rate is estimated.</p>
 </div>`
}
function signals(ctx, d) {
  return `<div class="qeInfo">
 <p>Each mark represents one supported Liquid fourth pick. Its height shows how many distinct Cloud9 plans hold against every available last pick. A red diamond means none. Select a name to play.</p>
 <div class="qePickList">${Object.entries(d.counts)
   .map(([f, n]) =>
     ctx.button(
       'qeFourth',
       medallion(f) + ' <small>' + number(n, 'plan') + '</small>',
       'plain' + (n ? '' : ' qeRed'),
       f,
     ),
   )
   .join('')}</div>
 <details><summary>Why ${d.grants.length} roles give ${Object.keys(d.counts).length} fourth picks</summary>
 <p>Some roles cannot fit the three champions Liquid have already shown. Others lead to the same picks. We see ${d.rolePairs} possible top and jungle assignments and ${d.orders} distinct fourth and fifth pick orders, including the original pool.</p>
 ${['Top', 'Jungle', 'Mid', 'Bot', 'Support']
   .map(
     (k) =>
       `<p><strong>${k}</strong> · ${d.grants
         .filter((g) => g.role === k)
         .map((g) => title(g.champion) + ' (' + g.leagueStarts + ')')
         .join(', ')}</p>`,
   )
   .join('')}
 <p>Numbers count earlier public league starts. An addition gives Liquid one role at a time, held fixed inside that test.</p></details>
 ${label(ctx, 'qeBoard', 'See the opening')}</div>`
}

function pairs(ctx, d) {
  const order = [...d.trials].sort(
    (a, b) => Number(b.holds) - Number(a.holds) || a.lost.length - b.lost.length,
  )
  const proof = d.certificates[0]?.proofs[0]
  const good = d.counts[d.fourth]
  const count = d.pairs - d.unplayable.length
  return `<div class="qeInfo">
 ${tag(title(d.fourth) + ' fourth　 /　 ' + title(d.ban) + ' banned')}
 <h3>${number(good, 'plan')} ${good === 1 ? 'holds' : 'hold'}</h3>
 <p>${d.pairs} pairs fill all five roles. Only ${count} can execute a plan. A pair can appear twice if it supports both plans. ${proof ? 'Liquid can answer every visible pair with ' + proof.map(title).join(' or ') + ' without seeing the plan.' : 'Try any plan and inspect the last picks.'}</p>
 <div class="qeTrialList">${order
   .map((r) => {
     const { blocked, last, modes } = verdict(d, r)
     return ctx.button(
       'qeLock',
       `${double(r.pair)} <span>${title(names(r.pair))}<small>${long[r.mode]}</small></span>
   <b>${r.holds ? 'Holds' : blocked ? title(last) + (modes.length > 1 ? ' stops both' : '') : 'Change plan'}</b>${ctx.icon('arrow', 16)}`,
       'plain',
       r.id,
     )
   })
   .join('')}</div>
 <details><summary>${d.unplayable.length} more pairs lack the required jobs</summary>
 <p>${d.unplayable.map((n) => title(names(n))).join(' · ')}</p></details></div>`
}
function proof(ctx, d, row) {
  const { common, available, last, modes } = verdict(d, row)
  const c = d.certificates[0]
  const action = row.holds ? 'Holds' : common.length ? 'Liquid can force the stop' : 'A change of plan'
  const use = d.starts.F
  const role = d.grants.find((p) => p.champion === d.fourth && p.role === 'Jungle')
  return `<div class="qeInfo">
 ${tag('Cloud9　 /　 ' + long[row.mode])}
 <h3>${title(names(row.pair))}</h3>
 <p>${action}. ${row.mode === 'side' ? title(row.assignment.solo) + ' on side. ' + title(row.assignment.holder) + ' clears, then ' + title(row.assignment.mover) + ' moves.' : number(row.tools.start.length, 'start') + ' and ' + number(row.tools.reach.length, 'diver') + '. Hold the river entrance.'}</p>
 <div class="qeGridRows">${Object.keys(use)
   .map((k) => {
     const champ = row.assignment.mapping[k]
     return `<div>${medallion(champ)}<span>${k}</span><b>${use[k][champ] || 0} / ${d.prior.F}</b></div>`
   })
   .join('')}</div>
 <p>Matching LCS player starts before June 13. ${role && role.champion === 'Maokai' ? `Josedeodo on jungle Maokai has ${role.playerStarts} in the ${d.prior.S} earlier Liquid LCS games. In the April EWC qualifier he played Maokai jungle with Morgan on Gnar. ${link('https://gol.gg/game/stats/78545/page-fullstats/', 'Qualifier game')}` : ''}</p>
 <hr>${tag('Liquid　 /　 ' + title(d.fourth) + ' fourth')}
 <h3>${number(available.length, 'last pick')}</h3>
 <p>${common.length ? title(common.join(' or ')) + ' can stop every plan with these champions.' : row.holds ? 'Each legal last leaves the selected plan available.' : 'Liquid must also know the map call to force this stop.'} ${modes.length > 1 ? number(modes.length, 'plan') + ' share these exact picks.' : ''}</p>
 <div class="qeGridRows">${available
   .map((n) => {
     const e = d.alternatives[n]
     const score =
       row.mode === 'river'
         ? `${number(e.reset.length, 'reset')} · ${e.anchor.length} front`
         : number(e.start.length, 'start')
     return `<div>${medallion(n)}<span>${score}</span><b>${row.lost.includes(n) ? 'Stops' : 'Holds'}</b></div>`
   })
   .join('')}</div>
 <p>${row.mode === 'side' ? 'Cloud9 resets · ' + title(names(row.tools.reset) || 'none') + '.' : 'Cloud9 starts · ' + title(names(row.tools.start)) + '. Divers · ' + title(names(row.tools.reach)) + '.'}</p>
 ${last ? `<p>${title(last)} last · ${d.assignments[last].map(([top, jg]) => title(top) + ' top and ' + title(jg) + ' jungle').join(' or ')}. ${evidence(d, row, last)}</p>` : ''}
 ${c ? `<p>The smallest Liquid menu needs ${number(c.proofs[0].length, 'last pick')}. ${title(c.proofs[0].join(' and '))} cover all ${d.pairs} pairs. ${c.grant ? 'This uses the ' + c.grant[1] + ' ' + c.grant[0].toLowerCase() + ' addition.' : 'No extra Liquid permission is needed.'}</p>` : ''}
 <div class="row">${main(ctx, 'qeRules', 'Test a spell')}${label(ctx, 'qePairs', 'Other pairs')}</div>
 </div>`
}
function notice(ctx, d, ask) {
  const all = d.notice.answers
  const namesLeft = Object.keys(all)
  const total = namesLeft.length,
    remaining = total - d.notice.unanswerable.length
  const selected = ask || d.notice.questions[0] || d.notice.unanswerable[0] || namesLeft[0]
  const q = all[selected]
  const bar = (n) => `<button class="plain" data-do="qeAsk" data-val="${n}" aria-pressed="${selected === n}">
  ${medallion(n)}<span>${number(all[n].yes.length, 'plan')}</span></button>`
  const decision = (k, options) => {
    const pref = k === 'yes' ? SIDE : RIVER
    const index = options.find((i) => names(d.choices[i].pair) === names(pref)) ?? options[0]
    const r = d.choices[index]
    return `<div><strong>${k === 'yes' ? 'Yes' : 'No'}</strong>
   ${r ? `${double(r.pair)}<span>${title(names(r.pair))}<small>${long[r.mode]} · ${number(options.length, 'plan')}</small></span>` : '<span>No common answer</span>'}</div>`
  }
  const none = !d.counts[d.fourth]
  return `<div class="qeInfo qeRead">
 ${tag('Information test　 /　 ' + title(d.fourth) + ' fourth')}
 <h3>See the last pick early.</h3>
 <p>Cloud9 can answer <strong>${remaining} of ${total}</strong> possible last picks if Liquid reveals each one first. ${none ? 'In draft order, no plan covers every last.' : 'In draft order, ' + number(d.counts[d.fourth], 'plan') + ' can commit without that information.'}</p>
 <div class="qeBranches">
 <div class="qeAsk">${namesLeft.map(bar).join('')}</div>
 <div class="qeQuestion">
 ${tag('If Liquid must tell the truth')}
 <h4>Is it ${title(selected)}?</h4>
 ${decision('yes', q.yes)}${decision('no', q.no)}
 <p>${q.yes.length && q.no.length ? 'One answer to that question would be enough.' : !q.yes.length ? 'Even a correct read leaves this pick unanswered.' : 'The other names still require different replies.'}</p>
 </div></div>
 <p>${d.notice.same.length ? 'A single plan can cover every declared name.' : d.notice.questions.length ? title(d.notice.questions.join(', ')) + (d.notice.questions.length === 1 ? ' is the only name that splits' : ' split') + ' the possibilities into two answerable groups.' : 'No single name separates all the answers.'} Cloud9 must leave every possible declared pick available. In a real draft Liquid can still change its mind after seeing Cloud9’s pair.</p>
 <div class="row">${main(ctx, 'qeBan', 'Ban ' + title(other(d.ban)) + ' instead')} ${label(ctx, 'qePairs', 'All pairs')}</div>
 </div>`
}
function compare(ctx, s) {
  const h = s.history,
    g = h.games[s.game]
  const evidence = h.pairs.find((p) => p.top === g.top && p.jungle === g.jungle)
  const record = g.match
    ? link('https://www.youtube.com/watch?v=o_4rPSP1cDs&amp;t=354s', 'Draft at 5:54') +
      '　' +
      link('https://www.youtube.com/watch?v=o_4rPSP1cDs&amp;t=408s', 'After the lock at 6:48')
    : g.foe === 'Cloud9' && g.jungle === 'Qiyana'
      ? link('https://gol.gg/game/stats/83243/page-fullstats/', 'Game record')
      : link('https://chaincc.lol/free/data', 'ChainCC')
  const short = (cs, highlight) =>
    `<div class="qeOrder">${cs.map((n, i) => `<span class="${highlight.includes(n) ? 'isMatch' : ''}"><small>0${i + 1}</small>${portrait(n)}${title(n)}</span>`).join('')}</div>`
  const face = [g.top, g.jungle]
  return `<div class="qeInfo">
 ${tag('Observed　 /　 ' + ctx.date(g.at) + '　 /　 ' + g.league + ' · ' + g.patch)}
 <h3>Liquid vs ${g.foe}</h3>
 <p>Game ${g.game} · ${g.won ? 'Win' : 'Loss'} · ${g.side} side · ${g.first ? 'First' : 'Second'} selection</p>
 ${short(g.order, face)}
 <p>Pick order in the team file. Adjacent picks on the same turn can swap. ${record}</p>
 <hr>
 ${tag('June model　 /　 26.11　 /　 Liquid second')}
 ${
   evidence
     ? `<p>After Annie and a ${title(evidence.ban)} ban, either order of this pair stops both fixed Qiyana river plans. One modeled order is shown.</p>
 ${short(['Neeko', 'Viktor', 'Ezreal', g.jungle, g.top], face)}
 <p>Only the two highlighted roles match. Maokai appeared much earlier against LYON. Liquid lost. The overlap says nothing about whether either team would have won the June scenario.</p>
 ${main(ctx, 'qeReplay', 'Play the June position', evidence.ban)}`
     : `<p>${title(names(face))} is outside the four combinations flagged by the June test. ${g.role ? 'The jungle role does appear in the expanded pool.' : ''}</p>
 ${short(['Neeko', 'Viktor', 'Ezreal', 'Maokai', other(s.data.ban)], face)}
 <p>One hypothetical finish if Cloud9 ban ${title(s.data.ban)}. This is a different game and a comparison of roles only.</p>`
 }
 <details><summary>Recorded player roles</summary>
 <div class="qeGridRows">${Object.entries(g.lineup)
   .map(([k, [name, champ]]) => `<div>${medallion(champ)}<span>${k}</span><b>${name}</b></div>`)
   .join('')}</div>
 <p>ChainCC · ${g.ref} · ${g.at.slice(11, 16)} UTC</p></details>
 </div>`
}
function windowNotes(ctx, h) {
  return `<div class="qeInfo">
 ${tag('ChainCC　 /　 14 Jun – 04 Oct 2026')}
 <h3>One overlap.</h3>
 <p>Of ${h.eligible} top and jungle assignments available across both test bans, these four stop both Malphite + Qiyana and Galio + Qiyana without taking any of them. No flagged pair appeared in the ${h.earlier} earlier Liquid LCS games. In April, qualifier opponent FlyQuest faced Josedeodo’s Maokai with Gnar top, a different pairing. ${link('https://gol.gg/game/stats/78545/page-fullstats/', 'Qualifier game')}</p>
 <div class="qeGridRows">${h.pairs.map((p) => `<div>${medallion(p.top)}${medallion(p.jungle)}<b>${h.games.filter((g) => g.top === p.top && g.jungle === p.jungle).length} / ${h.total.games}</b></div>`).join('')}</div>
 <p>The October example was known when the comparison was scoped. The same five played all ${h.total.games} games. Draft opportunities, bans and opponents differ. A missing pair may have been unavailable.</p>
 <h3>What else appeared?</h3>
 <p>${Object.values(h.total.byJungle).filter(Boolean).length} of ${Object.keys(h.total.byJungle).length} additional Liquid jungle roles appeared in ${h.total.roles} games. Taking Qiyana can deny both finishes. Taking Malphite can deny one. Neither implies the same turn or intent.</p>
 <div class="qeGridRows">${Object.keys(h.total.byJungle)
   .map(
     (n) =>
       `<div>${medallion(n)}<span>${h.leagues.LCS.byJungle[n]} LCS</span><b>${h.leagues.MSI.byJungle[n]} MSI</b></div>`,
   )
   .join('')}</div>
 <p>${link('https://chaincc.lol/free/data', 'ChainCC · CC BY 4.0')} · Player roles matched to team files by game ID. Public review only.</p>
 <details><summary>Every game in order</summary><div class="qeSwitches">${h.games.map((g, i) => ctx.button('qeGame', `<span>${ctx.date(g.at).replace(' 2026', '')} · ${g.foe} G${g.game}<small>${title(g.top)} + ${title(g.jungle)}</small></span>${g.won ? 'Win' : 'Loss'} ${ctx.icon('arrow', 15)}`, 'plain', i)).join('')}</div></details>
 <details><summary>Post-window evidence · Worlds, 16 Oct 2026</summary>
 <p>Blaber played Qiyana jungle with Thanatos on Rumble top in Worlds Play-In game one. Cloud9 won the game and lost the series 1–3 to FURIA. This observed start came after the October 4 review window. It used Rumble, who is locked in the June exercise. ${link('https://roamreport.gg/league-of-legends/matches/worlds-cloud9-furia-16-10-2026/g/1', 'Worlds game record')}</p></details>
 </div>`
}

function plan(ctx, s, row) {
  const d = s.data
  const apply = Object.entries(d.rehearsal.use)
    .filter(([k, v]) => v === row.id)
    .map(([f]) => f)
  const required = d.rehearsal.required[row.id]
  return `<div class="qeInfo">
 ${tag('Assigned practice　 /　 ' + long[row.mode])}
 <h3>${title(names(row.pair))}</h3>
 <p>${Object.keys(d.starts.F)
   .map((k) => k + ' ' + title(row.roles[k]))
   .join(' · ')}.</p>
 <p>Use this plan after ${number(apply.length, 'fourth pick')}. The more specific list below shows where leaving it out breaks this particular menu.</p>
 <div class="qePickList">${required.map((f) => ctx.button('qeFourth', medallion(f) + ' ' + ctx.icon('arrow', 17), 'plain', f)).join('')}</div>
 <details><summary>All ${apply.length} assigned picks</summary>
 <p>${apply.map(title).join(', ')}.</p></details>
 <p>Other minimum menus may use different pairs. This plan can also cover some fourth picks assigned elsewhere.</p>
 <div class="row">${main(ctx, 'qeTestPlan', 'Play the first case', row.id)}${label(ctx, 'qeDrill', 'See drill')}</div>
 </div>`
}
const drillText = [
  'Start 45 seconds before dragon. Freeze levels, items, vision and the mid wave. Keep top on side. Run one marked approach, then one unannounced approach. Change only Neeko’s entrance.',
  'Record the first reliable cue from defending vision, the first exit call, and Neeko’s first possible contact. Review ambushes even when the other four escape.',
  'If she forces a fight, burns a reset or pulls top back before the exit, keep her engage credit. An unclear view is unresolved. Two clean reps justify a harder trial, never automatic approval.',
]
function drill(ctx, s) {
  const d = s.data
  return `<div class="qeInfo">
 ${tag('Practice proposal　 /　 One 12-minute block')}
 <h3>Can she force first contact?</h3>
 <p>Choose one side-pressure line. Use Maokai fourth and Jax last, or another legal finish from this position. Test the timing before removing any job.</p>
 ${drillText.map((x, i) => `<p><b>0${i + 1}.</b> ${x}</p>`).join('')}
 <p>The June footage shows two Yeon labels. It cannot tell us what Cloud9 saw. Liquid had Naafiri and Shen. That collision motivates the drill.</p>
 <p>Current ruling · ${variants[d.veto]}. The June analysis uses June players and spell credits. Review the lineup, patch and vision before transferring it.</p>
 <div class="row">${main(ctx, 'qeOcean', 'See the footage notes')}${label(ctx, 'qeExport', 'Save practice sheet')}</div>
 </div>`
}
function exportText(s) {
  const d = s.data,
    m = d.rehearsal,
    missing = gaps(d)
  return [
    'MĒTIS   /   Cloud9 vs Liquid   /   13 Jun 2026   /   Game three, 26.11',
    'Proposed exercise · first 14 actions observed · no outcome estimate',
    'Liquid bans Annie, Cloud9 ban ' + d.ban + '. Blaber may jungle on Qiyana.',
    'Liquid can add one of ' + d.grants.length + ' earlier league roles. ' + rationale.none,
    'Before booking Qiyana practice, check docs/QUALIFIER.md. Maokai is the only ban covering every fourth with both teams’ earlier non-LCS evidence and Blaber’s Qiyana permission. Adding Liquid jungle Gragas or Poppy separately removes that guarantee.',
    'Ruling · ' + variants[d.veto] + '. ' + (d.veto === 'none' ? '' : rationale[d.veto]),
    '',
    quantity(d) +
      ' supported fourth picks covered. ' +
      (missing.length ? 'No answer for ' + missing.join(', ') + '.' : 'Every tested fourth has an answer.'),
    'One of ' + m.options + ' shortest menus for covered fourths.',
    ...m.chosen.flatMap((i) => {
      const r = d.choices[i]
      return [
        '',
        long[r.mode] + ' · ' + names(r.pair),
        Object.keys(d.starts.F)
          .map((k) => k + ' ' + r.roles[k])
          .join(' / '),
        'Use against ' +
          Object.keys(m.use)
            .filter((f) => m.use[f] === i)
            .join(', ') +
          '.',
        'Only answer in this menu against ' + m.required[i].join(', ') + '.',
      ]
    }),
    '',
    'TEST NEEKO ACCESS' + ' · 12 minutes · use one side line',
    ...drillText,
    'Cue ______   Exit call ______   First contact ______   Top recalled? ______',
    'Current players ______   Patch ______   Vision ______   Staff call ______',
    'Research · docs/MAOKAI.md and docs/CONTACT.md. Data · metis/open/NOTICE.md.',
  ].join('\n')
}
export function decisiveDesk({ api, active, render, show, close, ctx, focus, save, ocean }) {
  let version = 0,
    loading = false,
    problem,
    s,
    archives,
    qualifier
  function paint(move = true) {
    if (!active()) return
    render()
    if (move) {
      focus('.qeCopy h1')
      if (scrollY > 90) window.scrollTo(0, 0)
    }
  }
  async function load(query = {}, page = 0, select = null) {
    const key = ++version
    loading = true
    problem = ''
    const seen = s
    try {
      const data = await api('maokai', query)
      const baseline =
        data.veto === 'none'
          ? data
          : seen?.baseline.ban === data.ban
            ? seen.baseline
            : await api('maokai', { ban: data.ban })
      if (key !== version) return
      const chosen =
        select && data.trials.find((t) => t.mode === select.mode && names(t.pair) === names(select.pair))
      s = { ...seen, data, baseline, selected: chosen?.id ?? null, page }
      paint()
    } catch (e) {
      if (key === version) {
        problem = e.message
        paint(false)
      }
    } finally {
      if (key === version) loading = false
    }
  }
  function view() {
    if (problem) return `<p class="load">${ctx.esc(problem)} ${ctx.button('qeReset', 'Retry')}</p>`
    if (!s) {
      if (!loading) load()
      return '<p class="load" role="status">Checking every Liquid fourth pick…</p>'
    }
    return desk(ctx, s)
  }
  async function turn(page) {
    const key = ++version
    if (page === 2 && !s.history) {
      const history = await api('liquid-review')
      if (!active() || key !== version) return
      s.history = history
      s.game = Math.max(
        history.games.findIndex((g) => g.match),
        0,
      )
    }
    s.page = page
    paint()
  }
  async function openQualifier(i = null) {
    const key = ++version
    const heading = 'Earlier competition pools'
    const current = () =>
      active() && key === version && document.querySelector('dialog[open] #dialogTitle')?.textContent === heading
    show(heading, qualifierNotes(ctx, i === null ? qualifier : null), true)
    try {
      qualifier ??= await api('qualifier')
      let detail = null
      if (i !== null) {
        const { scenario, ban, fourth } = qualifierCases[i]
        detail = await api('qualifier', { scenario, ban, fourth })
      }
      if (current()) {
        show(heading, qualifierNotes(ctx, qualifier, i, detail), true)
        if (detail) document.querySelector('.qeQualifierCase h4').focus()
      }
    } catch (error) {
      if (current()) show(heading, `<p role="alert">${ctx.esc(error.message)}</p>${label(ctx, 'qeQualifier', 'Retry qualifier analysis')}`, true)
    }
  }
  async function act(key, v) {
    if (key === 'qeReset') {
      close()
      s = null
      return load()
    }
    if (!s) return
    const d = s.data
    const selected = d.trials.find((r) => r.id === s.selected)
    const query = { veto: d.veto, ban: d.ban, fourth: d.fourth }
    switch (key) {
      case 'qeBoard':
        return show('Starting position', displayBoard(ctx, d))
      case 'qeHistory': {
        const id = ++version
        if (archives) return show('Older roles', lore(ctx, d, archives))
        if (!archives) {
          show('Older roles', '<p role="status">Searching both Liquid pools and every last ban…</p>')
          archives = await api('maokai', { mode: 'archives' })
        }
        if (
          id === version &&
          active() &&
          document.querySelector('dialog[open] #dialogTitle')?.textContent === 'Older roles'
        )
          return show('Older roles', lore(ctx, d, archives))
        return
      }
      case 'qePairs':
        return show('Cloud9 finishes', pairs(ctx, d), true)
      case 'qeQualifier':
        return openQualifier()
      case 'qeQualifierCase':
        return openQualifier(Number(v))
      case 'qeAsk':
      case 'qeNotice':
        return show('The cost of waiting', notice(ctx, d, key === 'qeAsk' ? v : null), true)
      case 'qeDetail':
        return show('Legal endings', proof(ctx, d, selected))
      case 'qeSignalList':
        return show('Every fourth pick', signals(ctx, d), true)
      case 'qeRules':
        return show('Challenge a spell', rules(ctx, d))
      case 'qeWindow':
        return show('All later games', windowNotes(ctx, s.history))
      case 'qeCompare':
        return show('Draft comparison', compare(ctx, s))
      case 'qeDrill':
        return show('Practice block', drill(ctx, s))
      case 'qePlan':
        return show('Practice line', plan(ctx, s, d.choices[Number(v)]))
      case 'qeExport':
        return save('metis-fourth-pick.txt', exportText(s))
      case 'qeOcean':
        close()
        return ocean()
    }
    close()
    switch (key) {
      case 'qePage':
        return turn(Number(v))
      case 'qePagePractice':
        return turn(3)
      case 'qeReview':
        return turn(2)
      case 'qeGame':
        s.game = Number(v)
        return turn(2)
      case 'qeLock':
        s.selected = Number(v)
        return turn(1)
      case 'qeFourth':
        return load({ ...query, fourth: v }, 1)
      case 'qeReplay':
        return load({ ban: v, fourth: s.history.games[s.game].jungle }, 1, { mode: 'river', pair: RIVER })
      case 'qeTestPlan':
        return load({ ...query, fourth: d.rehearsal.required[v][0] }, 1, d.choices[Number(v)])
      case 'qeBan':
        return load(
          { ...query, ban: other(d.ban), fourth: d.fourth === other(d.ban) ? 'Maokai' : d.fourth },
          s.page,
          selected,
        )
      case 'qeVeto':
        return load({ ...query, veto: v }, s.page, selected)
    }
  }
  document.getElementById('main').addEventListener('keydown', (e) => {
    const el = e.target.closest('.qeSignal,.qeGame')
    if (!el || !active() || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return
    e.preventDefault()
    const a = [...el.parentElement.children]
    const delta = e.key === 'ArrowRight' ? 1 : -1
    const next =
      a[e.key === 'Home' ? 0 : e.key === 'End' ? a.length - 1 : (a.indexOf(el) + a.length + delta) % a.length]
    a.forEach((x) => (x.tabIndex = x === next ? 0 : -1))
    next.focus()
  })
  return { view, act }
}
