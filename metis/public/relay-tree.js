// Compare across opponents without losing the current legal history.
// A colored dash is a coverage result, never a probability or pick rate.
import {
  K,
  X,
  M,
  Z,
  rule,
  icon,
  champ,
  face,
  lead,
  pair,
  title,
  cta,
  plain,
  next,
  chevron,
  redo,
  back,
  sourceNames,
  caps,
  format,
  modeTitle,
  count,
} from './relay-ui.js'

import { compare as checkCall, flags as changes } from './relay-budget.js'

const modeName = (r) =>
  r.both
    ? 'Both plans'
    : r.river && r.side
      ? 'Choose early'
      : r.river
        ? 'River only'
        : r.side
          ? 'Side only'
          : r.either
            ? 'Depends on reply'
            : r.react
              ? 'Wait for last'
              : 'No guarantee'
const cls = (r) =>
  r.both ? 'both' : r.river ? 'river' : r.side ? 'side' : r.either || r.react ? 'one' : 'none'
const flags = (row, n) =>
  Object.fromEntries(['river', 'side', 'both', 'either', 'same', 'react'].map((m) => [m, row[m].includes(n)]))
const result = (line, n) => (n ? line.fourths[n] : line.guarantees)
const picker = (ctx, key, value, n, desc, cap, extra = '') =>
  `<button class="plain rlChoose ${extra}" data-do="${key}" data-val="${ctx.esc(value)}"><span class="rlChooseIcon">${icon(n)}</span><span><small>${desc}</small><b>${title(n)} ${chevron}</b>${cap ? `<span>${cap}</span>` : ''}</span></button>`
const turnbar = (ctx, s) => {
  const d = s.line
  return `<div class="rlTurnbar">
 ${d.path
   .map(({ turn, chosen, available, holds, keeps }, i) => {
     const tl = i % 2 === 0,
       total = tl ? available - holds.length : holds.length
     const cap = tl
       ? keeps
         ? d.goal === 'react'
           ? 'Can wait'
           : 'Both protected'
         : total
           ? d.goal === 'react'
             ? 'Forces gap'
             : 'Breaks a plan'
           : 'No forcing ban'
       : keeps
         ? d.goal === 'react'
           ? 'Can wait'
           : 'Both protected'
         : 'Gap remains'
     return picker(
       ctx,
       'rlPickBan',
       i,
       chosen,
       turn + '　' + (tl ? 'TL' : 'C9') + ' ban',
       cap,
       ((tl && !keeps) || (!tl && keeps) ? 'rlBright' : '') + ' rlStrike',
     )
   })
   .join('')}
 ${d.fourth ? picker(ctx, 'rlPickFourth', '', d.fourth, '17　TL pick', modeName(result(d, d.fourth)), 'rlLastPick') : `<div class="rlNoRead">No supported fourth</div>`}</div>`
}

function portraitStrip(ctx, s, isFourth = false) {
  const d = s.line,
    grid = s.data.cases[d.case][d.opener]
  if (d.mid !== 'Viktor' && !isFourth)
    return `<div class="rlMidShift">${champ(d.mid)} has replaced Viktor at turn 9. Only Taliyah into Ezreal is tested. ${plain(ctx, 'rlPivot', 'Try another mid ' + chevron)}</div>`
  const current = isFourth ? d.fourth : d.third,
    options = isFourth ? Object.keys(d.fourths) : grid.replies
  const scores = (c) => (isFourth ? d.fourths[c] : flags(grid, c))
  const total = (k) => options.filter((c) => scores(c)[k]).length
  const scoreLabel =
    d.goal === 'react'
      ? `Of ${options.length} replies · ${total('either')} covered before last · ${total('react')} after`
      : `${total('both')} of ${options.length} keep both plans open`
  const action = isFourth ? 'rlSetFourth' : 'rlThird'
  return `<div class="rlFilms">
 <div class="rlFilmsHead"><div>${plain(ctx, isFourth ? 'rlPickFourth' : 'rlPickThird', 'Liquid’s ' + (isFourth ? 'fourth' : 'third') + ' pick ' + chevron)}
 <span>${scoreLabel}</span></div>
 <div class="rlKey"><span class="rlSwatch both">Both</span><span class="rlSwatch river">River</span><span class="rlSwatch side">Side</span>${options.some((n) => cls(scores(n)) === 'one') ? '<span class="rlSwatch one">Depends</span>' : ''}${options.some((n) => cls(scores(n)) === 'none') ? '<span class="rlSwatch none">Neither</span>' : ''}</div></div>
 <div class="rlCast" style="--items:${options.length}" role="group" aria-label="Liquid’s supported choices. Arrow keys to move, Enter to choose.">${options
   .map((c, i) => {
     const tip = title(c) + ' · ' + modeName(scores(c))
     return `<button class="plain rlDot ${cls(scores(c))}" data-do="${action}" data-val="${ctx.esc(c)}" aria-label="${tip}" aria-pressed="${current === c}" tabindex="${current === c ? 0 : -1}">${icon(c)}<span aria-hidden="true" class="rlFloat ${i < 4 ? 'first' : i >= options.length - 4 ? 'last' : ''}">${tip}</span></button>`
   })
   .join('')}</div></div>`
}

const progress = (ctx, s) => `<div class="rlTrail">
 ${plain(ctx, s.detail ? 'rlOverview' : 'rlPage', back + (s.detail ? 'Third picks' : 'The ban'), 0)}
 <button class="plain rlSelector" data-do="rlTests">${ctx.icon('settings', 16)}${sourceNames[s.line.case]} ${chevron}</button>
 <div class="rlTrailEnd">${s.line.case === 'early' ? plain(ctx, 'rlPivot', 'Quid · ' + title(s.line.mid) + ' ' + chevron) : ''}
 ${plain(ctx, 'rlBoard', 'All turns ' + chevron)}</div>
</div>`
function description(d) {
  const { third, opener, guarantees: v } = d
  if (opener === 'Taliyah' && third === 'Ezreal' && d.case === 'full')
    return 'Liquid can ban Poppy and Xin Zhao. Cloud9 then lacks a third way to stop the dive while top pushes alone.'
  if (opener === 'Taliyah' && third === X && d.case === 'full')
    return 'Liquid take a defensive jungler from Blaber. But they also fill their jungle slot. Count Xin Zhao as an initiator to break this line.'
  if (opener === 'Twisted Fate' && d.case === 'full')
    return 'This is a top pick. Frog played him twice in Challengers. Loki has no 2026 starts here. Test the older mid assignment in the settings.'
  if (d.case === 'zyra' && opener === 'Taliyah')
    return 'Add one older jungle pick for Blaber. Two bans cannot take away all of Poppy, Xin Zhao and Zyra. Check Liquid’s older roles too.'
  if (d.case === 'early' && d.mid === 'Viktor' && third === 'Ezreal' && opener === 'Taliyah')
    return 'Swapping Akali for Maokai at five protects both calls here. Liquid can still change its third pick or replace Viktor earlier.'
  if (d.case === 'flex' && third === 'Ezreal' && opener === 'Taliyah')
    return 'With Poppy available in two roles, Liquid can stop the river plan before committing to either role. Side pressure survives.'
  if (v.react && !v.either)
    return 'Cloud9 can lock all five roles before the last pick. Only the call has to wait. Committing even one turn earlier lets Liquid force a gap.'
  if (v.both)
    return 'Cloud9 can wait for Liquid’s fourth pick, then choose a different finish for each plan. Each holds through the last pick.'
  if (v.river && v.side)
    return 'Each plan can be protected separately, but the two cannot stay open under one ban policy.'
  if (v.river)
    return 'Cloud9 can force a river option. Liquid has a legal way to take side pressure off the table.'
  if (v.side) return 'Cloud9 can preserve side pressure. Liquid can prevent a guaranteed river fight.'
  if (v.either)
    return 'Which call survives depends on Liquid’s bans or fourth pick. Cloud9 cannot guarantee either plan in advance.'
  return 'Cloud9 can’t force a covered finish for every reply. Inspect the line below to distinguish a counterexample from a gap in the evidence.'
}

function duel(ctx, s) {
  const d = s.line,
    v = d.guarantees
  const shot = (
    name,
    team,
    act,
    move,
  ) => `<button class="plain rlHeroPick" data-do="${act}"><span class="srOnly">Change third pick · </span>
 ${face(name)}<span class="rlHeroLabel">${caps(move + '　/　' + team)}<strong>${title(name)} ${chevron}</strong></span></button>`
  return `<div class="rlDuel">
  <div class="rlHeroCopy">${rule('Before the second bans')}
  ${lead(v.both ? 'Both <em>open.</em>' : v.river && v.side ? 'Decide <em>now.</em>' : v.river ? 'Only <em>river.</em>' : v.side ? 'Only <em>side.</em>' : v.either ? 'It <em>depends.</em>' : v.react ? 'Wait <em>one turn.</em>' : 'No <em>cover.</em>')}
  <p>${description(d)}</p>
  <div class="rlActions">${d.fourth ? (d.goal === 'react' ? cta(ctx, 'rlBring', 'Play last pick') : cta(ctx, 'rlShow', 'Play the ending')) : plain(ctx, 'rlPickBan', 'Change bans ' + next, '0')}
  ${plain(ctx, 'rlTests', 'Change a rule ' + chevron)}</div></div>
  <div class="rlSpreads">${shot(d.opener, 'Cloud9', 'rlPickOpener', 11)}${shot(d.third, 'Liquid', 'rlPickThird', 12)}</div>
 </div>`
}

function practiceContext(ctx, s) {
  if (!s.plan.tests.length && !s.plan.veto.length) return ''
  const d = s.line,
    changed = s.plan.tests.map((k) => changes[k][0])
  if (s.plan.veto.length) changed.push(count(s.plan.veto.length, 'excluded lineup'))
  const t = s.detail ? chooseRows(d, s.trial).selected : null
  let note = 'This tree uses the draft rules. Practice changes are applied on the Rift.'
  if (t) {
    const as = t.seats[s.seat] || t.seats[0]
    const after = t.lasts.filter((n) => checkCall(t, as, d.enemies[n].tools, s.plan).cover).length
    note = `${pair(t.pair)} · ${modeTitle[t.mode]} · Draft ${t.lasts.length - t.lost.length}/${t.lasts.length} · Practice ${after}/${t.lasts.length}${!after ? ' · No covered last' : ''}.`
  }
  return `<div class="rlContext"><span>${note}</span>${plain(ctx, 'rlSettings', changed.join(' · ') + ' ' + chevron)}</div>`
}

function dGoalCaption(d) {
  return d.goal === 'react' ? 'Wait for last　 /　 13–17' : 'Two plans　 /　 13–17'
}
export function tree(ctx, s) {
  return `<section class="rlDraft">
 ${progress(ctx, s)}
 ${practiceContext(ctx, s)}
 ${s.detail ? finals(ctx, s) : duel(ctx, s)}
 ${portraitStrip(ctx, s, s.detail)}
 <div class="rlDraftHead">${caps(dGoalCaption(s.line))}<div class="rlSolveOptions">${s.line.trials.length ? plain(ctx, 'rlBring', 'Test last pick ' + next) : ''}${plain(ctx, 'rlAuto', 'Solve bans again ' + redo)}</div></div>
 ${turnbar(ctx, s)}
 </section>`
}

export function chooseRows(line, preferred) {
  const best = (mode, also) => {
    const group = line.trials.filter((t) => t.mode === mode)
    const order = (t) => [
      t.lost.length === 0 ? 0 : 1,
      also && t.pair.join('|') === also.pair.join('|') ? 1 : 0,
      t.lost.length,
      t.pair.includes(Z) ? 0 : 1,
      t.pair.includes(mode === 'side' ? K : 'Gnar') ? 0 : 1,
      t.pair.includes(mode === 'side' ? X : 'Vi') ? 0 : 1,
      t.id,
    ]
    const compare = (a, b) => {
      const x = order(a),
        y = order(b)
      for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] - y[i]
      return 0
    }
    return group.sort(compare)[0]
  }
  const both = line.trials
    .filter((t) => t.mode === 'river' && !t.lost.length)
    .flatMap((t) => {
      const match = line.trials.find(
        (r) =>
          r.mode === 'side' &&
          !r.lost.length &&
          t.seats.some((c) =>
            r.seats.some((m) => Object.keys(c.mapping).every((k) => c.mapping[k] === m.mapping[k])),
          ),
      )
      return match ? [[t, match]] : []
    })
    .sort(([a], [b]) => Number(b.pair.includes(Z)) - Number(a.pair.includes(Z)))
  const river = best('river'),
    side = best('side', river)
  const shared = both[0]
  const picked =
    preferred ??
    (shared
      ? shared[0].id
      : river && river.lost.length
        ? river.id
        : side && side.lost.length
          ? side.id
          : (river?.id ?? side?.id))
  const selected = line.trials.find((r) => r.id === picked)
  return { river, side, shared, selected }
}
export function lastFor(trial, preferred) {
  if (!trial) return null
  const options = trial.lost.length ? trial.lost : trial.lasts
  return trial.lasts.includes(preferred)
    ? preferred
    : ['Wukong', X, M, K, 'Jax', 'Vi', 'Naafiri'].find((c) => options.includes(c)) || options[0]
}
function facts(d, t, last, seat = 0) {
  const info = d.enemies[last].tools,
    own = t.tools,
    p = t.seats[seat] || t.seats[0]
  const ok = !t.lost.includes(last)
  const c = (n, what) => count(n, what)
  if (t.mode === 'side') {
    const clear =
      p.holder === p.mover
        ? p.holder + ' clears then moves'
        : p.holder + ' clears and ' + p.mover + ' rotates'
    return `${title(p.solo)} stays on side. ${title(clear)}. The four have <b>${c(own.reset.length, 'exit')}</b> against <b>${c(info.start.length, 'engage')}</b>.${ok ? '' : ' Short by ' + c(info.start.length - own.reset.length, 'exit') + '.'}`
  }
  return `Cloud9 have <b>${c(own.start.length, 'start')}</b> to Liquid’s <b>${c(info.reset.length, 'reset')}</b> and <b>${c(own.reach.length, 'diver')}</b> to <b>${c(info.anchor.length, 'frontliner')}</b>. ${ok ? 'They lead on at least one count.' : 'They must lead on one.'}`
}
function finals(ctx, s) {
  const d = s.line,
    { selected: t, river, side, shared } = chooseRows(d, s.trial)
  const last = lastFor(t, s.last)
  const status = d.fourths[d.fourth]
  const shot = (n) => `<div>${face(n)}<span>${title(n)}</span></div>`
  const card = (m, r) =>
    ctx.button(
      'rlTrial',
      `<span class="rlDouble">${r ? r.pair.map(icon).join('') : ''}</span><span>${modeTitle[m]} <small>${r ? pair(r.pair) : 'None available'}</small></span>`,
      'plain rlPair ' + (m === t?.mode ? 'picked' : ''),
      r?.id ?? '',
    )
  if (!t)
    return `<div class="rlEmpty">${rule('Turn 17　 /　 ' + d.fourth)}${lead('No <em>answer.</em>')}<p>No available pair meets the structural requirements. Try a different ban or change how the team assigns the wave.</p>${plain(ctx, 'rlTests', 'Test assumptions ' + next)}</div>`
  const ok = !t.lost.includes(last),
    valid = !t.lost.length
  const closed = shared?.some((t0) => t0.id === t.id)
  return `<div class="rlFinish">
 <div class="rlHeroCopy">
 ${rule('Liquid fourth　 /　 ' + title(d.fourth))}
 ${lead(closed ? 'Same <em>five.</em>' : valid ? modeTitle[t.mode].split(' ')[0] + ' <em>holds.</em>' : ok ? 'One <em>answer.</em>' : 'Plan <em>broken.</em>')}
 <p>${closed ? 'Both calls work with these picks. ' : ''}${facts(d, t, last, s.seat)}</p>
 <div class="rlPairButtons">${['river', 'side']
   .map((mode, i) => {
     let a = mode === t.mode ? t : closed ? shared[i] : mode === 'river' ? river : side
     return a ? card(mode, a) : `<span>${modeTitle[mode]} unavailable</span>`
   })
   .join('')}</div>
 <div class="rlActions">${plain(ctx, 'rlTrials', count(status.pairs, 'eligible pair') + ' ' + chevron)} ${plain(ctx, 'rlWhy', 'See roles & spells ' + next)}</div>
 </div>
 <div class="rlFinalArt">
 <div class="rlTwins">${t.pair.map(shot).join('')}</div>
 <div class="rlFinishLower"><div>${caps('20　 /　 Liquid last')}${plain(ctx, 'rlLast', champ(last) + chevron)}</div>
 <div>${caps('Final picks covered')}<b>${t.lasts.length - t.lost.length} / ${t.lasts.length}</b></div>
 ${cta(ctx, 'rlOnMap', 'On the Rift')}</div>
 </div></div>`
}

export function banDialog(ctx, d, index) {
  const legal = d.available.filter((n) => !d.bans.slice(0, index).includes(n))
  const entry = d.path[index]
  const liquid = index % 2 === 0
  const sorted = [...legal].sort(
    (a, b) => Number(entry.holds.includes(a) === liquid) - Number(entry.holds.includes(b) === liquid),
  )
  const correct = liquid ? entry.available - entry.holds.length : entry.holds.length
  return `<div class="rlPaper">${rule((liquid ? 'Team Liquid' : 'Cloud9') + '　 /　 turn ' + entry.turn)}
  <h3>${correct} / ${legal.length} <em>${liquid ? 'force a gap' : d.goal === 'react' ? 'can wait' : 'keep both'}.</em></h3>
  <p>${d.goal === 'react' ? (liquid ? 'Highlighted bans defeat at least one continuation even if Cloud9 waits until the last pick to call.' : 'Highlighted bans let Cloud9 guarantee a call after seeing Liquid’s last pick.') : liquid ? 'Highlighted bans prevent Cloud9 from protecting both plans.' : 'Highlighted bans preserve both plans through every supported continuation.'} Choose any name. The solver responds from the next turn.</p>
  <div class="rlGridList">${sorted.map((n) => ctx.button('rlSetBan', champ(n) + `<span class="srOnly">${entry.holds.includes(n) ? (d.goal === 'react' ? 'Can wait' : 'Both protected') : 'No guarantee'}</span>`, 'plain rlText ' + (entry.holds.includes(n) !== liquid ? 'rlProved' : ''), index + '|' + n)).join('')}</div></div>`
}
export function pickDialog(ctx, s, type) {
  const d = s.line,
    grid = s.data.cases[d.case],
    stats = grid[d.opener]
  const isFourth = type === 'fourth',
    isOurs = type === 'opener'
  const choices = isOurs ? Object.keys(grid) : isFourth ? Object.keys(d.fourths) : stats.replies
  const impact = (n) =>
    isOurs
      ? grid[n][d.goal === 'react' ? 'react' : 'both'].length + ' / ' + grid[n].replies.length
      : modeName(isFourth ? d.fourths[n] : flags(stats, n))
  return `<div class="rlPaper">${rule((isOurs ? 'Cloud9' : 'Liquid') + '　 /　 turn ' + (isOurs ? 11 : isFourth ? 17 : 12))}
 <h3>${choices.length} <em>${isOurs ? 'tested openers' : 'supported picks'}.</em></h3>
 <p>${isOurs ? (d.goal === 'react' ? 'Count Liquid replies with a guaranteed call if Cloud9 waits for last pick. Keep one assignment of roles after 19.' : 'Count Liquid third picks against which Cloud9 can retain both plans. Some sensitivity checks only rerun specific Cloud9 openers.') : 'Only champions with a role-complete finish are included. Every remaining last must be covered. A blank pool cannot count as success.'}</p>
 <div class="rlMenuPairs">${choices.map((n) => ctx.button(isOurs ? 'rlOpener' : isFourth ? 'rlSetFourth' : 'rlThird', champ(n) + `<span>${impact(n)}</span>`, 'plain rlCell', n)).join('')}</div>
 ${plain(ctx, 'rlTests', 'Change the rules ' + next)}</div>`
}
export function trialsDialog(ctx, d) {
  const groups = {}
  for (const row of d.trials) (groups[row.pair.join('|')] ??= []).push(row)
  return `<div class="rlPaper">${rule('Cloud9　 /　 turns 18–19')}
 <p>Choose a pair and a call before seeing Liquid’s last. The fraction counts passing final picks among those still available after this pair. A structural failure never appears as a viable call.</p>
 <div class="rlOptions">${Object.values(groups)
   .map(
     (all) =>
       `<div class="rlProofRow"><b>${pair(all[0].pair)}</b><div>${all.map((t) => ctx.button('rlTrial', `${modeTitle[t.mode]}　${t.lasts.length - t.lost.length}/${t.lasts.length}`, 'plain rlCell ' + (!t.lost.length ? 'rlProved' : ''), t.id)).join('')}</div></div>`,
   )
   .join('')}</div></div>`
}

export function detailDialog(ctx, s, mode) {
  const d = s.line,
    { selected: t } = chooseRows(d, s.trial),
    last = lastFor(t, s.last)
  if (mode === 'rlLast')
    return `<div class="rlPaper">${rule('Liquid　 /　 turn 20')}
 <p>${pair(t.pair)} locked for Cloud9. Test a possible final pick.</p>
 <div class="rlMenuPairs">${t.lasts.map((n) => ctx.button('rlFinal', champ(n) + `<span>${t.lost.includes(n) ? 'Stops plan' : 'Covered'}</span>`, 'plain rlCell', n)).join('')}</div></div>`
  const enemy = d.enemies[last]
  const listing = (raw) => format(raw) || 'None'
  const matrix = (us, them) =>
    `<div class="rlLineups">${s.data.roles.map((r, i) => `<div><span>${s.data.players.Cloud9[i]}</span>${champ(us[r])}<small>${r}</small>${champ(them[r])}<span>${s.data.players['Team Liquid'][i]}</span></div>`).join('')}</div>`
  return `<div class="rlPaper">${rule(modeTitle[t.mode] + '　 /　 ' + (t.lost.includes(last) ? 'Stopped' : 'Covered'))}
 <h3>${pair(t.pair)} <em>into ${title(last)}.</em></h3>
 <p>${facts(d, t, last, s.seat)}</p>
 ${matrix((t.seats[s.seat] || t.seats[0]).mapping, enemy.seats[0])}
 <p>${t.mode === 'river' ? `Starts · ${listing(t.tools.start)}. Divers · ${listing(t.tools.reach)}. Liquid resets · ${listing(enemy.tools.reset)}. Front line · ${listing(enemy.tools.anchor)}.` : `Exits · ${listing(t.tools.reset)}. Liquid initiators · ${listing(enemy.tools.start)}.`}</p>
 <p>${t.lost.length ? 'Other tests of this pair and call fail against ' + format(t.lost) + '.' : 'This assignment passes the count test against every supported last.'} No spell timing or fight outcome is estimated.</p>
 ${t.seats.length > 1 || enemy.seats.length > 1 ? `<details><summary>Other assignments</summary>${t.seats.flatMap((a) => enemy.seats.map((b) => matrix(a.mapping, b))).join('')}</details>` : ''}
 ${plain(ctx, 'rlLast', 'Try a different last ' + next)}</div>`
}
