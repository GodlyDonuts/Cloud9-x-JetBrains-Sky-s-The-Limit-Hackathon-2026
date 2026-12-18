// No hidden play calls may be passed to Liquid's choice of last pick.
// A reply in this view is indexed by the visible pair, never the route.
import { portrait } from './map.js'
import { link } from './proof.js'
import { art } from './wave-proof.js'

const jobs = { start: 'Engage', reset: 'Peel', anchor: 'Frontline' }
const label = { side: 'Side pressure', river: 'River collapse' }
const roster = { Top: 'Morgan', Jungle: 'Josedeodo' }
const count = (n, single, plural = single + 's') => n + ' ' + (n === 1 ? single : plural)
const pair = (a) => a.pair.join(' + ')
const tags = (list) => list.join(' + ') || 'None'
const isFlex = (r) => r.name === 'Gragas'
const value = (r, names) => r.rows.findIndex((a) => names.every((c) => a.pair.includes(c)))
const river = (r) => value(r, ['Malphite', 'Wukong'])
const side = (r) => value(r, ['Ambessa', 'Xin Zhao'])
const order = (r, t) => (t === 'Jungle' ? side(r) : river(r))
const status = (c) => (c.passes.length ? 'Holds' : c.counters.length ? 'Stopped' : 'Switch plans')
const receive = async (api, s, name, veto) => api('wave-counter', { variant: s.ruling.variant, name, veto })

export async function counter(api, s, name = 'Gragas', veto = '') {
  if (!s.reserve?.start || !s.reserve?.reset || !s.reserve?.permit)
    throw Error('Review both Gragas tools and the role before comparing a second exception.')
  const r = await receive(api, s, name, veto)
  const current = { r, role: 'Hidden', index: null }
  if (veto) return revealRole(current, 'Hidden')
  if (s.counter?.r.name === name && s.counter.r.veto) current.index = s.counter.index
  if (!isFlex(r)) {
    const c9 = s.reserve.drills[s.reserve.which].play.pair
    current.index = value(r, c9)
    if (current.index < 0) throw Error('The selected lineup is unavailable for this fourth pick.')
  }
  return current
}

export function revealRole(x, role) {
  const r = x.r
  if (!r.totals[role]) throw Error('Choose a supported role for the fourth pick.')
  const preference = order(r, role)
  const passes = (row) => row?.cases[role].passes.length
  const index = passes(r.rows[preference]) ? preference : r.rows.findIndex(passes)
  return { ...x, role, index: index >= 0 ? index : (x.index ?? preference) }
}

function facts(x) {
  const { r, index, role } = x
  const row = r.rows[index]
  const c = row?.cases[role]
  const last = c?.counters.includes(row.reply) ? row.reply : c?.counters[0]
  const held = c?.passes.length > 0
  const switchable = row && !last && !held
  const decision = r.totals[role]
  return { r, index, role, row, c, held, switchable, decision, last }
}

function proofOfPlay(x) {
  const { row, r, role, c, last, held, switchable } = facts(x)
  if (!row) return ''
  if (!row.routes.length)
    return 'This pair fills the five roles but cannot set up either plan. Liquid can keep the last pick shown.'
  if (switchable) {
    const alt = row.failures[row.routes.findIndex((p) => p.mode === 'river')].filter((c) =>
      row.cases[role].lasts.includes(c),
    )
    return `With the same five, play side into ${tags(alt)} last. Group for river into all ${c.lasts.length - alt.length} other replies. Neither plan works alone.`
  }
  if (held) {
    const route = row.routes[c.passes[0]]
    const amt = count(c.lasts.length, 'last pick')
    return `${label[route.mode]} with ${pair(row)} holds against all ${amt}. ${role === 'Hidden' ? 'This relies on withdrawing ' + r.name + '’s ' + jobs[r.veto].toLowerCase() + ' credit.' : 'This requires knowing ' + r.fourth + ' is ' + role.toLowerCase() + ' before Cloud9 picks.'}`
  }
  if (row.routes.length > 1)
    return `${last} stops every plan with these five champions. Liquid only has to see the picks.`
  const a = row.routes[0]
  const b = r.opponents[last].tools
  return a.mode === 'side'
    ? `${b.start.join(', ')} can start. The four have ${a.tools.reset.length} ways out with ${tags(a.tools.reset)}. ${a.assignment.solo} is top.`
    : `Liquid matches ${count(a.tools.start.length, 'start')} with ${count(b.reset.length, 'reset')} and ${count(a.tools.reach.length, 'dive threat')} with ${count(b.anchor.length, 'frontliner')}. Cloud9 needs an edge on one of those counts.`
}

function choice(ctx, r, i, caption) {
  const p = r.rows[i]
  return `<button class="plain mxChoose" data-do="wvLock" data-val="${i}">
   <span>${p.pair.map(portrait).join('')}</span><span><small>${caption}</small>${pair(p)}</span>${ctx.icon('arrow', 16)}</button>`
}

function openArt(r) {
  return `<div class="mxFork">
    ${art(r.fourth)}
    ${['Top', 'Jungle']
      .map((role) => {
        const count = r.totals[role].partners.length
        return `<div class="mxLane"><span>${role}</span><strong>${roster[role]}</strong><small>${count} possible last picks</small></div>`
      })
      .join('')}
    <em>Gragas</em>
  </div>`
}

function pairedArt(x) {
  const { r, row, last, c, held } = facts(x)
  const us = [...row.pair]
  const names = last ? [r.fourth, last] : us
  return `<div class="mxFinish">
    ${names
      .map((champ, i) => {
        const map = last ? r.opponents[last].assignments[0] : row.routes[c.passes[0] ?? 0].assignment.mapping
        const position = Object.keys(map).find((k) => map[k] === champ)
        const line = last
          ? roster[position] + ' · ' + position
          : position + ' · ' + (held ? 'Holds' : 'Flexible')
        return `<div class="prPick">${art(champ)}<span>
       <small>${line}</small><strong>${champ}</strong></span></div>`
      })
      .join('')}
    <div class="mxPivot">
     <span>${last ? 'Cloud9 · 18–19' : 'Liquid · 17'}</span>
     <div>${(last ? us : [r.fourth]).map(portrait).join('')}</div>
     <b>${last ? pair(row) : r.fourth}</b>
    </div>
  </div>`
}

function disclosure(ctx, x) {
  const { r, role, index } = x
  return `<div class="mxSignal">
  <div>${index === null ? 'Make Liquid show early' : 'What if Liquid had to show the role?'}
   <span>${index === null ? 'Or lock a pair with the role hidden' : 'Pairs covering every last pick'}</span></div>
  <div role="group" aria-label="Known role for Liquid’s Gragas">${(index === null
    ? ['Top', 'Jungle']
    : ['Top', 'Hidden', 'Jungle']
  )
    .map(
      (k) => `<button class="plain" data-do="wvRevealRole" data-val="${k}" aria-pressed="${k === role}">
   <span>${k}</span>${index === null ? ctx.icon('arrow', 14) : `<b>${r.totals[k].passes}</b>`}
  </button>`,
    )
    .join('')}</div></div>`
}

function which(ctx, x) {
  const { r } = x
  return `<div class="mxWays" role="group" aria-label="Which Liquid exception?">${['Gragas', 'Kennen'].map((c) => `<button class="plain" data-do="wvOppose" data-val="${c}" aria-pressed="${r.name === c}">${portrait(c)} ${c === 'Gragas' ? 'Jungle Gragas' : 'Top Kennen'}</button>`).join('')}</div>`
}

export function counterFigure(ctx, s) {
  const x = s.counter
  const { r, row, last, held } = facts(x)
  const description = !row
    ? 'Liquid takes Gragas fourth'
    : last
      ? `Liquid · ${r.fourth} fourth, ${last} last`
      : held
        ? 'Cloud9 · A covering pair'
        : 'Cloud9 · Two plans with one pair'
  return `<div class="mxFigure">
    <div class="prHead"><span>${description}</span>
      ${ctx.button('wvOld', 'Role evidence ' + ctx.icon('arrow', 15), 'plain')}</div>
    ${row ? pairedArt(x) : openArt(r)}
    ${
      isFlex(r)
        ? disclosure(ctx, x)
        : `<div class="mxHistorical"><span>${r.lck.picks} of ${r.lck.games} starts in Korea, ${r.lck.year}</span>
      <span>${r.permission.playerStarts} of ${r.teamGames} local team games</span></div>`
    }
    ${which(ctx, x)}
 </div>`
}

export function counterDecision(ctx, s) {
  const { button, icon } = ctx
  const x = s.counter
  const { r, role, row, held, switchable, decision } = facts(x)
  const scope = r.veto
    ? 'Liquid · remove ' + jobs[r.veto].toLowerCase()
    : isFlex(r)
      ? 'Gragas · ' + (role === 'Hidden' ? 'Role hidden' : role + ' known')
      : 'Kennen top · model'
  if (!row)
    return `<div class="eyebrow">Cloud9 · turn 18</div>
   <h2>Where is <em>Gragas?</em></h2>
   <p>You let Blaber play jungle Gragas. Give Josedeodo the same option. Lock two champions before Liquid reveals the role.</p>
   <div class="mxOptions">
    ${choice(ctx, r, river(r), 'Cover top Gragas')}
    ${choice(ctx, r, side(r), 'Cover jungle Gragas')}
   </div>
   <div class="wvActions">
    ${button('wvAllPairs', 'Try another pair ' + icon('arrow', 16), 'textlink')}
    ${button('wvBack', 'Return to the repair', 'textlink')}
   </div>`
  const problem = !held && !switchable
  const failAll = problem && !decision.passes
  const head = held
    ? `${decision.passes} <em>${decision.passes === 1 ? 'pair holds.' : 'pairs hold.'}</em>`
    : switchable
      ? 'Wait for <em>last pick.</em>'
      : failAll
        ? 'No pair <em>holds.</em>'
        : 'This pair <em>fails.</em>'
  const follow =
    isFlex(r) && role === 'Hidden' && !r.veto ? (x.index === river(r) ? side(r) : river(r)) : null
  const late = r.rows.findIndex(
    (p) => p.routes.length && !p.cases[role].passes.length && !p.cases[role].counters.length,
  )
  const next =
    follow !== null
      ? choice(ctx, r, follow, 'Play the other side')
      : late >= 0 && late !== x.index
        ? choice(ctx, r, late, 'Try switching plans after turn 20')
        : button('wvAnswers', 'Check every last pick ' + icon('arrow', 15), 'textlink')
  const change =
    role !== 'Hidden'
      ? button('wvRevealRole', 'Hide the role again ' + icon('arrow'), 'primary', 'Hidden')
      : button('wvJobs', 'Challenge a spell ' + icon('arrow'), 'primary')
  return `<div class="eyebrow">${scope}</div><h2>${head}</h2>
  <p>${proofOfPlay(x)}</p>
  <div class="mxOptions">${next}</div>
  <div class="wvActions">
    ${change}
    ${failAll && !r.veto && role === 'Hidden' ? `<a class="qeBridge" href="#qiyana">Find another answer ${icon('arrow',16)}</a>` : ''}
    ${button('wvAllPairs', 'Inspect all ' + r.rows.length + ' pairs ' + icon('arrow', 15), 'textlink')}
    ${button('wvProofNote', 'Scout brief ' + icon('book', 15), 'textlink')}
  </div>`
}

export function oldGames(ctx, s) {
  const { r } = s.counter
  const p = r.permission
  const row = (url, day, opp) => `<li>${link(url, day + ' · ' + opp)}</li>`
  const gragas = isFlex(r)
  return `<div class="eyebrow">Observed games · checked after the search</div>
    <h3>${p.player} on ${r.name}</h3>
    <p>${p.playerStarts} earlier ${p.role.toLowerCase()} starts on this champion in the ${r.teamGames} local Liquid games. Across the earlier LCS window, we found ${count(p.leagueStarts, 'start')} in that role.</p>
    ${
      gragas
        ? `<p>Josedeodo played jungle Gragas for FlyQuest against TSM. That was a loss. This is the same type of historical exception we gave Blaber.</p>
      <div class="rcLinks">${link('https://gol.gg/game/stats/32260/page-game/', '25 June 2021 · match')} ${link('https://www.youtube.com/watch?v=XqeWqU6S-Rk', 'Broadcast')}</div>
      <h3>Morgan has the other role.</h3>
      <p>Gragas top is already in the local pool. Morgan made ${count(r.topGragas, 'start')} on this pick before the series.</p>
      <ul>${r.priorTop.map((g) => `<li>${ctx.date(g.at)} · ${g.vs} G${g.game} · ${g.patch}</li>`).join('')}</ul>`
        : `<p>In the ${r.lck.year} Korean sample he played Kennen in ${r.lck.picks} of ${r.lck.games} games. Go back to LCK Summer 2024 and there are three starts. BRION lost all three.</p>
      <ul class="mxSources">
       ${row('https://gol.gg/game/stats/60056/page-game/', '13 July 2024', 'Nongshim')}
       ${row('https://gol.gg/game/stats/61770/page-game/', '11 August 2024', 'T1')}
       ${row('https://gol.gg/game/stats/62069/page-game/', '15 August 2024', 'Dplus KIA')}
      </ul>`
    }
    <p>Prior appearances establish experience on earlier patches. We have no evidence that Liquid prepared this play. Give them one permission at a time. Cloud9 keeps Blaber’s jungle Gragas permission.</p>
    ${ctx.button('wvBreadth', 'All role tests ' + ctx.icon('arrow', 15), 'primary')}`
}

export function breadth(ctx, s, d) {
  const names = {
    priorStarts: 'Prior starter game',
    leagueRoles: 'Prior league role',
    listedRoles: 'Listed role, seen in draft',
    listedRolesFullPatch: 'Listed role, available',
  }
  return `<div class="eyebrow">Public LCS sample · exploratory</div>
   <h3>Who else could change the call?</h3>
   <p>After the Annie and Jax bans give Liquid one additional option in one role. Keep it fixed through every reply. Compare the same Cloud9 menu each time. Take Ambessa and Gragas against Wukong, otherwise Malphite and Wukong.</p>
   <div class="tablewrap"><table class="prAudit"><thead><tr><th>Test</th><th>Roles</th><th>Break menu</th><th>Break all</th></tr></thead>
   <tbody>${Object.entries(d)
     .map(
       ([k, a]) =>
         `<tr><td class="rcWrap">${names[k]}</td><td>${a.permissions}</td><td>${a.card.any}</td><td>${a.all.any}</td></tr>`,
     )
     .join('')}</tbody></table></div>
   <p>“Break all” requires a fourth with no fixed Cloud9 plan. The groups overlap. The local starter filter already allows every observed player role in this window. Listed roles are our catalog assumptions.</p>
   <p>${d.leagueRoles.all.old} of ${d.leagueRoles.all.any} critical league roles work through fourth picks Liquid could already show. A pick can be dangerous for the extra last options it unlocks.</p>
   <p>These are sensitivity checks under the original spell credits, with ${s.ruling.changed.join(' and ')} counted as engage. No pick likelihood or win rate is implied.</p>`
}

function visibility(r, role) {
  const t = r.totals[role]
  const late = r.rows.length - t.empty - t.passes - t.blocked
  return `<p>${count(t.passes, 'pair')} can commit to one plan. Liquid has a reply to ${t.blocked} pairs even if Cloud9 keeps its plan private. ${late ? count(late, 'pair') + ' can switch plans after the last pick.' : ''} ${t.empty ? count(t.empty, 'pair') + ' leave no reply and receive no credit.' : ''}</p>`
}

function matrix(r, a, role) {
  const route = a.cases[role]
  if (!a.routes.length) return '<p>No plan meets the setup rules with this pair.</p>'
  return `<p>${count(route.lasts.length, 'remaining last pick')}. Columns use the same two champions. A stop in every column gives Liquid one answer to the visible pair.</p>
   <div class="tablewrap"><table class="prAudit"><thead><tr><th>Liquid last</th>${a.routes.map((p) => `<th>${label[p.mode]}</th>`).join('')}</tr></thead>
   <tbody>${route.lasts
     .slice()
     .sort((a, b) => Number(route.counters.includes(b)) - Number(route.counters.includes(a)))
     .map((name) => {
       const hit = route.counters.includes(name)
       return `<tr class="${hit ? 'mxHit' : ''}"><td>${portrait(name)} ${name}</td>${a.failures.map((list) => `<td>${list.includes(name) ? 'Stop' : 'Hold'}</td>`).join('')}</tr>`
     })
     .join('')}</tbody></table></div>`
}

export function answers(ctx, s) {
  const { r, row, role } = facts(s.counter)
  return `<div class="eyebrow">Liquid · ${r.fourth} fourth · ${role === 'Hidden' ? 'no role call' : role + ' known'}</div>
   <h3>${pair(row)}</h3><p>${proofOfPlay(s.counter)}</p>
   ${matrix(r, row, role)}
   ${ctx.button('wvAllPairs', 'All ' + r.rows.length + ' pairs ' + ctx.icon('arrow', 14), 'textlink')}`
}

export function allPairs(ctx, s) {
  const x = s.counter
  const { r, role, row } = facts(x)
  const entries = r.rows.map((p, i) => ({ p, i, c: p.cases[role] }))
  const byOutcome = (e) => (e.c.passes.length ? 0 : !e.c.counters.length ? 1 : e.p.routes.length ? 2 : 3)
  entries.sort((a, b) => byOutcome(a) - byOutcome(b) || pair(a.p).localeCompare(pair(b.p)))
  return `<div class="eyebrow">${r.fourth} fourth · ${role === 'Hidden' ? 'no early role call' : role + ' known'}</div>
    <h3>${r.tactical} pairs can set up a plan.</h3>
    <p>${r.rows.length} pairs fill the roles. ${r.routes} tactical combinations remain after checking jobs. Every response must work against the same two visible picks, whatever Cloud9 intends.</p>
    ${visibility(r, role)}
    ${row ? `<details class="mxDetails"><summary>All checks for ${pair(row)}</summary>${matrix(r, row, role)}</details>` : ''}
    <div class="prBans">${entries
      .map(({ p, i, c }) => {
        const where = c.counters.includes(p.reply) ? p.reply : c.counters[0]
        return `<button class="plain" data-do="wvLock" data-val="${i}" aria-pressed="${i === x.index}">
       <span>${pair(p)}</span><small>${!p.routes.length ? 'No plan' : where ? where + ' stops' : status(c)}</small>${ctx.icon('arrow', 15)}
      </button>`
      })
      .join('')}</div>`
}

export function vetoPanel(ctx, s) {
  const { r } = s.counter
  const gragas = isFlex(r)
  const reason = {
    start: gragas ? 'Can he force contact with the four?' : 'Can Slicing Maelstrom get in range?',
    reset: 'Is Explosive Cask available to peel?',
    anchor: 'Can Gragas absorb a dive here?',
  }
  return `<div class="eyebrow">Sensitivity · Liquid only</div>
   <h3>What should we stop counting?</h3>
   <p>Withdraw one job from Liquid’s ${r.name}. Cloud9 keeps the same tools. We test all ${r.checked} bans after Annie again and return to the Jax ban with no early role call.</p>
   <div class="mxObjections">${[...r.choices, '']
     .map(
       (k) => `<button class="plain" data-do="wvVeto" data-val="${k}" aria-pressed="${r.veto === k}">
     <span>${k ? 'Remove ' + jobs[k].toLowerCase() : 'Restore all credits'}<small>${k ? reason[k] : 'Use the original ability tags'}</small></span>${ctx.icon('arrow', 16)}
   </button>`,
     )
     .join('')}</div>
   <p>Spell names alone cannot tell us about vision, pathing, range or cooldowns. A job credit can change the draft result without settling any of those questions.</p>
   <div class="rcLinks">${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/' + r.name + '.json', 'Riot ability data')}</div>`
}

function reportLines(s) {
  const { r } = s.counter
  const t = r.totals
  const source = isFlex(r)
    ? 'Josedeodo jungle Gragas · FlyQuest vs TSM, 25 June 2021.'
    : 'Morgan top Kennen · three LCK Summer 2024 starts. No starts in his ' +
      r.lck.games +
      ' projected 2025 LCK games.'
  const toggle = r.veto
    ? 'Withdraw Liquid ' + r.name + ' ' + jobs[r.veto].toLowerCase() + '.'
    : 'Keep all listed spell credits.'
  const lines = [
    'Counterfactual after 14 observed turns · Annie then Jax banned. Cloud9 has permission for Blaber jungle Gragas.',
    'Count ' +
      s.ruling.changed.join(' and ') +
      ' as engage. ' +
      (r.variant.startsWith('yunara_') ? 'Yunara clears mid.' : 'Twisted Fate clears before rotating.') +
      ' ' +
      toggle,
    'One Liquid role exception · ' + source + ' Current readiness unknown.',
    `Liquid picks ${r.fourth} fourth. ${r.tactical} of ${r.rows.length} Cloud9 pairs can fill a map plan.`,
  ]
  if (isFlex(r))
    lines.push(
      `Known top · ${t.Top.passes} pairs hold. Known jungle · ${t.Jungle.passes}. Role unknown · ${t.Hidden.passes}.`,
    )
  if (r.menus.length) {
    const menu = r.menus[0]
    if (menu.length === 1)
      lines.push(`Liquid can always close with ${menu[0]}. Cloud9 cannot steal the pick in this pool.`)
    else {
      const first = r.rows.filter((p) => p.reply === menu[0]).map(pair)
      lines.push(
        `If Cloud9 shows ${first.join(', ')}, Liquid can close ${menu[0]}. For all other pairs, take ${menu[1]}.`,
      )
    }
    lines.push(
      `${r.forced} of ${r.checked} Cloud9 bans leave a Liquid fourth that forces a reply to every visible pair. This result allows Liquid to see the ban first.`,
    )
    lines.push(
      `Hold the plan. Review ${r.permission.player}’s ${r.name} in ${r.permission.role.toLowerCase()} before spending the practice block.`,
    )
  } else {
    const passing = r.rows.filter((p) => p.cases.Hidden.passes.length)
    lines.push(
      'Against ' +
        r.fourth +
        ' fourth with no advance role disclosure, use one of ' +
        passing.map(pair).join(', ') +
        '.',
    )
    const late = r.rows.find(
      (p) => p.routes.length && !p.cases.Hidden.passes.length && !p.cases.Hidden.counters.length,
    )
    if (late) {
      const branch = late.routes.findIndex((a) => a.mode === 'river')
      const exception = late.failures[branch]
      lines.push(
        'Conditional switch with ' +
          pair(late) +
          '. Group for river unless Liquid finishes ' +
          tags(exception) +
          '. Then play side pressure.',
      )
    }
    lines.push(
      'Covering Cloud9 ban · ' +
        r.covering.join(', ') +
        '. Test the disputed job before using this response.',
    )
  }
  lines.push(
    'A tactical check can rule a line out on paper. It cannot estimate a win or establish that a player has prepared a pick.',
  )
  return lines
}

export function scoutNote(ctx, s) {
  const { r } = s.counter
  return `<div class="eyebrow">Cloud9 vs Liquid · game 3 · model</div>
   <h3>${r.menus.length ? 'Hold the plan.' : 'Check the disputed job.'}</h3>
   ${reportLines(s)
     .map((line) => `<p>${line}</p>`)
     .join('')}
   <div class="row">
   ${ctx.button('wvSaveCounter', 'Download scout brief', 'primary')}
   ${ctx.button('wvBreadth', 'Role search', 'plain')}
   ${ctx.button('wvOld', 'Sources', 'plain')}</div>`
}

export function saveNote(s) {
  const { r } = s.counter
  const urls = isFlex(r)
    ? ['https://gol.gg/game/stats/32260/page-game/', 'https://www.youtube.com/watch?v=XqeWqU6S-Rk']
    : [60056, 61770, 62069].map((n) => 'https://gol.gg/game/stats/' + n + '/page-game/')
  return [
    'MĒTIS / Scout brief · Cloud9 vs Team Liquid, game 3 · ' + s.data.patch,
    ...reportLines(s),
    'Older game evidence',
    ...urls,
    'Draft facts from LoL-Draft via Leaguepedia, CC BY-SA 4.0. Earlier starts adapted from ChainCC, CC BY 4.0. Analysis by MĒTIS.',
  ].join('\n\n')
}

export function assumptions(ctx, s) {
  const r = s.counter.r
  return `<div class="eyebrow">Model · patch ${s.data.patch}</div><h3>Stop the draft at turn 14.</h3>
 <p>The six picks above and the earlier ${s.studies.default.locked.length} series locks are recorded. Everything after Renekton is a proposed draft. Liquid bans Annie and Cloud9 bans Jax.</p>
 <p>${s.method === 'sequential' ? 'Twisted Fate may clear mid before moving.' : 'Yunara may hold mid while Twisted Fate moves.'} Count ${s.ruling.changed.join(' and ')} as engage. ${r.veto ? 'We removed Liquid’s ' + jobs[r.veto].toLowerCase() + ' credit on ' + r.name + '.' : ''}</p>
 <h3>One older role per team.</h3>
 <p>Let Blaber play jungle Gragas despite zero starts in ${s.reserve.games} earlier local games. This makes Jax a covering ban against all ${Object.keys(s.reserve.responses).length} fourths in Liquid’s original pool. Taking Wukong away from Liquid is one of the proposed river plans.</p>
 <p>Now let ${r.permission.player} play ${r.name} ${r.permission.role.toLowerCase()} as well. The question is whether any fixed Cloud9 pair and plan covers every legal last pick. Neither older appearance establishes readiness.</p>
 <div class="row">${ctx.button('wvBack', 'See Cloud9’s repair', 'primary')} ${ctx.button('wvOld', 'Older roles', 'textlink')} ${ctx.button('wvReset', 'Play from turn 15', 'plain')}</div>`
}
