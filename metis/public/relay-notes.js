import {
  K,
  P,
  G,
  caps,
  rule,
  champ,
  title,
  cta,
  plain,
  next,
  chevron,
  back,
  sourceNames,
  caption,
  link,
  cutoffs,
  num,
} from './relay-ui.js'

const groups = [
  ['Third pick search', ['full', 'zyra', 'flex']],
  ['Last pick', ['signal', 'pin']],
  ['Poppy roles and early bans', ['jungle', 'top', 'early', 'early-gragas', 'early-ksante']],
  [
    'Player evidence',
    ['senior', 'one', 'three', 'archive', 'fresh', 'tf', 'tf-zyra', 'ivern', 'maokai', 'kennen'],
  ],
  ['Spells and timing', ['xin', 'split', 'shove', 'zone', 'ambessa', 'jax', 'neither']],
  [
    'Does Zyra solve it?',
    ['roots', 'zyra-xin', 'zyra-shove', 'zyra-split', 'zyra-senior', 'galio', 'duo-anchor'],
  ],
]
export function tests(ctx, s) {
  const d = s.line
  const opts = groups
    .map(
      ([name, keys]) =>
        `<div class="rlTestSet">${caps(name)}${keys
          .map((key) => {
            const entries = s.data.cases[key]
            const opener = key === 'tf' || key === 'tf-zyra' ? 'Twisted Fate' : 'Taliyah'
            const row = entries[opener]
            return `<button class="plain rlTest" data-do="rlCase" data-val="${key}" aria-pressed="${d.case === key}">
    <span>${sourceNames[key]}</span><span class="rlRuler"><s style="width:${(100 * row.both.length) / row.replies.length}%"></s></span>
    <span>${row.both.length} / ${row.replies.length}</span></button>`
          })
          .join('')}</div>`,
    )
    .join('')
  return `<div class="rlPaper">${rule('Sensitivity　 /　 Taliyah at 11')}
 <h3>What can you <em>defend?</em></h3>
 <p>Each row counts Liquid third picks where Cloud9 can keep two distinct finishes. All start with Taliyah except the two Twisted Fate tests. Choose a row to replay it.</p>
 <p class="rlSelection"><b>${sourceNames[d.case]}</b> · ${caption(d.case)}</p>
 ${opts}
 <p>Two 2026 starts in role is an evidence filter. It does not measure skill. Scores are exact under the stated rules. None is a likelihood.</p>
 </div>`
}
export function pivotsDialog(ctx, s) {
  const outcomes = s.data.pivots
  return `<div class="rlPaper">${rule('Response check　 /　 Turn 09')}
 <h3>Liquid can <em>change course.</em></h3>
 <p>Release Akali and take Maokai off the board at five. Keep Neeko. Let Quid replace Viktor before Cloud9 shows Taliyah. The tested continuation still assumes Ezreal.</p>
 ${Object.entries(outcomes)
   .map(([name, test]) =>
     test
       ? ctx.button(
           'rlTryMid',
           champ(name) + `<span>${test.guarantee ? 'Both plans' : 'Breaks guarantee'}</span>`,
           'plain rlTestMid',
           name,
         )
       : `<div class="rlTestMid">${champ(name)}<span>Denies Cloud9’s pick</span></div>`,
   )
   .join('')}
 <p>Each mid has at least two Quid starts. This screen varies one opposing turn. A real change to the first bans could alter the entire opening.</p>
 </div>`
}
export function boardDialog(ctx, s, mode, finish = null) {
  const d = s.line
  const prefix = d?.prefix || s.data.graphs[s.scene].prefix
  const seq = [
    ...prefix,
    d?.opener || 'Taliyah',
    d?.third || 'Ezreal',
    ...(s.page === 5 && s.phase !== 'program'
      ? d.bans.slice(0, 3)
      : mode === 'wheel'
        ? (d?.bans || ['Ambessa']).slice(0, s.moves.length === 2 ? 4 : 3)
        : d.bans),
    ...(mode === 'line' && s.page !== 5 && (s.page !== 3 || finish) && d?.fourth ? [d.fourth] : []),
    ...(finish
      ? [...finish.t.pair, ...((s.page === 4 || s.page === 3) && s.call === 'open' ? [] : [finish.last])]
      : []),
  ]
  const early = prefix[4] !== 'Akali'
  const teams = 'FSFSFSFSSFFSSFSFSFFS'
  const rows = seq
    .map((c, i) => {
      const seat = teams[i] === 'F' ? 'Cloud9' : 'Liquid'
      const changed = i < 10 && s.data.prefix[i] !== c
      const type = i < 6 || (i >= 12 && i < 16) ? 'Ban' : 'Pick'
      return `<div class="rlActionRow"><small>${num(i + 1)}</small><b>${seat}</b><span>${type}</span>${champ(c)}
   <small>${changed ? 'Replaces ' + title(s.data.prefix[i]) : i < 10 ? (early && i > 4 ? 'Held fixed' : 'June') : 'Model'}</small></div>`
    })
    .join('')
  return `<div class="rlPaper">
 ${rule('Cloud9 first　 /　 Patch ' + s.data.patch)}<p>${early ? 'Change one opening ban. The unchanged later picks are a condition on this result.' : 'Keep the first ten actions of June 13 game three.'} ${d?.opener === 'Twisted Fate' ? 'Keep the recorded Twisted Fate at 11.' : 'At 11, replace Twisted Fate with ' + title(d?.opener || 'Taliyah') + '.'} Game three originally continued with Ezreal, Gnar and Renekton.</p>
 <div class="rlSequence" style="--turns:${Math.ceil(seq.length / 2)}">${rows}</div>
 <p>${d?.case === 'fresh' ? 'The fresh-board control releases the earlier twenty picks.' : 'Previous bans reset. Both teams lose access to each earlier pick.'}</p>
 ${s.data.previous.map((list, i) => `<details><summary>Game ${i + 1}　/　10 picks</summary><div class="rlTiles">${list.map(champ).join('')}</div></details>`).join('')}
 <p>At turn 17 Liquid takes a fourth pick. Cloud9 takes both remaining champions before Liquid picks last. Each validated finish leaves a supported Liquid last. The order of Cloud9’s final two champions is interchangeable.</p>
 <p>${link(cutoffs.cloudgame, 'Played game')}　${ctx.guide ? plain(ctx, 'rlArchive', 'Field guide ' + next) : '<a href="#wave">Open the June analysis →</a>'}</p>
 </div>`
}
const proofSources = [
  ['cloud', 'Cloud9 roster'],
  ['liquid', 'Liquid roster'],
  ['origin', 'ChainCC tables'],
  ['coach', 'June interview'],
  ['december', 'Bot lane interview'],
  ['lcs', 'Lock-In'],
  ['patch', 'Patch preview'],
]
const refs = () => proofSources.map(([key, name]) => link(cutoffs[key], name)).join('　')
export function position(ctx, s) {
  const scene = s.page === 0 ? s.scene : s.line.case
  const p = s.data.players
  return `<div class="rlPaper">
 ${rule('Roster replay　 /　 December 2026')}<h3>Two players <em>switched sides.</em></h3>
 <p>In June, Yeon and CoreJJ played for Liquid. Now they play for Cloud9. They have three starts together on Yunara and Lulu. Can their new team keep this opening?</p>
 <div class="rlPeople">${Object.entries(p)
   .map(
     ([club, players]) =>
       `<div>${caps(club)}${players.map((name, i) => plain(ctx, 'rlPlayer', `<span>${ctx.icon(s.data.roles[i], 16)}${name}</span> <span>${s.data.counts[name].total} ${chevron}</span>`, name)).join('')}</div>`,
   )
   .join('')}</div>
 <p>${Object.values(s.data.counts).reduce((a, c) => a + c.total, 0)} role starts on 480 maps. Select a player for every recorded champion. These counts come from the players’ 2026 clubs. No 2027 games or results are assumed.</p>
 <div class="rlSelection">${caps(sourceNames[scene])}<p>${caption(scene)}</p></div>
 <div class="rlActions">${cta(ctx, 'rlBoard', 'See the turns')}${plain(ctx, 'rlCase', 'Start with 2026 only ' + next, 'full')}</div>
 <details open><summary>What is being tested?</summary>
 <p>Cloud9’s coach described a plan to use Twisted Fate to help Ambessa pressure Shen, avoiding Liquid’s stronger grouped fight. Keep the old opening through Yunara, then try the new players. Loki’s 2026 record has no Twisted Fate games. His three Taliyah games were losses.</p>
 <p>${s.line?.goal === 'react' ? 'In this study Cloud9 commits to five champions and their roles after Liquid’s fourth pick. A fixed call has to pass against every possible last. A late call may change after the reveal. The five cannot change.' : 'The opening wheel tests a river fight. In the draft tree’s two-plan test Cloud9 may choose a different finish for each plan. One fixed assignment for each must pass all of Liquid’s remaining fifth picks.'} Any unspent champion on the June patch can be banned. Picks require a role-complete lineup. Empty pools earn no guarantee.</p>
 ${s.page === 5 ? `<p>The decision clock compares the same 15 turns under both deadlines. The percentage of surviving bans measures flexibility. It assigns no value to a ban by itself.</p><div class="rlActions">${plain(ctx, 'rlClockWhy', 'What counts as a pass? ' + chevron)}${plain(ctx, 'rlPattern', 'Second picks on stage ' + chevron)}</div>` : ''}
 <p>Last pick starts a separate exercise at turn 11. Cloud9 locks all five champions and their roles, then can wait until Liquid shows its fifth to choose between two prepared calls. This allows either instruction to have counters, provided no remaining pick stops them both.</p>
 <p>An extra test asks if one identical five can carry both calls. A score measures options under assumptions, never fight results, opponent intent or deception in play.</p></details>
 <details><summary>The two map tests</summary><p><b>River fight</b> takes two initiators and area control. Initiators must outnumber enemy resets, or divers must outnumber frontliners. Count Jax and Ambessa as initiators for both teams.</p>
 <p><b>Side pressure</b> sends one top or mid duelist away. The four must still clear a wave, rotate and have at least one exit per enemy initiation. Permit the same player to clear and then move. Cooldowns, terrain, duels and gold need a live test.</p></details>
 <details><summary>Evidence and dates</summary><p>Announced 2027 rosters as of 18 December UTC. Recorded board from 13 June 2026. Starts through October in the 2026 public window, matched on handle, club, league and role, plus separate 2024–25 choices. These include games played after June. This is a practice problem, with no assumed schedule or historical forecast.</p>
 <p>${refs()}</p><p>Draft input adapted from LoL-Draft and Leaguepedia. Role evidence adapted from ChainCC. See docs/RELAY.md and metis/open/NOTICE.md for protocols and credits.</p></details></div>`
}
export function playerDialog(ctx, s, name) {
  const row = s.data.counts[name]
  const playerList = Object.values(s.data.players).flat()
  return `<div class="rlPaper">
 ${rule('2027 player　 /　 ' + s.data.roles[playerList.indexOf(name) % 5])}
 <h3>${name} <em>in role.</em></h3>
 <p>${row.total} starts in 2026. The stricter column excludes Challengers and CBLOL Promotion (${row.senior} starts left). The older column covers ${row.past} starts in selected 2024–25 competitions. Select a champion for dates.</p>
 <div class="rlCountRow"><b>Champion</b><span>2026</span><span>Stricter</span><span>Older</span></div>
 ${Object.entries(row.champs)
   .sort((a, b) => b[1][0] - a[1][0] || b[1][2] - a[1][2])
   .map(([n, values]) =>
     ctx.button(
       'rlStarts',
       champ(n) + values.map((v) => `<span>${v || '–'}</span>`).join(''),
       'plain rlCountRow',
       name + '|' + n,
     ),
   )
   .join('')}
 <div class="rlActions">${plain(ctx, 'rlPosition', back + 'Both rosters')}</div></div>`
}
export function startsDialog(ctx, d) {
  const list = (entries, current) =>
    entries.length
      ? [...entries]
          .reverse()
          .map(
            (
              g,
            ) => `<div class="rlLine"><div><b>${ctx.esc(g.club)} <i>vs</i> ${ctx.esc(g.vs)}</b><small>${ctx.date(g.day)} · ${ctx.esc(g.league)} · G${g.game}</small></div>
 <div>${current ? (g.won ? 'Win' : 'Loss') : ''}<small>${ctx.esc(g.ref)}</small></div></div>`,
          )
          .join('')
      : '<p>No matching starts in this window.</p>'
  return `<div class="rlPaper">${rule(d.player + '　 /　 ' + title(d.champion))}
 <h3>${d.starts.length} <em>of ${d.total} starts.</em></h3>
 ${caps('2026　 /　 ' + d.senior + ' with stricter filter')}${list(d.starts, true)}
 <h4>Earlier roles</h4>${list(d.earlier, false)}
 <p>Starts are evidence of a prior assignment. Results are shown for the 2026 window only and do not affect the search.</p>
 ${plain(ctx, 'rlPlayer', back + 'All ' + d.player + ' picks', d.player)}</div>`
}
export function nodeDialog(ctx, s, n) {
  const top = [G, K],
    players = n === P ? ['Morgan', 'Josedeodo'] : top.includes(n) ? ['Morgan'] : ['Josedeodo']
  return `<div class="rlPaper">
 ${rule('Evidence　 /　 Liquid')}<h3>${title(n)} <em>in role.</em></h3>
 ${players
   .map((name) => {
     const [now, , old] = s.data.counts[name].champs[n] || [0, 0, 0]
     return `<div class="rlProofRow">${plain(ctx, 'rlStarts', name + next, name + '|' + n)}<span>${now} in 2026</span><span>${old} earlier</span></div>`
   })
   .join('')}
 <p>${n === P ? 'These two independent assignments are the reason to test Poppy in more than one lane.' : 'The two-start gate counts only the current window.'}</p>
 ${plain(ctx, 'rlRoles', 'Change Poppy roles ' + next)}</div>`
}
