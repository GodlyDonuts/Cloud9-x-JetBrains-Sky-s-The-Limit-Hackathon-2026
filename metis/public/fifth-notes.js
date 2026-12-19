import { firstMove, replay } from './fifth-play.js'
import { turnText, fullTurn } from './fifth-art.js'
import { title, pair, icon, caps, plain, cta, chevron, next, link, caption } from './relay-ui.js'

const fmt = (n) => n.toLocaleString('en-US')
const names = (c) => pair([c.top, c.jungle])
const badges = (xs) => xs.map((n) => `<span class="rlChampion">${icon(n)}${title(n)}</span>`).join('')
const starts = (ctx, p, n, text) => plain(ctx, 'rlStarts', text + chevron, p + '|' + n)
const paper = (r, head, body) => `<div class="rlPaper fpPaper">${caps(head)}${body}</div>`
const head = (a, b) => `<h3>${a} <em>${b}</em></h3>`
const binds = (r) =>
  r.archive
    ? 'Ban Pantheon first. Leave Xin Zhao available and spend the second ban outside both role pools.'
    : 'Ban Xin Zhao, then Pantheon.'
const status = (r) =>
  r.customBan
    ? 'Your current bans differ from the policy below. The guarantee applies only to the policy.'
    : ''
const card = (ctx, key, v, label, sub, active = false) =>
  `<button class="plain fpLink" data-do="${key}" data-val="${ctx.esc(v)}" aria-pressed="${active}"><span><b>${label}</b><small>${sub}</small></span>${next}</button>`
function proof(ctx, r) {
  const { s, proof: p } = r.study
  const count = p.valid.length
  const sample = r.f.page === 'open'
  const settings = caption(r.config.case)
  const f = r.archive
  const certificate = f
    ? `${head('Why', 'Jax and Vi?')}
 <p>Demand ${f.ceiling.limit} earlier appearances together for each top–jungle pair. Liquid can force one particular answer even if Cloud9 prepares every eligible pair.</p>
 <p>Take K’Sante. Ban Ambessa and Gnar. If Cloud9 already removed Gnar, spend the ban elsewhere. Take Xin Zhao if he’s open. Otherwise take Maokai or Poppy. At least one of those two remains.</p>
 <p><b>Only Jax and Vi survive that test.</b> They have ${f.ceiling.limit} starts together, just one on patch 26.11. Raising the requirement by one kills every possible list. Requiring every entire five to have played together in 2026 also fails.</p>
 <p>The bound lets Cloud9 see both opposing bans and gives them their preferred bot ending. Even with that help they cannot do better. The five on screen reach the bound with no advance knowledge under all 32 rule combinations.</p>
 ${plain(ctx, 'rlFifthSources', 'Check the matches ' + next)}`
    : `${head(count ? 'Why four' : 'Why five', count ? 'can hold.' : 'are necessary.')}
 <p>Choose the pairs <b>before Liquid’s turn 12</b>. After their fourth pick, one prepared pair must work against every supported last pick. Three pairs fail. Liquid can steal a shared top and ban the other two. Hiding all the tops leaves too few ways to start against double disengage.</p>
 <div class="fpTotals">
  ${[
    [p.total, 'sets of four from ' + s.cards.length + ' eligible pairs'],
    [p.remaining, 'after ruling out junglers Liquid can take'],
    [p.live, 'after K’Sante and two bans'],
    [count, 'after a top pick and two bans'],
  ]
    .map(([n, z]) => `<span><b>${fmt(n)}</b> ${z}</span>`)
    .join('')}
 </div>
 <p>${count ? 'Each remaining set passed the full order check.' : 'No four survives. The search also constructs a five that passes every order.'} The proof includes all first picks available to Liquid here and both later bans, even if Cloud9 changes its replies.</p>
 ${sample ? plain(ctx, 'rlFifthMenu', 'See the six sets ' + next) : ''}
 <details><summary>Why can’t the jungler be shared?</summary><p>A safe four must have two rows with a top Liquid can take. Otherwise Liquid can force a double reset by starting Maokai or K’Sante. Take a shared top from one row and a shared jungler in another. Two bans remove the others. Banning a planned steal yourself still removes your own pair.</p></details>
 <details><summary>How the five are chosen</summary><p>The initial search finds ${fmt(r.repair.count)} sufficient sets of five. Each uses ten distinct champions and has three pairs with three starts safe from double disengage. Keep as many prepared pairs as possible, then prefer senior starts, reach, and more even experience. Swap pair then tests reusing a champion. Three disjoint replies must still survive each pick order, but the three may change with the picks.</p></details>`
  return paper(
    r,
    'Before the draft　/　Model',
    `${certificate}
 <h4>What counts as a pass?</h4><p>Two independent ways to start and a zone of control. Then more starts than Liquid’s resets or more ways to reach the carries than they have anchors. Annie supplies initiation and control. These are assumptions about jobs. The check cannot predict a fight.</p>
 <p>${settings}</p>
 <h4>How to play the bans</h4>
 <p>${status(r)} ${binds(r)} If a target is gone, use a fresh name outside both pools. For each of ${s.orders.length} supported pick orders before bans, at least three disjoint replies survive the picks and leave three possible endings. Liquid’s two bans cannot remove all three.</p>
 <p>${s.opponents.length} third picks × ${s.free.length - 1} first bans × ${s.free.length - 3} second bans = <b>${fmt(s.opponents.length * (s.free.length - 1) * (s.free.length - 3))} Liquid histories</b> for this policy. These counts carry no likelihood.</p>
 ${plain(ctx, 'rlFifthSettings', 'Change the role filter ' + next)}
 <p>Open data from ${link('https://chaincc.lol/free/data', 'ChainCC')} and the June draft archive. Reproduce with <code>python3 -m tools.verify_fifth --all --client</code> in the source edition. Full method in docs/FIFTH.md.</p>`,
  )
}
function menu(ctx, r) {
  return paper(
    r,
    'Rewind to turn 11',
    head('Six ways', 'to prepare.') +
      `<p>Each set holds before the Skarner exception. Choose one to restart with those assignments. All six need Skarner in Cloud9’s jungle.</p>` +
      r.study.original
        .map((cards, i) =>
          card(ctx, 'rlFMenu', i, 'Set ' + (i + 1), cards.map(names).join('　·　'), i === r.f.menu),
        )
        .join(''),
  )
}
function turn(ctx, r, i) {
  const pool = r.legal[i]
  const used = r.moves[i]
  const priority = new Set([
    ...r.rows.flatMap((x) => [x.c.top, x.c.jungle]),
    ...r.natural,
    'Skarner',
    'Xin Zhao',
    'Pantheon',
    'Vi',
  ])
  const button = (n) => {
    const candidate = i === 5 ? r.assessed.find((a) => a.o.fourth === n) : null
    const desc = candidate
      ? candidate.safe.length + ' of ' + (r.archive ? r.plan.selected.length : 4) + ' pairs hold'
      : r.natural[i] === n
        ? 'Suggested'
        : r.rows.find((z) => [z.c.top, z.c.jungle].includes(n))
          ? 'In this set'
          : ''
    return `<button class="plain fpPick" data-do="rlFPlay" data-val="${ctx.esc(i + '|' + n)}" aria-pressed="${r.shown > i && used === n}">${icon(n)}<span>${title(n)}<small>${desc}</small></span></button>`
  }
  const groups =
    i === 0 || i === 5 ? [pool] : [pool.filter((n) => priority.has(n)), pool.filter((n) => !priority.has(n))]
  return paper(
    r,
    'Turn ' + (12 + i) + '　/　' + fullTurn(i),
    head(pool.length + ' legal', i === 0 || i === 5 ? 'picks.' : 'bans.') +
      `<p>${i === 5 ? (r.archive ? 'Counts use the unfiltered five-pair rebuild.' : 'Counts use the original four pairs, before any repair.') : 'Later turns adjust to your choice. Both teams must use distinct champions.'}</p>` +
      groups
        .map(
          (rows, j) =>
            `${j ? '<h4>Other legal names</h4>' : ''}<div class="fpPickGrid">${rows.map(button).join('')}</div>`,
        )
        .join(''),
  )
}
function settings(ctx, r) {
  const { f } = r
  const rows = [
    [1, 'Josedeodo · Skarner', 'One 2026 jungle start with Yeon and CoreJJ.'],
    [16, 'Blaber · Lillia', 'Allow his Worlds start and credit Lillia with independent initiation.'],
    [2, 'Josedeodo · Nidalee', 'Add the earlier jungle evidence. No 2026 start in this window.'],
    [4, 'Senior games only', 'Drop Challengers and promotion games. Frog loses Kennen.'],
    [8, 'K’Sante only peels', 'Remove his independent start on both teams.'],
  ]
  return paper(
    r,
    'Model assumptions',
    head('Change', 'a rule.') +
      `<p>${caption(r.config.case)} Changes take you to the draft test and reset custom turns. The search runs again.</p>` +
      rows
        .map(([k, n, t]) => card(ctx, 'rlFBit', k, (f.bits & k ? 'On　' : 'Off　') + n, t, !!(f.bits & k)))
        .join('') +
      `<p>${r.proof.valid.length} viable sets of four. ${r.study.s.orders.length} Liquid pick orders before bans.</p>${plain(ctx, 'rlFifthProof', 'Show the search ' + next)}`,
  )
}
function draft(ctx, s, r) {
  const data = s.data
  const turns = [...data.prefix, 'Annie', ...r.moves.slice(0, r.shown)]
  const team = ['C9', 'TL', 'C9', 'TL', 'C9', 'TL', 'C9', 'TL', 'TL', 'C9', 'C9']
  return paper(
    r,
    'June 13, 2026　/　Game 3',
    head('The', 'opening.') +
      `<p>Keep the first ten actions of Cloud9 vs Team Liquid on 26.11. Replace the players with their announced 2027 rosters. At turn 11 choose Annie instead of Twisted Fate. Every subsequent turn is modeled.</p>
 <div class="fpOpening">${turns.map((n, i) => `<div><small>${String(i + 1).padStart(2, '0')}　${i < 11 ? team[i] + ' ' + (i < 6 ? 'ban' : 'pick') : turnText(i - 11)}</small>${badges([n])}</div>`).join('')}</div>
 <h4>Cloud9</h4><p>${data.players.Cloud9.join('　·　')}</p>
 <h4>Team Liquid</h4><p>${data.players['Team Liquid'].join('　·　')}</p>
 ${data.previous.map((players, i) => `<h4>Game ${i + 1} locks</h4><div class="fpBadges">${badges(players)}</div>`).join('')}
 <p>Role starts include games after June. Earlier picks stay out for both sides. Earlier bans return.</p>
 ${plain(ctx, 'rlFifthProof', 'Model and evidence ' + next)}`,
  )
}
function detail(ctx, r, i) {
  const row = r.rows[i],
    c = row.c
  const [t, j] = [c.top, c.jungle]
  const info = (p, n) => {
    const [total, senior] = r.data.counts[p].champs[n]
    return starts(ctx, p, n, p + ' · ' + total + ' starts · ' + senior + ' senior')
  }
  const record = row.record || {}
  const stop = row.stop
  const desc = c.unavailable
    ? 'This pair is ineligible under the current rules.'
    : row.below
      ? 'This pair falls below the requested number of prior games.'
      : stop >= 0
        ? title(r.moves[stop]) + ' gone on turn ' + (12 + stop) + ' · ' + turnText(stop) + '.'
        : r.shown < 6
          ? 'Both champions are available here.'
          : row.ready
            ? 'One river assignment covers ' + row.hit.live.length + ' eligible last picks.'
            : 'Uncovered last picks include ' + row.hit.lost.map(title).join(', ') + '.'
  return paper(
    r,
    'Cloud9　/　Pair ' + (i + 1),
    head(title(t), '+ ' + title(j)) +
      `<p>${desc}</p>
  <div class="fpBadges">${badges([t, j, 'Annie', 'Yunara', 'Lulu'])}</div>
  <p>${info('Frog', t)}<br>${info('Blaber', j)}</p>
  ${!c.unavailable ? `<p>Starts with ${c.start.map(title).join(', ')}. ${c.reach.length ? 'Reach from ' + c.reach.map(title).join(', ') + '.' : 'No separate reach credit.'}</p>` : ''}
  <h4>Earlier maps together</h4>
  <p>${record.prior || 0} top and jungle co-starts before June 13. ${record.priorBoard || 0} on patch 26.11. ${record.priorAnnie || 0} with Annie mid. ${record.priorCore || 0} with the full five. Any players in those roles count here.</p>
  ${r.shown === 6 && row.ready ? cta(ctx, 'rlFTrain', 'Train this pair', i) : stop >= 0 ? plain(ctx, 'rlEditTurn', 'Change turn ' + (12 + stop) + next, stop) : plain(ctx, 'rlFifthProof', 'See the full test ' + next)}`,
  )
}
function alternatives(ctx, r) {
  const { fresh, reused, old, live, edit, outside } = firstMove(r)
  const list = r.eligible
  const extra = new Set(reused.map((c) => c.top))
  const trained = [...extra].map(title).join(', ')
  const variant = live.filter((c) => reused.includes(c)).length
  const change = edit
    ? plain(ctx, 'rlFProbe', 'Ban ' + title(edit.name) + ' instead of ' + title(edit.from) + next)
    : r.moves.some((n, i) => n !== r.natural[i])
      ? plain(ctx, 'rlFResetGrid', 'Restore the original turns ' + next)
      : ''
  const stress = old
    ? 'An original pair still covers this line.'
    : !live.length
      ? outside.length
        ? 'None of these additions covers this line. Outside the list, ' +
          outside.length +
          ' pairs do, including ' +
          names(outside[0]) +
          '.'
        : 'No roster pair covers this line. Delay the fight or give the objective.'
      : variant === live.length && extra.size === 1
        ? 'Every remaining option needs ' + trained + ' to start independently.'
        : 'The outlined cells still cover each legal last pick.'
  const tops = [...new Set(list.map((c) => c.top))]
  const jungles = [...new Set(list.map((c) => c.jungle))]
  const pairCount = list.filter((c) => c.record?.prior).length
  const repeated = list.filter((c) => c.record?.priorCore > 1)
  const seen = list.filter((c) => c.record?.priorCore)
  const selected = r.plan.selected[4].key
  const def = r.repair.selected[4].key
  const max = Math.max(1, ...list.map((c) => c.record?.prior || 0))
  const target = (t, j, cells) => {
    const c = cells.find((c) => c.top === t && c.jungle === j)
    if (!c) return '<td>—</td>'
    const count = c.record?.prior || 0
    const complete = c.record?.priorCore || 0
    return `<td><button class="plain fpCell${!old && live.includes(c) ? ' fpLive' : ''}" data-do="rlFSwap" data-val="${ctx.esc(c.key)}" aria-pressed="${selected === c.key}"
    style="--level:${Math.sqrt(count / max).toFixed(3)}"
    title="${names(c)} · ${count} together · ${complete} with the full five">
    <span>${count}</span>${complete ? `<i aria-hidden="true">${complete}</i>` : ''}
    <span class="srOnly"> prior games for ${title(t)} and ${title(j)}, ${complete} with this five. ${live.includes(c) ? 'Covers' : 'Does not cover'} this line if Annie only follows.</span></button></td>`
  }
  const row = (t, cells) =>
    `<tr><th scope="row">${icon(t)}<span>${title(t)}</span></th>${jungles.map((j) => target(t, j, cells)).join('')}</tr>`
  const reuseRows = reused.length
    ? `<tbody class="fpReuse"><tr><th colspan="${jungles.length + 1}">Reuse a champion · ${reused.length} options</th></tr>${[...extra].map((t) => row(t, reused)).join('')}</tbody>`
    : ''
  return paper(
    r,
    'Choose another fifth　/　Model',
    head(list.length + ' ways', 'to finish.') +
      `<p>Keep all four pairs. ${fresh.length} additions use two new champions.${reused.length ? ' Another ' + reused.length + ' reuse a champion.' : ''} Each passes the full draft test under the prescribed bans with Annie able to start.</p>
   <div class="fpStress">
     <div><b>${old ? 'Yes' : live.length}<small>${old ? '' : ' / ' + list.length}</small></b>
     <span><strong>If Annie only follows</strong>${stress}</span></div>
     <small>This line only · ${r.moves.map(title).join(' → ')}</small>
     ${change}
   </div>
   <table class="fpMatrix">
   <caption>Prior games together　<span>Gold number = full five</span></caption>
   <thead><tr><th scope="col">Top / JG</th>${jungles.map((j) => `<th scope="col">${icon(j)}<span>${title(j)}</span></th>`).join('')}</tr></thead>
   ${reuseRows}<tbody class="fpFresh">${reused.length ? '<tr class="fpNew"><th colspan="' + (jungles.length + 1) + '">Two new champions · ' + fresh.length + ' options</th></tr>' : ''}${tops
     .filter((t) => fresh.some((c) => c.top === t))
     .map((t) => row(t, fresh))
     .join('')}</tbody></table>
   <p>Select a cell to replay it. ${pairCount} pairs played together before June 13. ${seen.length} had the same five. ${repeated.length === 1 ? 'Only ' + names(repeated[0]) + ' did it twice.' : ''} All teams and patches in the 2026 sample count. These games do not enter the ranking.</p>
   ${plain(ctx, 'rlFSwap', 'Restore ' + names(r.repair.selected[4]) + next, def)}`,
  )
}
function roster(ctx, r) {
  const { singles } = r.data.fifth
  return paper(
    r,
    'Public starts　/　2026',
    head('One game', 'each.') +
      `<p>We looked at every available one-start permission still excluded after the Poppy exceptions. Liquid’s other 20 can all be admitted together. Only Skarner breaks all six sets. Against that change only Blaber’s Lillia brings four back. All 15 other Cloud9 permissions together fail.</p>
  <h4>May 10 · Liquid vs LYON</h4><p>Josedeodo won game two on Skarner alongside Yeon and CoreJJ. ${link('https://gol.gg/game/stats/77748/page-fullstats/', 'Match stats')}</p>
  <h4>October 15 · Cloud9 vs Karmine Corp</h4><p>Blaber lost game five on Lillia. Test whether she can mark a target and cast Lilting Lullaby without an ally initiating first. Withhold that job and the four-pair rescue fails. ${link('https://gol.gg/game/stats/83602/page-game/', 'Match stats')}</p>
  ${['S', 'F']
    .map(
      (seat) =>
        `<details><summary>${seat === 'S' ? 'Liquid · 21 permissions' : 'Cloud9 · 16 permissions'}</summary>${singles
          .filter((v) => v.seat === seat)
          .map((v) => starts(ctx, v.player, v.name, v.game.day + '　' + v.player + ' / ' + title(v.name)))
          .join('<br>')}</details>`,
    )
    .join('')}
  ${plain(ctx, 'rlFifthSettings', 'Change the role filter ' + next)}`,
  )
}
function sources(ctx, r) {
  const f = r.archive
  const data = f?.archive || r.data.fifth.archive
  const { scope } = data
  const dates = `<p>${link('https://chaincc.lol/free/data', 'ChainCC 2026')} · CC BY 4.0. Joined player roles to team selections. ${fmt(scope.games)} of ${fmt(scope.ids)} games met these filters. ${fmt(scope.prior)} were before June 13 UTC, including ${scope.priorBoard} on patch 26.11. All competitions, including academy and qualifiers.</p>`
  if (f) {
    return paper(
      r,
      'Evidence sensitivity',
      head('Where they', 'played.') +
        dates +
        `<p>${r.f.inclusive ? 'Include' : 'Exclude'} 461 games with missing club IDs. One is Jax and Vi for TQ DURPA KASHLQ on February 25. Including them raises the prior floor from 26 to 27. Jax and Vi are still necessary.</p>` +
        f.selected
          .map(
            (
              c,
            ) => `<details><summary>${names(c)} · ${c.record.prior} prior · ${c.record.priorBoard} on patch</summary>
    <p>${c.record.priorAnnie} with Annie mid. ${c.top === 'Jax' ? 'All earlier games' : 'Patch 26.11 only'} below.</p>
    ${data.examples[c.key].map(([date, league, team, vs, num, ref, patch, t, j, mid]) => `<p><b>${ctx.esc(team)} · ${ctx.esc(t)} and ${ctx.esc(j)}</b><br>${date} · ${ctx.esc(league)} · vs ${ctx.esc(vs)} G${num} · ${ctx.esc(mid)} mid<br>${ctx.esc(ref)} · ${'2' + patch.slice(1)}</p>`).join('')}</details>`,
          )
          .join('') +
        plain(ctx, 'rlFifthProof', 'Show the limit ' + next),
    )
  }
  const games = data.games.filter(
    (x) => x.roles.map((y) => y[1]).join('|') === 'Jayce|Wukong|Annie|Yunara|Lulu',
  )
  return paper(
    r,
    'Same five　/　Game two',
    head('Two', 'qualifiers.') +
      dates +
      games
        .map(
          (g) => `<h4>${g.team} vs ${g.vs}</h4>
  <p>${ctx.date(g.at)} · Patch 2${g.patch.slice(1)} · ${g.won ? 'Win' : 'Loss'} · ${link('https://gol.gg/game/stats/' + (g.team === 'LYON' ? '78154' : '78578') + '/page-fullstats/', 'Game stats')}</p>
  <div class="fpBadges">${badges(g.roles.map((x) => x[1]))}</div>
  <p>${g.roles.map((x) => x[0]).join('　·　')}</p>
  <div class="fpBadges">${badges(g.other)}</div>
  <p>${g.ref}</p>`,
        )
        .join('') +
      `<p>Gold comes from the role joins. Different teams, patches and opposing drafts prevent causal comparison. No outcome was used in the search.</p>`,
  )
}
export function inspectFifth(ctx, s, key, v) {
  const r = replay(s.data, s.fifth)
  r.data = s.data
  switch (key) {
    case 'turn':
      return ['Turn ' + (+v + 12), turn(ctx, r, +v)]
    case 'proof':
      return ['The search', proof(ctx, r)]
    case 'duo':
      return ['Pair evidence', detail(ctx, r, +v), false]
    case 'menu':
      return ['Starting set', menu(ctx, r)]
    case 'settings':
      return ['Role filter', settings(ctx, r)]
    case 'alternatives':
      return ['Swap pair', alternatives(ctx, r)]
    case 'roster':
      return ['Single starts', roster(ctx, r)]
    case 'draft':
      return ['The draft', draft(ctx, s, r)]
    case 'sources':
      return ['Match records', sources(ctx, r)]
  }
}
