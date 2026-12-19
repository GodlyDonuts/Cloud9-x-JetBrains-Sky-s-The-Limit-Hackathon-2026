import { wallNote, inspectCrossing } from './relay-cross.js'
import { crossing, faces } from './relay-recall.js'
import { asset } from './asset.js'
// Coach observations stay in tab memory and are never sent to the solver.
import {
  rule,
  title,
  pair,
  format,
  unique,
  num,
  count,
  plain,
  cta,
  chevron,
  next,
  sourceNames,
  caption,
  modeTitle,
} from './relay-ui.js'
import { current, label } from './relay-prep.js'
import { flags, hit, calls, supplied } from './relay-budget.js'
import { assignment, entryDrill } from './relay-rift.js'
import { route } from './relay-route.js'

const describe = (p) => p.tests.map((k) => flags[k][0]).join(' · ') || 'No execution changes'
const status = ['Unseen', 'Yes', 'No']
const conditions = (drill) => [
  'Baseline',
  'Yunara ahead, starters behind',
  title(drill.starters[0]) + ' Flash spent',
]
function criteria(p, s) {
  if (s.page === 8) {
    const { watch } = inspectCrossing(s.wall)
    return [
      ['Did the same charge miss natural terrain without Wall?'],
      ['Did Wall finish forming without displacing anyone?'],
      ['Was Heroic Charge uninterrupted through contact with ' + watch.id + '?'],
      [
        watch.contact && !watch.initialContact
          ? 'Did ' + watch.id + ' receive the predicted wall stun and second hit?'
          : watch.initialContact
            ? 'Could ' + watch.id + ' start inside the band without displacement?'
            : 'Did ' + watch.id + ' avoid a stun as expected?',
      ],
      ['Did a lateral control miss the wall?'],
    ]
  }
  const { t, a, river, name } = p
  const drill = entryDrill(p)
  if (drill) {
    const [first, second] = drill.starters.map(title)
    const job = first === 'Annie' ? 'annie' : first === 'Jax' ? 'leap' : null
    return [
      ['Were terrain, waves, vision, resources, cooldowns and opponent form matched across both trials?'],
      ['Did ' + first + ' draw a visible defensive response before ' + second + ' committed?', job],
      ['Could Yunara enter safely after ' + first + ' started?'],
      ['Did ' + second + ' draw a visible defensive response before ' + first + ' committed?'],
      ['Could Yunara enter safely in the reverse order?'],
    ]
  }
  const rows = []
  if (river) {
    rows.push(['Did all five arrive before contact?'])
    if (a.mapping.Top === 'Gnar') rows.push(['Was Mega Gnar available at contact?'])
    if (t.tools.start.includes('Jax')) rows.push(['Could Frog force a response on Jax?', 'leap'])
    if (t.tools.start.includes('Zyra'))
      rows.push(['Could Blaber start without allied crowd control?', 'follow'])
    rows.push(['Was a second entry ready after Liquid’s first answer?'])
    rows.push(['Could Yeon enter after the first response?'])
  } else {
    rows.push(['Did ' + name(a.holder) + ' clear mid before Liquid could commit?'])
    rows.push([
      'Did ' + name(a.mover) + ' cover the crossing in time?',
      a.mover === a.holder ? 'split' : null,
    ])
    if (t.tools.reset.includes('Taliyah')) rows.push(['Was Seismic Shove available for the exit?', 'shove'])
    if (t.tools.reset.includes('Zyra')) rows.push(['Could Zyra root the entry in time?', 'root'])
    if (p.risk.start.includes('Wukong')) rows.push(['Did the bot duo get clear before a second Cyclone?'])
    if (faces(p.d, p.last, 'Poppy') && a.mapping.Mid === 'Taliyah')
      rows.push(['Could both players escape without a Poppy pin on Weaver’s Wall?'])
    if (crossing(p.d, p.last)) rows.push(['Did CoreJJ call the exit before K’Sante arrived?'])
    rows.push(['Did Yeon and CoreJJ both retain a retreat?'])
    rows.push(['Did ' + name(a.solo) + ' crash the top wave before being called back?'])
  }
  return rows
}
export function repDialog(ctx, s, records) {
  const p = assignment(s),
    { d, t, last } = p
  const questions = criteria(p, s)
  const drill = s.page === 8
  const matched = entryDrill(p)
  return `<div class="rlPaper">
 ${rule('Staff observation　 /　 ' + (drill ? 'Client test' : modeTitle[t.mode]))}
 ${drill ? `<h3>Test <em>${inspectCrossing(s.wall).watch.id}.</em></h3><p>${wallNote(s.wall)}</p>` : `<h3>${pair(t.pair)} <em>into ${pair([d.fourth, last])}.</em></h3>`}
 <p>Record only what you observed. Mark uncertainty as unseen. Reps stay in this tab until refresh. Download them before leaving.</p>
 <div class="rlChecksForm">
 ${
   matched
     ? `<fieldset><legend>Matched trial conditions</legend><div>${conditions(matched)
         .map(
           (text, i) =>
             `<label><input type="radio" name="rlEntryConditions" value="${i}" ${i ? '' : 'checked'}><span>${text}</span></label>`,
         )
         .join('')}</div></fieldset>`
     : ''
 }
 ${questions
   .map(
     ([question], i) => `<fieldset><legend>${question}</legend>
 <div>${status.map((v, j) => `<label><input type="radio" name="rep${i}" value="${j}" ${j ? '' : 'checked'}><span>${v}</span></label>`).join('')}</div></fieldset>`,
   )
   .join('')}</div>
 <label class="rlCoachNote">VOD reference or coaching note <small>Optional · 240 characters</small><textarea maxlength="240" id="rlNote" rows="2"></textarea></label>
 <div role="status" class="rlWarning"></div>
 <div class="rlActions">${cta(ctx, 'rlRecord', 'Log this rep')}${plain(ctx, 'rlJournal', count(records.length, 'recorded rep') + ' ' + chevron)}</div></div>`
}
export function record(s) {
  const p = assignment(s),
    { d, t, a, last } = p
  const summary = criteria(p, s).map(([q, job], i) => ({
    q,
    job,
    result: +document.querySelector(`input[name="rep${i}"]:checked`).value,
  }))
  if (summary.every((row) => !row.result)) {
    const node = document.querySelector('.rlWarning')
    node.textContent = 'Mark at least one observation before saving.'
    node.scrollIntoView({ block: 'nearest' })
    return
  }
  const setting = document.querySelector('input[name="rlEntryConditions"]:checked')
  const changes = s.page === 8 ? wallNote(s.wall) : describe(s.plan)
  return {
    hash: route(s),
    date: new Date().toISOString(),
    title:
      (s.page === 8 ? 'Wall · ' + inspectCrossing(s.wall).watch.id : modeTitle[t.mode]) +
      ' · ' +
      pair(t.pair) +
      ' into ' +
      pair([d.fourth, last]),
    mapping: format(s.data.roles.map((r) => a.mapping[r])),
    position: sourceNames[d.case] + ' · ' + pair([d.opener, d.third]) + ' · ' + format(d.bans),
    changes: setting ? conditions(entryDrill(p))[+setting.value] + ' · ' + changes : changes,
    summary,
    note: document.querySelector('#rlNote').value.trim().slice(0, 240),
    failed: summary.some((row) => row.result === 2),
    incomplete: summary.some((row) => !row.result),
  }
}
export function journal(ctx, s, records) {
  const list = records
    .map((r, i) => {
      const jobs = unique(
        r.summary
          .filter((row) => row.result === 2 && row.job && !s.plan.tests.includes(row.job))
          .map((row) => row.job),
      )
      const contents = r.summary
        .map((row) => `<div class="rlProofRow"><span>${row.q}</span><b>${status[row.result]}</b></div>`)
        .join('')
      const act =
        r.hash === route(s) && jobs.length
          ? `<p>Stress-test these failures against other lineups. Earlier observations stay unchanged.</p>${jobs.map((k) => plain(ctx, 'rlFlag', flags[k][0] + next, k)).join('')}`
          : `<a href="${ctx.esc(r.hash)}" data-do="rlReview" data-val="${i}">Go to this rep →</a>`
      return `<details ${i === records.length - 1 ? 'open' : ''}><summary>${num(i + 1)}　${r.title}　 /　${r.failed ? 'Miss observed' : r.incomplete ? 'Incomplete' : 'All cues met'}</summary>
      <p>${r.mapping}<br>${r.position}<br>${r.changes}</p>${contents}
      ${r.note ? `<p class="rlQuoted">${ctx.esc(r.note)}</p>` : ''}
      <div class="rlActions">${act}</div>
    </details>`
    })
    .reverse()
    .join('')
  return `<div class="rlPaper">${rule('Staff notes　 /　 Current tab')}
  <h3>${records.length} recorded <em>${records.length === 1 ? 'rep' : 'reps'}.</em></h3>
  <p>These are your observations across drafts. The model stays unchanged until you edit an assumption. Refresh clears this journal.</p>
  <div class="rlActions">${records.length ? cta(ctx, 'rlLogFile', 'Download notes') : ''}${[2, 8].includes(s.page) ? plain(ctx, 'rlNotes', 'Record a rep ' + next) : plain(ctx, 'rlPage', 'Open the Rift ' + next, 2)}</div>
  ${list}</div>`
}
export function journalText(records) {
  return [
    'MĒTIS   /   Staff observations   /   Not scored by the model',
    ...records.map((r, i) =>
      [
        num(i + 1) + '   ' + r.title,
        r.date,
        r.mapping,
        r.position,
        r.changes,
        ...r.summary.map((row) => status[row.result] + '   ' + row.q),
        r.note || '',
        r.hash,
      ].join('\n'),
    ),
  ].join('\n\n')
}

function order(s, c, m) {
  const set = c.uses.filter((u) => u.seat.mode === m)
  if (!set.length) return ''
  const a = set[0].seat
  if (m === 'river') {
    const starters = supplied('river', a.credits, s.plan.tests)
    return (
      'Test two entries with ' +
      format(starters) +
      '.' +
      (starters.includes('Zyra') ? ' Require an unassisted root.' : '') +
      (a.mapping.Top === 'Gnar' ? ' Require Mega Gnar.' : '')
    )
  }
  const one = a.holder === a.mover
  const who = (n) => s.data.players.Cloud9[s.data.roles.findIndex((j) => a.mapping[j] === n)]
  return (
    who(a.solo) +
    ' pushes top. ' +
    (one
      ? who(a.holder) + ' clears mid, then rotates.'
      : who(a.holder) + ' clears mid and ' + who(a.mover) + ' moves.')
  )
}
const subset = (res, c, m) => {
  const names = res.fourths.filter((n, i) => hit(c[m], i))
  const miss = res.fourths.filter((n, i) => !hit(c[m], i))
  return !names.length
    ? 'None'
    : miss.length === 0
      ? 'All fourths'
      : miss.length < names.length
        ? 'All except ' + format(miss)
        : format(names)
}
function brief(s) {
  const d = s.line,
    r = current(s)
  const top = (n) => title(n)
  const cards = r.cards.map((c, i) => {
    const mapping = s.data.roles.map((role, j) => s.data.players.Cloud9[j] + ' · ' + title(c.mapping[role]))
    const orders = calls.filter((m) => c[m]).map((m) => [modeTitle[m], subset(r, c, m), order(s, c, m)])
    return { name: label(s, c.mapping), mapping, orders }
  })
  const drafts = [
    [
      'Game three',
      sourceNames[d.case] +
        ' · ' +
        (d.case === 'fresh' ? 'Locks released' : count(d.locks.length, 'series lock')),
    ],
    ['05 / 09', 'Ban ' + top(d.prefix[4]) + ' · Liquid mid ' + top(d.mid)],
    ['11 / 12', 'Cloud9 ' + top(d.opener) + ' · Liquid ' + top(d.third)],
    ['13–16', d.bans.map((n, i) => (i % 2 ? 'C9 ' : 'TL ') + top(n)).join(' → ')],
  ]
  const how =
    describe(s.plan) + (s.plan.veto.length ? ' · ' + count(s.plan.veto.length, 'excluded lineup') : '')
  const grouped = calls
    .map((m) => [m, r.missing.filter(([n, x]) => x === m).map(([n, x]) => n)])
    .filter(([, names]) => names.length)
  const gaps = grouped.map(([m, names]) => modeTitle[m] + ' unavailable against ' + format(names) + '.')
  const t = calls.map((m) => r.cards.some((c) => !!c[m]))
  const fail = [
    t[1]
      ? 'Hold side only if the wave clears, Yeon and CoreJJ can retreat and the solo laner can crash before recall.'
      : '',
    t[1] && r.cards.some((c) => c.mapping.Mid === 'Taliyah')
      ? s.plan.tests.includes('shove')
        ? 'With Shove spent, leave before Liquid’s first entry.'
        : 'Keep Shove ready. Confirm both paths before casting Wall.'
      : '',
    t[0] ? 'Cancel the fight if the first disengage buys Liquid enough time to stop the second entry.' : '',
  ].filter(Boolean)
  const backup = s.plan.budget > 1 ? current({ ...s, plan: { ...s.plan, budget: s.plan.budget - 1 } }) : null
  const jax = backup?.fourths.indexOf('Jax') ?? -1
  const answers = jax >= 0 ? calls.filter((m) => hit(backup[m], jax)) : []
  const focus =
    answers.length === 1
      ? ' Into Jax, play ' + modeTitle[answers[0]].toLowerCase() + '.'
      : jax >= 0 && !answers.length
        ? ' Neither call covers Jax.'
        : ''
  const reduced = backup
    ? `One fewer slot · ${backup.covered} / ${backup.cells} with ${backup.cards.map((c) => label(s, c.mapping)).join(' and ') || 'no eligible lineup'}.${focus}`
    : ''
  return { cards, drafts, how, gaps, fail, reduced, r }
}
export function handoff(ctx, s) {
  const { cards, drafts, how, gaps, fail, reduced, r } = brief(s)
  return `<div class="rlPaper">${rule('Cloud9　 /　 Game 03　 /　 Proposed rehearsal')}
 <h3>${r.covered} / ${r.cells} <em>calls.</em></h3>
 <div class="rlActions">${cta(ctx, 'rlPrint', 'Print or save PDF')}${plain(ctx, 'rlTake', 'Download text ' + next)}${plain(ctx, 'rlLink', 'Copy replay ' + next)}</div>
 <p>2027 rosters on a June 2026 draft. ${caption(s.line.case)} ${how}.</p>
 ${drafts.map(([k, v]) => `<div class="rlProofRow"><span>${k}</span><b>${v}</b></div>`).join('')}
 ${cards
   .map(
     (c, i) => `<h4>${num(i + 1)}　${c.name}</h4>
 <p>${c.mapping.join('　')}</p>
 ${c.orders.map(([m, picks, job]) => `<p><b>${m}</b> · ${picks}<br>${job}</p>`).join('')}`,
   )
   .join('')}
 <h4>Stop conditions</h4><p>${fail.join(' ')}</p>
 <p>${gaps.join(' ') || 'Every modeled call is covered.'} ${reduced}</p>
 <p>The sheet describes a plan to test. Staff notes stay in the separate journal.</p></div>`
}
export function planText(s) {
  const { cards, drafts, how, gaps, fail, reduced, r } = brief(s)
  return [
    'MĒTIS    /    CLOUD9  ×  TEAM LIQUID    /    SCRIM PROPOSAL',
    'December 2026 roster exercise on the June 13 draft. Game 3, patch 26.11.',
    'A call covers every supported final pick after one specific fourth. No fight or win forecast.',
    caption(s.line.case),
    ...drafts.map((c) => c.join('   ')),
    'Full history through turn 16   ' +
      format([...s.line.prefix, s.line.opener, s.line.third, ...s.line.bans]),
    'Practice changes   ' + how,
    ...s.plan.veto.map((k) => 'Excluded   ' + format(k.split('|'))),
    'Coverage   ' +
      r.covered +
      ' / ' +
      r.cells +
      '   ·   ' +
      count(s.plan.budget, 'lineup slot') +
      '   ·   Prefer ' +
      s.plan.priority,
    ...cards.flatMap((c, i) => [
      '',
      num(i + 1) + '   ' + c.name,
      c.mapping.join('   /   '),
      ...c.orders.map((a) => a.join('   /   ')),
    ]),
    '',
    ...gaps,
    ...fail,
    reduced,
    '',
    'No recorded practice outcomes are included. See docs/RELAY.md for sources and assumptions.',
    'Replay fragment   ' + route(s),
  ].join('\n')
}
export function paper(s) {
  const { cards, drafts, how, gaps, fail, reduced, r } = brief(s)
  const dense = r.fourths.length > 25
  return `<article id="coachSheet" class="rlPrintPage ${dense ? 'dense' : ''}">
  <div class="sheetbrand"><span><img src="${asset('mark.svg')}" alt=""> MĒTIS</span><small>Cloud9 × Team Liquid　 /　 Game 03　 /　 Scrim proposal</small></div>
  <div class="sheethead"><h2>The missing <em>ban.</em></h2><div><b>${r.covered} / ${r.cells}</b>　<small>Calls</small></div></div>
  <p>Announced 2027 rosters · June 13, 2026 draft · Patch 26.11 · ${count(s.plan.budget, 'lineup slot')} · Favor ${s.plan.priority}.</p>
  <div class="rlPrintDraft">${drafts.map(([label, value]) => `<div><small>${label}</small><b>${value}</b></div>`).join('')}</div>
  <p>${caption(s.line.case)} ${how}.</p>
  <div class="sheetkey"><small>Liquid fourth → Cloud9 responses</small><small>Each call covers every supported last</small></div>
  ${cards
    .map(
      (c, i) => `<section class="rlPrintCard">
   <h3>${num(i + 1)}　${c.name}</h3>
   <p>${c.mapping.join('　 /　 ')}</p>
   ${c.orders.map(([m, picks, job]) => `<p><b>${m}</b> · ${picks}. ${job}</p>`).join('')}
   </section>`,
    )
    .join('')}
   <section class="rlPrintGuide"><h3>Stop conditions</h3><p>${fail.join(' ')}</p>
   <p><b>${gaps.join(' ') || 'No uncovered calls.'}</b> ${reduced}</p></section>
   <div class="sheetend">
   <div class="sheetSign"><span>Staff call</span><span>Keep</span><span>Retest</span><span>Drop</span><span>Initials　 __________</span></div>
   <p>Model only. Keep the draft through turn 16 fixed. Equal weight per fourth and plan. Recheck roles, wave timing and cooldowns with staff. No scrim or win estimate. See docs/RELAY.md for public sources and limitations.</p></div>
 </article>`
}
