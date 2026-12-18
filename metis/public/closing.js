// Rank once at the fourth pick. The following two drafts expose a hit and a miss.
import { portrait } from './map.js'
import { artwork, club, label } from './partners.js'
import { link } from './proof.js'
import {
  testPage,
  testNote,
  testMethod,
  selectedGame,
  gameList,
  filters,
  filterLabel,
  thirdName,
  seatReview,
  pairEvidence,
} from './closing-ledger.js'

const names = {
  model: 'MĒTIS',
  role: 'Recent role',
  comfort: 'Team in role',
  field: 'Recent field',
  team: 'Team picks',
}
const roleName = { top: 'Top', jng: 'Jungle', sup: 'Support', bot: 'Bot', mid: 'Mid' }
const short = (name) =>
  ({
    'CTBC Flying Oyster': 'CFO',
    'Chiefs Esports Club': 'CHF',
    'DetonatioN FocusMe': 'DFM',
    'Fukuoka SoftBank HAWKS gaming': 'SHG',
    'GAM Esports': 'GAM',
    'MGN Vikings Esports': 'MVKE',
    'PSG Talon': 'PSG',
    'RED Canids': 'RED',
    'Team Secret Whales': 'TSW',
    'Vivo Keyd Stars': 'VKS',
    'paiN Gaming': 'PNG',
    'Fluxo W7M': 'FX',
    'Isurus Estral': 'IE',
    Disguised: 'DSG',
    Leviatan: 'LEV',
    'Apex Mission Impossible': 'AMI',
    'BNK FEARX Youth': 'BFX',
    'Blue Otter': 'BO',
    'CCG Esports': 'CCG',
    'Citadel Gaming': 'CTD',
    'Contingent Esports': 'CNT',
    Conviction: 'CVN',
    'Cupid Esports': 'CUP',
    'DN SOOPers Challengers': 'DNS',
    'Dorado Gaming': 'DOR',
    'Dplus Kia Challengers': 'DK',
    'Gen.G Global Academy': 'GEN',
    'HANJIN BRION Challengers': 'BRO',
    'Hanwha Life Esports Challengers': 'HLE',
    'KT Rolster Challengers': 'KT',
    'Kiwoom DRX Challengers': 'DRX',
    'Maryville University': 'MU',
    'Nongshim Esports Academy': 'NS',
    Supernova: 'SN',
    'T1 Esports Academy': 'T1A',
    'University of Mississippi': 'OM',
    'Winthrop University': 'WU',
  })[name] || club(name)
const repeated = (d) => ['LCKC', 'NACL'].includes(d.league)
const readable = (name) =>
  ({ 'Team Liquid': 'Liquid', 'Shopify Rebellion': 'Shopify' })[name] ||
  (name.length > 14 ? short(name) : name)
const range = (n) => Array.from({ length: n }, (_, i) => i)
const digit = (i) => String(i).padStart(2, '0')
const opp = (d) => readable(d.teams[1])
const first = (d) => readable(d.teams[0])
const lost = (d) => d.row.tips.model.filter((n) => d.between?.includes(n))
const dateStamp = (ctx, d) => `${d.league}　/　${ctx.date(d.day)}　/　G${d.game}`
const steps = [17, 19, 20]
const isTrial = (d) => d.league !== 'LCS'
const comparePair = (d) => {
  const [one, two] = d.row.tips.model
  if (d.answer && d.rank && d.rank > 2) return [two, d.answer]
  return [one, two]
}
const picks = (d) => [
  [...d.row.first, ...(d.between || [])],
  [...d.row.second, ...(d.answer ? [d.answer] : [])],
]
function mast({ button, icon, date }, d) {
  return `<div class="fcMast">
 <a href="#wave">${icon('back', 15)} Match study</a>
 <div class="fcFixture" title="${d.teams.join(' vs ')}">${first(d)} <em>vs</em> ${opp(d)}</div>
 <span>${d.league}　/　${date(d.day)}　/　G${d.game}　/　${d.row.patch}</span>
 ${button('fcMenu', 'Change draft ' + icon('down', 15), 'plain')}
 <a class="fcTestLink" href="${repeated(d) ? '#read/retest' : '#read/test'}">${repeated(d) ? '745-game repeat' : 'Test results'} ${icon('arrow', 15)}</a>
 </div>`
}
function board({ icon, button }, d) {
  const order = [
    [7, 10, 11, 18, 19],
    [8, 9, 12, 17, 20],
  ]
  const lines = picks(d).map(
    (list, j) => `<div class="fcSquad">
   <div class="fcClub" title="${d.teams[j]}"><strong>${short(d.teams[j])}</strong><span>${j ? 'Last' : 'First'} pick</span></div>
   ${range(5)
     .map((i) => {
       const name = list[i],
         turn = order[j][i]
       return `<div class="fcSlot ${!name ? 'vacant' : turn === steps[d.stage] || (d.stage === 1 && turn === 18) ? 'current' : ''}" title="Turn ${turn} · ${name || 'Pending'}">
     ${name ? portrait(name) : `<i>${turn}</i>`}<span>${name || 'Open'}</span></div>`
     })
     .join('')}
 </div>`,
  )
  return `<div class="fcBoard">${lines.join('')}</div>`
}
function facts(ctx, d) {
  const { button, icon } = ctx
  return `<div class="fcFoot">
 ${button('fcBoard', icon('book', 16) + ' Draft order · ' + d.row.locked.length + ' locked', 'plain')}
 ${d.options ? '' : button('fcModel', 'Why these two?', 'plain')}
 ${d.roleCheck?.lists ? button('fcGate', 'Test a roster veto', 'plain') : ''}
 ${d.film ? link(d.film, 'Watch this turn') : ''}
 ${d.stage > 0 ? button('fcRewind', icon('reset', 15) + ' Replay', 'plain') : ''}
 ${d.options ? '' : button('fcSave', 'Save notes', 'plain')}
 ${d.league === 'LCS' ? '<span>Retrospective · Cloud9</span>' : repeated(d) ? '<span>Retrospective · 2026</span>' : '<span>Held-out league · 2025</span>'}
 ${d.options ? '' : button('fcBlind', 'Try a blind draft ' + icon('arrow', 15), 'textlink')}
 </div>`
}
function checkFlag(d, local) {
  const check = d.roleCheck?.reasons.find((r) => r.name === local.name)
  if (check?.reason === 'visible-pick-unsupported') return 'Check first four'
  if (check?.reason.includes('collision')) return 'Role conflict'
  if (d.roleCheck?.lists && local.starts < 2) return 'Needs 2 picks'
  return 'Check role'
}
function checkNote(d, local) {
  const gap = d.roleCheck?.reasons.find((r) => r.name === local.name)
  if (!gap) return 'No supported five'
  const names = gap.champions.join(', ')
  if (gap.reason === 'visible-pick-unsupported') return 'Gap in the four · ' + names
  if (gap.reason.includes('collision')) return names + ' share ' + gap.roles.join(' / ')
  if (d.roleCheck.lists && local.starts < 2) return 'Below two team picks'
  return 'No eligible role'
}
const policyNames = {
  model: 'Keep both',
  complete: 'Check all five',
  individual: 'Check fifth only',
}
const rosterRule =
  'Each player needs a prior start in role. Picks four and five also need two earlier team picks.'
function gate({ button, date, icon }, d) {
  const { lists, ranks, reasons, gaps } = d.roleCheck
  const study = d.vetoStudy
  const before = lists.model.includes(d.answer)
  const after = lists.complete.includes(d.answer)
  const headline =
    study && before !== after ? d.answer + (after ? ' moves in.' : ' drops out.') : 'Which names survive?'
  const intro = [
    ...new Set(
      d.local
        .filter((p) => !p.roles.length)
        .map(
          (p) =>
            checkNote(d, p) + (reasons.some((r) => r.reason.startsWith('visible')) ? '' : ' · ' + p.name),
        ),
    ),
  ].join('. ')
  const lines = Object.entries(lists)
    .map(([key, pair]) => {
      const cells = [0, 1]
        .map((i) => {
          const name = pair[i]
          if (!name) return '<span class="fcVacant">No name</span>'
          return `<span class="${name === d.answer ? 'fcRight' : d.between?.includes(name) ? 'fcStolen' : ''}"><i>#${ranks[name]}</i>${label(name)}</span>`
        })
        .join('')
      return `<div><strong>${policyNames[key]}</strong>${cells}${study ? `<small>${pair.includes(d.answer) ? 'Hit' : 'Miss'}</small>` : ''}</div>`
    })
    .join('')
  let review = ''
  if (study) {
    const seat = d.teams[0] === 'Cloud9' ? 'Opponents closing' : 'Cloud9 closing'
    const switches = study.changes.map((c) => {
      const text = `${short(c.team)} · ${date(c.day)} · G${c.game}`
      return c.key === d.key
        ? `<span aria-current="true">${text}</span>`
        : button('fcOpen', text + ' ' + icon('arrow', 13), 'plain', c.key)
    })
    const group = (gain) => study.changes.map((c, i) => (c.gain === gain ? switches[i] : '')).join('')
    review = `<div class="fcGateReview"><div class="fcTiny">${seat}　/　${study.n} drafts　/　Exploratory</div>
    <h3>${study.completeAdded} gained, ${study.completeLost} lost.</h3>
    <p>Requiring all five leaves ${study.n - study.completeBoards} drafts without a single name. Checking only the fifth adds ${study.individualAdded} hits and loses ${study.individualLost}. An empty list scores a miss.</p>
    <div class="fcGateScore">${Object.entries(policyNames)
      .map(([key, title]) => `<div>${title}<span><b>${study[key]}</b> / ${study.n}</span>hits</div>`)
      .join('')}</div>
    <p>Keep the warning. Check the player before dropping a name. These filters were tried after the results were known.</p>
    <div class="fcTiny">Where the full check changed the call’s result</div>
    <div class="fcGateSwings"><b>Gained</b><div>${group(true)}</div><b>Lost</b><div>${group(false)}</div></div>
    </div>`
  }
  return `<div class="fcNotes fcGate">
  <div class="fcTiny">${opp(d)}　/　Frozen at turn 17　/　${study ? 'Last pick · ' + d.answer : 'Before the final pair'}</div>
  <h3>${headline}</h3>
  <p>${gaps.length ? 'The four already shown fail the check. ' + gaps.map((g) => g.name + ' · ' + g.team + ' prior team pick' + (g.team === 1 ? '' : 's') + (g.team && !g.player ? ', no start from this lineup' : '')).join('. ') + '.' : intro ? intro + '.' : 'Both names fit the projected five.'} ${d.between ? 'Struck through if taken by ' + first(d) + '.' : 'The order stays fixed.'}</p>
  <div class="fcGateList">${lines}</div>
  <p>${rosterRule} Checking only the fifth ignores conflicts with the visible four.</p>
  ${review || '<p>Reveal the last pick to compare all three rules across these drafts.</p>'}
  <div class="fcButtons">${button('fcModel', 'Earlier evidence', 'plain')}${button('fcCompare', 'Compare ranks', 'plain')}${button('close', 'Back to draft', 'plain')}</div></div>`
}
function face(ctx, d, c, i) {
  const local = d.local.find((x) => x.name === c)
  const taken = d.between?.includes(c)
  const [team] = d.row.evidence[c]
  const [pos] = local?.roles || []
  const picks = team + ' ' + short(d.teams[1]) + ' pick' + (team === 1 ? '' : 's')
  const starts = pos
    ? pos.player +
      ' · ' +
      pos.starts +
      ' ' +
      pos.role.toLowerCase() +
      ' start' +
      (pos.starts === 1 ? '' : 's')
    : picks
  const flag = taken ? 'Taken by ' + short(d.teams[0]) : local && !pos ? checkFlag(d, local) : ''
  return `<button class="plain fcPanel p${i} ${taken ? 'fcTaken' : ''}" data-do="fcModel" data-val="${ctx.esc(c)}">
   ${artwork(c, 'fcArt')}
   <span class="fcRank"><i>${digit(i + 1)}</i> ${flag ? `<strong>${flag}</strong>` : ''}</span>
   ${taken ? '<span class="fcStrike" aria-hidden="true"><i></i><i></i></span>' : ''}
   <span class="fcCaption"><strong class="${c.length > 10 ? 'long' : ''}">${c}</strong><span>${starts}</span></span>
 </button>`
}
function reveal(ctx, d) {
  const { button, icon } = ctx
  const list = d.row.tips.model
  return `<div class="fcRevealed">
  ${artwork(d.answer, 'fcArt')}
  <div class="fcActual"><span class="fcTiny">${portrait(d.answer)} ${opp(d)}　/　Turn 20</span>
   <h2 class="${d.answer.length > 9 ? 'long' : ''}">${d.answer}</h2></div>
  <div class="fcOriginal">
   <span>MĒTIS　/　17</span>
   ${list.map((name, i) => `<div class="${name === d.answer ? 'yes' : d.between.includes(name) ? 'gone' : ''}"><i>${digit(i + 1)}</i>${label(name)}<small>${name === d.answer ? 'Hit' : d.between.includes(name) ? short(d.teams[0]) + ' pick' : 'Miss'}</small></div>`).join('')}
   ${button('fcMethods', 'All five calls ' + icon('arrow', 14), 'plain')}
  </div>
 </div>`
}
function declared(d, mine) {
  if (!mine.length) return ''
  return `<div class="fcMine"><b>${d.stage === 2 ? 'Your ' + (mine.includes(d.answer) ? 'hit' : 'miss') : 'You'}</b>${mine.map((n) => `<span class="${d.between?.includes(n) ? 'taken' : ''}">${n}</span>`).join('<i> / </i>')}</div>`
}
function paper(ctx, d, mine) {
  const { button, icon } = ctx
  const current = d.stage
  const [a, b] = d.row.tips.model
  const [them, us] = [opp(d), first(d)]
  const short = lost(d)
  const taken = short[0]
  const left = a === taken ? b : a
  const won = d.answer && [a, b].includes(d.answer)
  const caught = Object.keys(names).filter((k) => k !== 'model' && d.row.tips[k].includes(d.answer))
  const partner = d.row.second[3]
  let title, description, action, aside, over
  const go = (label, key = 'fcAdvance', value = '') =>
    button(key, label + icon('arrow', 18), 'primary', value)
  if (!current) {
    over = 'Model　/　Turn 17　/　' + roleName[d.row.role] + ' inferred'
    title = 'Two <em>names.</em>'
    description = `${them} just locked <strong>${partner}</strong>. Before ${us}’s final two picks, MĒTIS calls ${them}’s last.`
    action = go('Reveal ' + us + '’s picks')
    aside = button('fcMethods', 'Compare all five calls', 'plain')
  } else if (current === 1) {
    over = 'Turn 19　/　' + (taken ? 'No replacements' : 'Both still open')
    title = short.length === 2 ? 'Both <em>gone.</em>' : taken ? 'One <em>gone.</em>' : 'Both <em>open.</em>'
    const picked = `${us} took <strong>${d.between.join(' and ')}</strong>. `
    const risky = d.local.find((v) => v.name === left && !v.roles.length)
    description =
      picked +
      (short.length === 2
        ? 'Neither name can hit. The call stays fixed.'
        : taken
          ? risky
            ? `${left} remains. ${checkNote(d, risky)}.`
            : `Only <strong>${left}</strong> remains on our list. Will ${them} lock it?`
          : `Neither name was taken. Which one fits ${them}’s last slot?`)
    if (d.featured && risky && short.length === 1 && risky.starts < 2)
      description = picked + `${them} had just ${risky.starts} earlier ${left} pick. Who else fits?`
    action = go('Reveal ' + them + '’s last pick')
    aside = d.featured
      ? `<a href="#last">Call it yourself ${icon('arrow', 16)}</a>`
      : button('fcCompare', 'Challenge the ranking', 'plain')
  } else {
    over = `Turn 20　/　${d.rank ? 'Rank ' + d.rank + ' of ' + d.row.candidates : 'Outside history'}`
    title = won ? (a === d.answer ? 'First <em>name.</em>' : 'Second <em>name.</em>') : 'We <em>missed.</em>'
    const result = won
      ? caught.length
        ? `${caught.length} of four simpler rules also had ${d.answer}.`
        : 'All four simpler rules missed.'
      : caught.length === 1
        ? 'Only the ' + names[caught[0]].toLowerCase() + ' rule caught it.'
        : caught.length
          ? `${caught.length} of four simpler rules caught it.`
          : 'All four simpler rules missed too.'
    description = `${them} closed with <strong>${d.answer}</strong>. ${result}`
    if (won && short.length)
      description = `${us} took ${taken}. ${them} locked <strong>${d.answer}</strong>. ${result}`
    if (d.featured && caught.length === 1 && caught[0] === 'comfort')
      description = `${them} locked <strong>${d.answer}</strong>. Only the rule that favored ${them}’s previous top picks caught it.`
    action = d.next
      ? go('Next draft · Game ' + (d.game + 1), 'fcOpen', d.next)
      : d.featured
        ? `<a class="primary" href="#last">Trace the pairing ${icon('arrow', 18)}</a>`
        : go('Another draft', 'fcMenu')
    aside = button(
      'fcCompare',
      !won && d.rank ? 'Why was ' + d.answer + ' ranked #' + d.rank + '?' : 'Inspect the ranking',
      'plain',
    )
  }
  return `<div class="fcPaper">
 <div class="fcTiny">${over}</div>
 <h1>${title}</h1><p>${description}</p>
 ${declared(d, mine)}
 <div class="fcActions">${action}${aside}</div>
 </div>`
}
function page(ctx, d, mine) {
  return `<article class="fcDesk stage${d.stage}">${mast(ctx, d)}
 <div class="fcStage"><div class="fcDuo">
 ${d.stage === 2 ? reveal(ctx, d) : d.row.tips.model.map((n, i) => face(ctx, d, n, i)).join('')}
 </div>${paper(ctx, d, mine)}</div>
 ${board(ctx, d)}${facts(ctx, d)}${tail(ctx)}</article>`
}
const tail = ({ button }) =>
  `<footer><span>MĒTIS　 /　 The last word</span>${button('about', 'Sources & assumptions　↗', 'plain')}</footer>`

// The draft chart shows the archived sequence only as far as the visible step.
function record(ctx, d) {
  const turns = 'FSFSFSFSSFFSSFSFSFFS'
  const chosen = new Set([6, 7, 8, 9, 10, 11, 16, 17, 18, 19])
  const acts = picks(d).map((a) => a.slice())
  const bans = d.row.bans.map((a) => a.slice())
  const lines = Array.from(turns, (s, i) => {
    const seat = s === 'S' ? 1 : 0,
      action = chosen.has(i)
    const name = (action ? acts : bans)[seat].shift()
    return `<div class="fcTurn ${action ? 'pick' : ''}"><span>${digit(i + 1)}　${short(d.teams[seat])}</span><span>${action ? 'Pick' : 'Ban'}</span>${name ? label(name) : '<i>Pending</i>'}</div>`
  })
  return `<p class="fcTiny">${dateStamp(ctx, d)}　/　${d.row.patch}</p>
 <div class="fcOrder"><section>${lines.slice(0, 12).join('')}</section>
 <section>${lines.slice(12).join('')}<h3>Prior games · ${d.row.locked.length} locked</h3>
 <div class="fcLocks">${d.row.locked.map(label).join('') || 'Series opening'}</div></section></div>
 <p>Both teams lose each earlier pick for the rest of the series. Bans expire after one game. The timeline follows selection order, independently of map side.</p>`
}
function methods(ctx, d, live = false) {
  const { button, icon } = ctx
  return `<div class="fcNotes">
 <p>Five rules get the same ${d.row.candidates} names on turn 17. Each keeps its two suggestions even if ${first(d)} take one or both.</p>
 <div class="fcMethods">${Object.entries(names)
   .map(([m, n]) => {
     const call = d.row.tips[m]
     return `<div><b>${n}</b>${call.map((c) => `<span class="${d.answer === c ? 'correct' : d.between?.includes(c) ? 'gone' : ''}">${label(c)}</span>`).join('')}<small>${d.answer ? (call.includes(d.answer) ? 'Hit' : 'Miss') : ''}</small></div>`
   })
   .join('')}</div>
 ${d.between?.length ? `<p>Struck through · taken by ${first(d)}.</p>` : ''}
 <p>MĒTIS weights 60 features including prior player roles, matchups and ban history. Recent role uses 42-day pick counts in the role inferred from the four locked champions. Team in role uses the team’s own starts there this year. Recent field and Team picks ignore the role.</p>
 <div class="fcButtons">${button('fcCompare', 'Compare two ranks ' + icon('arrow', 15), 'primary')}${button('fcModel', 'Check earlier picks', 'plain')}${live ? '' : repeated(d) ? '<a href="#read/retest">All 745 games</a>' : '<a href="#read/test">All 435 games</a>'}</div>
 </div>`
}
function model(ctx, d, live) {
  const { button, icon, date } = ctx
  const n = d.row
  const last = n.second.at(-1)
  const local = d.local.length
    ? `<div class="fcSupport">${d.local
        .map((p) => {
          const roles = p.roles.map(
            (r) => `${r.player || 'Unassigned'} · ${r.role} · ${r.starts} start${r.starts === 1 ? '' : 's'}`,
          )
          return `<div>${label(p.name)}<div>${roles.join(' / ') || checkNote(d, p)}<small>${p.starts} team pick${p.starts === 1 ? '' : 's'}${d.between?.includes(p.name) ? ' · taken by ' + first(d) : ''}</small></div></div>`
        })
        .join('')}</div>
 <p>${live ? 'Your roster rules apply.' : rosterRule} The check requires five distinct roles and leaves the ranking intact.</p>
 ${live ? '' : `<div class="fcButtons">${button('fcGate', 'Test a roster veto ' + icon('arrow', 14), 'plain')}</div>`}`
    : ''
  return `<div class="fcNotes">
 <div class="fcTiny">Turn 17　/　${n.candidates} candidates　/　${roleName[n.role]} inferred</div>
 <h3>With ${last} locked.</h3>
 <p>MĒTIS tests the 120 ways to assign four champions to five roles. Earlier role and pick orders give each assignment a different weight. The ranking also uses player history, bans and earlier pairings.</p>
 ${local}
 ${repeated(d) ? `<p>${d.redFirst ? 'Red' : 'Blue'} picked first. The public draft display agrees.${d.seat === 'disputed' ? ' The separate schedule field disagrees on this game.' : d.seat === 'blank' ? ' The separate schedule field was blank.' : ''} See docs/CHALLENGE_ORDER.md.</p>` : ''}
 <div class="tablewrap"><table class="fcEvidence"><thead><tr><th>Champion</th><th>Team</th><th>Field</th><th>With ${last}</th><th>Abroad</th><th>Last</th></tr></thead>
 <tbody>${[...new Set(Object.keys(names).flatMap((k) => n.tips[k]))]
   .map(
     (c) =>
       `<tr class="${n.tips.model.includes(c) ? 'lead' : ''}"><td>${label(c)}</td>${n.evidence[c].map((u) => `<td>${u}</td>`).join('')}</tr>`,
   )
   .join('')}</tbody></table></div>
 <p>Team picks and pairings with ${last} this year. Field picks over 42 days. Abroad counts distinct teams in other leagues that paired them within 56 days. Last counts all earlier final picks in this archive. These are inputs. See the score comparison for their joint effect.</p>
 <p>Earlier series only${d.history ? ' · ' + d.history.toLocaleString('en-US') + ' games' : ''}. Evidence stops ${date(n.cutoff)} UTC. A whole prior series waits six hours after its last map timestamp. Weights frozen ${date(n.version)}.</p>
 <div class="fcButtons">${button('fcCompare', 'Compare two ranks ' + icon('arrow', 15), 'primary')}${button('fcMethods', 'All five calls', 'plain')}</div>
 </div>`
}
const fmt = (v) => (v < 0 ? '−' : v === 0 ? '' : '+') + Math.abs(v).toFixed(3)
function compare(ctx, d, c) {
  const { button, esc } = ctx
  const select = (name, id, avoid) =>
    `<label>${portrait(name)}<select class="fcSelect" id="fcPick${id}" aria-label="Champion ${id}">${[
      ...c.order,
    ]
      .sort()
      .map(
        (v) => `<option${v === name ? ' selected' : ''}${v === avoid ? ' disabled' : ''}>${esc(v)}</option>`,
      )
      .join('')}</select></label>`
  const max = Math.max(...c.factors.map((f) => Math.abs(f.value)), 0.0001)
  const line = (f) => `<div class="fcFactor"><b>${f.label}</b><div>
  <i class="${f.value < 0 ? 'right' : ''}" style="width:${(Math.abs(f.value) / max) * 50}%"></i></div><span>${fmt(f.value)}</span></div>`
  return `<div class="fcNotes">
 <div class="fcTiny">Turn 17　 /　 ${d.row.candidates} candidates</div>
 <div class="fcCompare">
  <div>${select(c.a, 'A', c.b)}<b>Rank ${c.rankA}</b></div>
  ${button('fcSwap', ctx.icon('swap', 21) + '<span class="srOnly">Swap champions</span>', 'plain')}
  <div>${select(c.b, 'B', c.a)}<b>Rank ${c.rankB}</b></div>
 </div>
 <div class="fcScales"><span>← ${c.a}</span><span>${c.b} →</span></div>
 <div class="fcFactors">${c.factors.map(line).join('')}</div>
 <div class="fcDiff"><b>${c.gap ? (c.gap > 0 ? c.a : c.b) + ' ranked higher' : 'Tied before the name rule'}</b><span>Score gap　${fmt(c.gap)}</span></div>
 <p>Gold pulls toward ${c.a}. Blue pulls toward ${c.b}. These six groups sum the differences across all 60 weighted inputs. The scale is a model score, with the longest bar set by this pair. Rounding may affect the sum.</p>
 <p>Historical ranking only. This measures neither the strength of the draft nor the effect of changing a pick.</p>
 <div class="fcButtons">${button('fcModel', 'Check earlier picks', 'textlink')}${button('fcMethods', 'All five calls', 'plain')}</div>
 </div>`
}
function note(ctx, d, mine) {
  const n = d.row
  return [
    'MĒTIS   /   THE LAST WORD',
    d.teams.join(' vs ') + ' · ' + dateStamp(ctx, d) + ' · patch ' + n.patch,
    isTrial(d) ? 'Retrospective league holdout' : 'Cloud9 retrospective rehearsal',
    'Observed through turn ' + steps[d.stage],
    ...picks(d).map((p, i) => d.teams[i] + ' · ' + p.join(' / ')),
    ...n.bans.map((p, i) => d.teams[i] + ' bans · ' + p.join(' / ')),
    'Prior locks · ' + (n.locked.join(', ') || 'None'),
    '',
    'Frozen at turn 17 · inferred ' + roleName[n.role] + ' · ' + n.candidates + ' candidates',
    ...Object.entries(names).map(([k, label]) => label + ' · ' + n.tips[k].join(' / ')),
    ...d.local.map(
      (v) =>
        v.name +
        ' · ' +
        (v.roles.map((r) => [r.player, r.role, r.starts + ' starts'].join(' ')).join(', ') ||
          checkNote(d, v)),
    ),
    ...(d.roleCheck?.lists
      ? [
          'Exploratory filter at 17 · ' + rosterRule,
          ...['complete', 'individual'].map(
            (k) => policyNames[k] + ' · ' + (d.roleCheck.lists[k].join(' / ') || 'No name'),
          ),
          ...(d.vetoStudy
            ? [
                Object.entries(policyNames)
                  .map(([k, s]) => s + ' ' + d.vetoStudy[k] + '/' + d.vetoStudy.n)
                  .join(' · ') + ' · exploratory hits in this seat, docs/CLOSING_VETO.md',
              ]
            : []),
        ]
      : []),
    mine.length ? 'My call · ' + mine.join(' / ') : null,
    d.between ? 'Taken at 18–19 · ' + d.between.join(' / ') : null,
    d.answer
      ? 'Recorded ending · ' +
        d.answer +
        ' · ' +
        (n.tips.model.includes(d.answer) ? 'Hit' : 'Miss') +
        ' · ' +
        (d.rank ? 'rank ' + d.rank : 'outside pool')
      : null,
    '',
    'Do not replace a name taken at 18 or 19. Check every other credible reply before practice.',
    'History before ' + n.cutoff + ' UTC · weights ' + n.version,
    'No outcome estimate. Sources and limits in docs/' +
      (repeated(d) ? 'CHALLENGE' : 'CLOSING') +
      '.md and metis/open/NOTICE.md.',
    d.film || null,
    'Replay · #read/' + d.key,
  ]
    .filter((t) => t !== null)
    .join('\n')
}

function picker(ctx, cases, blind) {
  const { button, icon, date } = ctx
  return `<div class="fcChoose">
 <div class="fcButtons">${button('fcMenu', 'See the forecast', !blind ? 'active' : '')}${button('fcBlind', 'Call it blind', blind ? 'active' : '')}</div>
 <p>${blind ? 'Name one or two champions before seeing any suggestions.' : 'Open any ranked game at turn 17.'} Cloud9 games use the 2026 rehearsal. LCP and LTA South use the 2025 trial. LCK CL and NACL use the 2026 replication.</p>
 <input type="search" class="fcSearch" id="fcFind" placeholder="Find a team, league or date" aria-label="Find a draft">
 <div class="fcCaseList">${cases
   .map(
     (
       r,
     ) => `<button class="plain" data-do="${blind ? 'fcChooseBlind' : 'fcOpen'}" data-val="${r.key}" data-lookup="${r.day} ${r.teams.map(short).join(' ')}">
 <span>${r.league}　/　${date(r.day)}</span><b>${r.teams[0]} <em>vs</em> ${r.teams[1]}</b><span>G${r.game} ${icon('arrow', 15)}</span></button>`,
   )
   .join('')}
 </div><p class="fcNone" hidden>No matching draft.</p></div>`
}
function challenge(ctx, d, mine) {
  const { button, icon } = ctx
  return `<article class="fcDesk fcChoose">${mast(ctx, d)}
 <div class="fcBlind">
 <div class="fcSecret">
 ${artwork(d.row.second.at(-1))}
 <div class="fcTiny">${opp(d)}　/　${d.row.second.at(-1)} locked</div>
 <h1>Your <em>call.</em></h1>
 <p>Who will ${opp(d)} pick last? Name one or two champions before ${first(d)} pick twice.</p>
 </div>
 <div class="fcGuess"><div>
 <input id="fcChampion" type="search" class="fcSearch" placeholder="Find a champion" aria-label="Find a champion">
 ${button('fcBoard', 'Bans & locks ' + icon('book', 15), 'plain')}
 </div>
 <div class="fcCandidateList">${d.options.map((c) => `<button class="plain" aria-pressed="${mine.includes(c)}" data-do="fcAdd" data-val="${ctx.esc(c)}" ${mine.length >= 2 && !mine.includes(c) ? 'disabled' : ''}>${label(c)}</button>`).join('')}</div>
 <p class="fcNone" hidden>No match in the model’s observed pool.</p>
 <div class="fcConfirm"><div aria-live="polite">${mine.length ? mine.map((n) => button('fcAdd', label(n) + icon('close', 13), 'plain', n)).join('') : 'Pick up to two'}</div>
 <button class="primary" data-do="fcLock" ${mine.length ? '' : 'disabled'}>Lock my call ${icon('arrow', 15)}</button></div>
 </div>
 </div>
 ${board(ctx, d)}${facts(ctx, d)}
 <p>Both lists use the same ${d.options.length} champions with earlier recorded picks. The actual reply can fall outside that history. Keep both names if one is taken. This is a private practice call.</p>
 ${tail(ctx)}</article>`
}
function workshop(ctx, d) {
  const { button, icon } = ctx
  const list = d.row.tips.model
  return `<div class="fcNotes"><div class="fcTiny">${opp(d)}　/　Model at turn 17　/　${roleName[d.row.role]} inferred</div>
 <div class="fcWorkshop">${list.map((name, i) => face(ctx, d, name, i)).join('')}</div>
 <p>${d.between.length ? 'The ranking stays fixed at 17. The intervening picks were ' + d.between.join(' and ') + '.' : 'Test these names before committing to your pair.'} ${d.expired} of ${d.game - 1} earlier games have ban order. Previous picks stay locked.</p>
 <p>Role support uses your current settings. A change to a player pool leaves the ranking intact. This draft is a rehearsal with no recorded grade.</p>
 <div class="fcButtons">${button('fcCompare', 'Challenge the ranking ' + icon('arrow', 16), 'primary')}${button('fcModel', 'Check earlier picks', 'plain')}${button('close', 'Back to draft', 'plain')}</div></div>`
}
function search(input) {
  const root = input.closest('.fcChoose')
  const q = (s) => s.toLowerCase().replace(/[^a-z\d]/g, '')
  const terms = input.value.trim().split(/\s+/).map(q)
  const choices = [...root.querySelectorAll('.fcCandidateList button,.fcCaseList button')]
  for (const x of choices) {
    const name = q(x.textContent + ' ' + (x.dataset.lookup || ''))
    x.hidden = terms.some((term) => !name.includes(term))
  }
  root.querySelector('.fcNone').hidden = choices.some((x) => !x.hidden)
  root.querySelector('.fcCandidateList,.fcCaseList').scrollTop = 0
}
const locationKey = () => location.hash.split('/').slice(1).join('/')
export function readDesk({ ctx, api, active, render, show, close, fail, save, focus, working }) {
  const studies = new Map(),
    isStudy = (key) => key === 'test' || key === 'retest'
  let d,
    ledger,
    menu,
    live,
    compareData,
    requestId = 0,
    workingId = 0,
    compareId = 0
  let at,
    problem = '',
    mine = [],
    filter = 'all',
    current = ''
  const route = (key = '', blind = false) => 'read' + (blind ? '/call' : '') + (key ? '/' + key : '')
  const wide = (title, content) => show(title, content, true)
  const paint = (top = true) => {
    close()
    if (!active()) return
    render()
    if (top) {
      window.scrollTo(0, 0)
      focus('h1')
    }
  }
  async function load(key, stage = 0, manual = false) {
    const id = ++requestId
    const origin = at
    const root = document.querySelector('#main')
    root.setAttribute('aria-busy', 'true')
    try {
      const result = isStudy(key)
        ? studies.get(key) || (await api('closing', { mode: key === 'test' ? 'ledger' : 'retest' }))
        : await api('closing', { mode: manual ? 'call' : 'draft', ...(key ? { key } : {}), stage })
      if (id !== requestId || origin !== at) return
      if (isStudy(key)) {
        studies.set(key, result)
        ledger = result
      } else d = result
      problem = ''
      if (active() && origin === locationKey()) paint()
    } catch (e) {
      if (id === requestId) {
        problem = e.message
        if (active() && origin === locationKey()) {
          if (d) fail(e)
          else paint()
        }
      }
    } finally {
      if (id === requestId) root.removeAttribute('aria-busy')
    }
  }
  const restart = () => {
    problem = ''
    mine = []
    d = null
    if (isStudy(at)) {
      if (ledger !== studies.get(at)) {
        current = ''
        filter = 'all'
      }
      ledger = studies.get(at)
    }
    const manual = at.startsWith('call/')
    load(manual ? at.slice(5) : at, 0, manual)
  }
  function view() {
    const key = locationKey()
    if (key !== at) {
      at = key
      restart()
    }
    if (problem && !d)
      return `<p class="load">${ctx.esc(problem)}　${ctx.button('fcRetry', 'Retry')}　<a href="#read">Return to the study</a></p>`
    if (isStudy(key) && ledger) return testPage(ctx, ledger, filter, current) + tail(ctx)
    if (!d) return '<p class="load">Reconstructing turn 17…</p>'
    return d.options ? challenge(ctx, d, mine) : page(ctx, d, mine)
  }
  function open(key, blind = false) {
    close()
    const dest = route(key, blind)
    if (dest === location.hash.slice(1)) {
      restart()
      render()
    } else location.hash = dest
  }
  async function work() {
    const { config, data, history } = working()
    const request = { config, previous: history.slice(0, data.games.length - 1) }
    const id = ++workingId
    live = null
    show('The last pick', '<p class="load">Checking earlier drafts up to turn 17…</p>')
    const root = document.querySelector('dialog')
    const loading = root.firstElementChild
    try {
      const result = await api('anticipate', request)
      if (id !== workingId || !root.open || root.firstElementChild !== loading || data !== working().data)
        return
      live = {
        data,
        request,
        d: {
          ...result,
          teams: result.row.teams,
          game: data.games.length,
          local: result.closing,
          between: data.games.at(-1).slice(17, 19),
        },
      }
      wide('The last pick', workshop(ctx, live.d))
    } catch (e) {
      if (id === workingId && root.open && root.firstElementChild === loading)
        show('The last pick', `<p>${ctx.esc(e.message)}</p>${ctx.button('close', 'Back to draft')}`)
    }
  }
  async function comparison(row, pair, fromSeries) {
    const [a, b] = pair,
      id = ++compareId
    const dialog = document.querySelector('dialog'),
      origin = dialog.firstElementChild,
      wasOpen = dialog.open
    const response = fromSeries
      ? await api('anticipate', { ...live.request, compare: [a, b] })
      : await api('closing', { mode: 'comparison', key: row.key, a, b })
    if (id !== compareId || (wasOpen && (!dialog.open || dialog.firstElementChild !== origin))) return
    if (fromSeries ? location.hash !== '#series' || working().data !== live?.data : !active() || d !== row)
      return
    compareData = response
    wide('Why this order?', compare(ctx, row, response))
  }
  function moveTo(ref, select = false) {
    const offsets = [...document.querySelectorAll('.fcScroll')].map((x) => x.scrollLeft)
    current = ref
    render()
    const node = document.querySelector('.fcMark[aria-pressed=true]')
    document.querySelectorAll('.fcScroll').forEach((x, i) => {
      x.scrollLeft = offsets[i] || 0
    })
    if (!node) return
    const frame = node.closest('.fcScroll')
    const box = node.getBoundingClientRect()
    const visible = frame.getBoundingClientRect()
    if (box.right > visible.right - 4 || box.left < visible.left + 26) {
      frame.scrollLeft += box.left - (visible.left + visible.width / 2)
    }
    if (select) node.focus({ preventScroll: true })
  }
  async function act(key, value) {
    const inSeries = location.hash === '#series'
    if (!inSeries && document.getElementById('main').getAttribute('aria-busy') === 'true') return
    if (key === 'fcWork' && inSeries) return work()
    if (inSeries && (!live || working().data !== live.data)) return
    const row = inSeries ? live.d : d
    switch (key) {
      case 'fcRetry':
        return restart()
      case 'fcOpen':
        return open(value)
      case 'fcChooseBlind':
        return open(value, true)
      case 'fcMenu':
      case 'fcBlind': {
        const before = locationKey()
        menu ??= (await api('closing', { mode: 'menu' })).cases
        if (active() && before === locationKey()) wide('Choose a draft', picker(ctx, menu, key === 'fcBlind'))
        return
      }
      case 'fcAdd': {
        if (!d.options.includes(value)) return
        if (mine.includes(value)) mine = mine.filter((x) => x !== value)
        else if (mine.length < 2) mine.push(value)
        const input = document.querySelector('#fcChampion'),
          term = input.value
        const pos = document.querySelector('.fcCandidateList').scrollTop
        render()
        const restored = document.querySelector('#fcChampion')
        restored.value = term
        search(restored)
        document.querySelector('.fcCandidateList').scrollTop = pos
        return
      }
      case 'fcLock':
        if (d?.options && mine.length) return load(d.key)
        return
      case 'fcRewind':
        return load(d.key)
      case 'fcAdvance':
        if (d && d.stage < 2) return load(d.key, d.stage + 1)
        return
      case 'fcBoard':
        return wide('The draft so far', record(ctx, row))
      case 'fcGate':
        if (row.roleCheck?.lists) return wide('Roster veto', gate(ctx, row))
        return
      case 'fcModel':
        return wide('Earlier evidence', model(ctx, row, inSeries))
      case 'fcMethods':
        return wide('Five shortlists', methods(ctx, row, inSeries))
      case 'fcCompare':
        return comparison(row, comparePair(row), inSeries)
      case 'fcPickA':
        return comparison(row, [value, compareData.b], inSeries)
      case 'fcPickB':
        return comparison(row, [compareData.a, value], inSeries)
      case 'fcSwap':
        return comparison(row, [compareData.b, compareData.a], inSeries)
      case 'fcSave':
        return save('metis-turn17-' + d.key + '.txt', note(ctx, d, mine))
      case 'fcTestNote':
        return save('metis-' + ledger.ledger.length + '.txt', testNote(ledger))
      case 'fcTestMethod':
        return wide('What counted?', testMethod(ctx, ledger))
      case 'fcThird':
        return wide('Prepare a reserve', thirdName(ctx, ledger))
      case 'fcSeats':
        return wide('First pick', seatReview(ctx, ledger))
      case 'fcPairs':
        return wide('Before the series', pairEvidence(ctx, ledger, value))
      case 'fcFilter':
        close()
        if (!filters[value]) return
        filter = value
        moveTo('')
        return
      case 'fcBrowse':
        return wide(filterLabel(ledger, filter), gameList(ctx, ledger, filter))
      case 'fcStep':
        moveTo(selectedGame(ledger, filter, current, Number(value)).ref)
        return
      case 'fcSpot':
        if (
          document.querySelector('.fcMark[data-val="' + CSS.escape(value) + '"]')?.classList.contains('faint')
        )
          filter = 'all'
        moveTo(value, true)
        return
      case 'fcTarget': {
        const target = ledger.ledger.find((r) => r.ref === value)
        if (target?.key) open(target.key)
        return
      }
    }
  }
  function navigate(e) {
    if (!e.target.matches('.fcMark')) return
    const key = e.key
    if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(key)) return
    e.preventDefault()
    const sameColumn = key === 'ArrowUp' || key === 'ArrowDown'
    const buttons = [
      ...(sameColumn ? e.target.parentElement : document).querySelectorAll('.fcMark:not(.faint)'),
    ]
    const index = buttons.indexOf(e.target)
    const step = key === 'ArrowDown' || key === 'ArrowLeft' ? -1 : 1
    let picked = key === 'Home' ? 0 : key === 'End' ? buttons.length - 1 : index + step
    if (key === 'ArrowLeft' || key === 'ArrowRight') {
      const number = [...e.target.parentElement.children].indexOf(e.target)
      const sameLevel = buttons
        .map((b, i) => ({ b, i }))
        .filter(({ b }) => [...b.parentElement.children].indexOf(b) === number)
      if (sameLevel.length > 1) {
        const x = sameLevel.findIndex((v) => v.b === e.target)
        picked = sameLevel[(x + step + sameLevel.length) % sameLevel.length].i
      }
    }
    const target = buttons[(picked + buttons.length) % buttons.length]
    if (target) moveTo(target.dataset.val, true)
  }
  return { view, act, search, navigate, shown: () => (d?.featured && d.answer) || '' }
}
