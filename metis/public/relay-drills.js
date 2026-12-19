import { inkPlate } from './relay-scope.js'
import { canPin, wallNote, inspectCrossing } from './relay-cross.js'
import { asset } from './asset.js'
import { exerciseSet, resolve } from './relay-response.js'
import { blank, flags } from './relay-budget.js'
import {
  rule,
  title,
  champ,
  pair,
  format,
  num,
  count,
  plain,
  cta,
  chevron,
  next,
  back,
  lead,
  face,
  caps,
  sourceNames,
  modeTitle,
  caption,
  link,
} from './relay-ui.js'
import { crossing, faces, pastFor } from './relay-recall.js'
import { route } from './relay-route.js'
import { brief, locked } from './relay-last.js'
import { fifthCase } from './fifth-solver.js'
import { assignment, entryDrill } from './relay-rift.js'

const condition = { both: 'Either call', river: 'Only river', side: 'Only side', gap: 'No cover' }
const words = ['', 'One', 'Two', 'Three']
const inputs = (plan) =>
  [...plan.tests.map((k) => flags[k][0]), ...plan.veto.map((k) => 'Excluded ' + format(k.split('|')))].join(
    ' · ',
  ) || 'No practice changes'
const answer = (choice) => (choice.condition === 'gap' ? 'Stop' : modeTitle[choice.mode])
const heading = (choice) => title(choice.n) + '　/　' + answer(choice)
function target(s, five, { n, condition: cue, mode }) {
  const enemy = s.line.enemies[n].tools
  const a = five[mode].a
  let work
  if (cue === 'gap' && five.commit)
    return 'The fixed call fails. Practice calling it off. If the team can wait for the final pick, retest with the other call.'
  if (cue === 'gap')
    return 'Neither call passes. Test the bailout. Recall the solo laner before first contact or yield the objective. Do not assume a clean reset.'
  if (cue === 'both')
    return (
      'Both calls pass. Start with ' +
      modeTitle[mode].toLowerCase() +
      '. Repeat with ' +
      (mode === 'side' ? 'five grouped' : 'a solo push') +
      ' and compare who is first to the wave after the reset.'
    )
  if (mode === 'river') {
    const counter = enemy.reset.length
      ? 'Make ' + title(enemy.reset[0]) + ' deny the first entry. '
      : 'Try to punish the first entry. '
    const top =
      five.mapping.Top === 'Gnar'
        ? 'Check Mega Gnar at contact. '
        : 'Bring ' + title(five.mapping.Top) + ' to river. '
    work = top + counter + 'Stop if the second angle is gone before Yeon can step up.'
  } else {
    const move =
      a.holder === a.mover
        ? title(a.mover) + ' clears mid, then rotates. '
        : title(a.holder) + ' clears mid. ' + title(a.mover) + ' rotates. '
    const wall =
      faces(s.line, n, 'Poppy') && a.mapping.Mid === 'Taliyah' ? 'Check Poppy’s pin before Wall. ' : ''
    const shove =
      s.line.trials[five.side.trial].tools.reset.includes('Taliyah') && !s.plan.tests.includes('shove')
        ? 'Save Shove. '
        : ''
    work =
      title(a.solo) +
      ' stays top. ' +
      move +
      shove +
      wall +
      (crossing(s.line, n)
        ? 'Track K’Sante from bot. CoreJJ calls both exits or gives up the crossing.'
        : 'Recall the solo laner if Yeon or CoreJJ cannot leave.')
  }
  return work
}
function exerciseView(s) {
  const v = resolve(s)
  if (!s.fixed || !v.five || !['river', 'side'].includes(v.call)) return v
  const t = v.five[v.call]
  // Keep the staff's commitment through practice and export. Evidence
  // for another call cannot be used to rescue a fixed one.
  const five = {
    ...v.five,
    commit: v.call,
    base: v.call,
    flip: [],
    lost: t.lost,
    hits: t.hits,
    can: t.ready ? [v.call] : [],
    read: new Map(t.lasts.map((n) => [n, v.call])),
  }
  return { ...v, five }
}
const examine = (s) => {
  const v = exerciseView(s)
  if (!v.five?.can.length) return null
  const res = exerciseSet(v, s.plan.budget)
  const script = res.choices.map((choice) => ({ ...choice, work: target(s, v.five, choice) }))
  return { v, res, script }
}
export function drillSettings(ctx, s) {
  const v = exerciseView(s),
    plan = s.plan
  const stock = resolve({ ...s, plan: blank() }).lineups.find((f) => f.key === v.five?.key)
  const tests = Object.entries(flags).filter(([k]) => {
    const names = {
      shove: 'Taliyah',
      root: 'Zyra',
      leap: 'Jax',
      follow: 'Zyra',
      bench: 'Zyra',
      annie: 'Annie',
    }
    return (
      plan.tests.includes(k) ||
      v.rows.some((row) =>
        k === 'split'
          ? row.mode === 'side' && row.a.holder === row.a.mover
          : Object.values(row.mapping).includes(names[k]),
      )
    )
  })
  const toggles = tests
    .map(([k, [lab, desc]]) =>
      ctx.button(
        'rlEdit',
        `<span>${lab}<small>${desc}</small></span><b>${plan.tests.includes(k) ? 'On' : 'Off'}</b>`,
        'plain rlSetting ' + (plan.tests.includes(k) ? 'active' : ''),
        k,
      ),
    )
    .join('')
  const keys = [...new Set([v.five?.key, ...plan.veto].filter(Boolean))]
  return `<div class="rlPaper">${rule('Practice test　 /　 fixed roles')}
 ${
   v.five
     ? `<h3>${v.five.hits} / ${v.five.lasts.length} <em>last picks.</em></h3>
 <p>${pair(v.five.pair)} with ${v.five.commit ? 'a fixed call' : 'a late call'} covers ${v.five.commit ? stock[v.five.commit].hits : stock.hits} before these changes. The tree and its bans stay fixed. <b>${v.five.commit ? v.lineups.filter((f) => f[v.five.commit]?.ready && !f[v.five.commit].lost.length).length : v.complete.length} of ${v.lineups.length} lineups</b> cover every remaining pick after your edits.</p>`
     : '<p>No available lineup.</p>'
 }
 ${toggles}
 <p>These changes affect Cloud9 only. Recheck other lineups if a switch has no effect on this one.</p>
 ${keys.map((k) => ctx.button('rlVeto', `<span>${format(k.split('|'))}</span><b>${plan.veto.includes(k) ? 'Restore' : 'Exclude'}</b>`, 'plain rlSetting', k)).join('')}
 <div class="rlActions">${cta(ctx, 'rlDone', 'Return')}${plain(ctx, 'rlClearRisks', 'Reset these tests')}${v.five ? plain(ctx, 'rlLineups', 'All lineups ' + next) : ''}</div>
 </div>`
}
export function rehearsal(ctx, s, records) {
  if (fifthCase(s.line)) {
    const p = assignment(s)
    if (p && entryDrill(p)) return firstContact(ctx, s, records, p)
  }
  const data = examine(s)
  if (!data)
    return `<section class="rlEmpty">${rule('Practice　 /　 Locked five')}${lead('No <em>eligible call.</em>')}<p>The selected lineup cannot meet the practice settings. Choose a different five or adjust the test.</p><div class="rlActions">${cta(ctx, 'rlPage', 'Last pick', 4)}${plain(ctx, 'rlSettings', 'Review assumptions ' + chevron)}</div></section>`
  const { v, res, script } = data
  const { five } = v
  const n = script.length
  const left = s.plan.budget - n
  const short = left ? count(left, 'slot') + ' unused. ' : ''
  const show = (m) =>
    m === 'shove'
      ? five.side && s.line.trials[five.side.trial].tools.reset.includes('Taliyah')
      : five.mapping.Top === 'Jax' && five.river
  const poster = script
    .map(
      (o) =>
        `<button class="plain rlPrint" data-do="rlDrillLast" data-val="${o.n}" data-face="${o.n}">${face(o.n)}<span>${caps(five.commit && o.condition !== 'gap' ? 'Fixed call' : condition[o.condition])}<b>${title(o.n)}${next}</b></span></button>`,
    )
    .join('')
  const settings = s.plan.tests.length + s.plan.veto.length
  return `<section class="rlProgram rlReps">
 <div class="rlTrail">
 ${plain(ctx, 'rlPage', back + ' Last pick', 4)}
 ${plain(ctx, 'rlLineups', pair(five.pair) + ' ' + chevron)}
 <div class="rlTrailEnd">${plain(ctx, 'rlJournal', count(records.length, 'recorded rep') + ' ' + chevron)}</div></div>
 <div class="rlPortfolio"><div class="rlBrief">
   ${rule(five.commit ? 'Turn 19　 /　 Fixed call' : 'Turn 20　 /　 Rehearsal')}
   ${lead(words[n] + ' <em>' + (n === 1 ? 'test.' : 'tests.') + '</em>')}
   <p aria-live="polite"><b>${brief(v)}</b> ${short}${res.types} of ${res.total} distinct responses in this block.</p>
   <div class="rlConstraint"><span>Scrim limit</span><div class="rlAlternates" role="group" aria-label="Scrim limit">${[1, 2, 3].map((k) => `<button class="plain" data-do="rlBudget" data-val="${k}" aria-pressed="${s.plan.budget === k}">${k}</button>`).join('')}</div></div>
   <div class="rlChecks">
    ${['shove', 'leap']
      .filter(show)
      .map(
        (k) =>
          `<button class="plain rlRisk" data-do="rlRisk" data-val="${k}" aria-pressed="${s.plan.tests.includes(k)}">${flags[k][0]}</button>`,
      )
      .join('')}
    ${plain(ctx, 'rlSettings', ctx.icon('settings', 15) + (settings ? count(settings, 'change') : 'All tests') + ' ' + chevron)}
   </div>
 </div>
 <div class="rlProofArt">
  <div class="rlPrints">${poster}</div>
  <div class="rlProofFooter"><div><strong>${res.count} <i>/</i> ${res.rows.length}</strong><div>${caps('Fixed calls beaten')}${plain(ctx, 'rlScore', 'Why these picks? ' + chevron)}</div></div>${cta(ctx, 'rlHand', 'Coach sheet')}</div></div>
 </div>
 <div class="rlDirections">${script.map((o, i) => `<button class="plain" data-do="rlDrillLast" data-val="${o.n}"><span>${num(i + 1)}</span><b>${heading(o)}</b><span>${o.work}</span>${next}</button>`).join('')}</div>
 ${locked(ctx, s, v)}
 </section>`
}

function firstContact(ctx, s, records, p) {
  const { d, t, last } = p
  const drill = entryDrill(p)
  const faces = drill.starters.map(
    (c, i) =>
      `<div class="rlPrint plain" data-face="${c}">${face(c)}<span>${caps(i ? 'Rep B' : 'Rep A')}<b>${title(c)} first</b></span></div>`,
  )
  return `<section class="rlProgram rlReps rlFirstContact">
 <div class="rlTrail">
  ${plain(ctx, 'rlPage', back + ' On the Rift', 2)}
  ${plain(ctx, 'rlMatch', 'Liquid · ' + format([d.third, d.fourth, last]) + ' ' + chevron)}
  <div class="rlTrailEnd">${plain(ctx, 'rlJournal', count(records.length, 'recorded rep') + ' ' + chevron)}</div>
 </div>
 <div class="rlPortfolio"><div class="rlBrief">
  ${rule('River drill　 /　 ' + pair(t.pair))}
  ${lead('First <em>contact.</em>')}
  <p>${drill.diagnostic ? drill.brief : 'Who can draw Liquid’s first defensive response while the other starter holds? Run both orders with the same setup. Give Yunara a safe entry in each.'}</p>
  <div class="rlChecks">
   <button class="plain rlRisk" data-do="rlRisk" data-val="annie" aria-pressed="${s.plan.tests.includes('annie')}">${flags.annie[0]}</button>
   ${plain(ctx, 'rlSettings', 'Practice assumptions ' + chevron)}
  </div>
  <div class="rlActions">${plain(ctx, 'rlNotes', 'Record matched trials ' + next)}</div>
 </div><div class="rlProofArt">
  <div class="rlPrints">${faces.join('')}</div>
  <div class="rlProofFooter"><div aria-live="polite"><strong>${drill.coverage}</strong><div>${caps('Modeled last picks covered')}</div></div>${cta(ctx, 'rlHand', 'Coach sheet')}</div>
 </div></div>
 <div class="rlDirections">
  ${drill.turns
    .map(
      ([, label, instruction], i) =>
        `<div class="rlFirstCue"><span>${num(i + 1)}</span><b>${label}</b><span>${instruction}</span></div>`,
    )
    .join('')}
  <div class="rlFirstCue"><span>${num(4)}</span><b>Change resources</b><span>${drill.repeat}</span></div>
  <p><b>Stop condition.</b> ${drill.stop}</p>
  ${
    drill.precedent
      ? `<p><b>Public records.</b> ${drill.precedent}
    ${link('https://gol.gg/game/stats/78154/page-fullstats/', 'LYON vs Shopify')} ·
    ${link('https://gol.gg/game/stats/78578/page-fullstats/', 'Nongshim vs Hanwha Life')}</p>`
      : ''
  }
 </div>
 </section>`
}

function entryPack(s) {
  const p = assignment(s)
  if (!p) return null
  const drill = entryDrill(p)
  if (!drill) return null
  const { a, d, enemy, last, t } = p
  const squad = s.data.roles
    .map((r, i) => s.data.players.Cloud9[i] + ' · ' + title(a.mapping[r]))
    .join('　/　')
  const versus = format(s.data.roles.map((r) => enemy.seats[0][r]))
  const drafts = [
    ['Turns 11–12', 'C9 Annie · TL ' + title(d.third)],
    ['Bans 13–16', 'TL first · ' + d.bans.map(title).join(' → ')],
    ['Turns 17–19', 'TL ' + title(d.fourth) + ' · C9 ' + format(t.pair)],
    ['Turn 20 rehearsal', title(last) + ' · legal lasts ' + format(t.lasts)],
  ]
  const caution =
    'Proposed scrim on the June 13, 2026 board with 2027 roles. Model coverage counts legal last picks. ' +
    'Record only visible responses and safe entries. Leave unclear actions unseen. See docs/FIFTH.md.'
  return { ...drill, squad, versus, drafts, caution, changes: inputs(s.plan) }
}

function entryHand(ctx, pack) {
  return `<div class="rlPaper">${rule('Cloud9　 /　 Proposed river drill')}
 <h3>First <em>contact.</em></h3>
 <div class="rlActions">${cta(ctx, 'rlPrint', 'Print or save PDF')}${plain(ctx, 'rlTake', 'Download text ' + next)}${plain(ctx, 'rlLink', 'Copy replay ' + next)}</div>
 <p><b>Cloud9</b> · ${pack.squad}<br><b>Liquid</b> · ${pack.versus}</p>
 ${pack.drafts.map(([k, v]) => `<div class="rlProofRow"><span>${k}</span><b>${v}</b></div>`).join('')}
 <p><b>${pack.signal}.</b> ${pack.changes}.</p>
 ${pack.turns.map(([k, , v]) => `<h4>${k}</h4><p>${v}</p>`).join('')}
 <h4>Change resources</h4><p>${pack.repeat}</p>
 <h4>Stop condition</h4><p>${pack.stop}</p>
 ${pack.precedent ? `<h4>Public records</h4><p>${pack.precedent}</p>` : ''}
 <p>${pack.caution}</p>
 </div>`
}

function entryPaper(pack) {
  return `<article id="coachSheet" class="rlPrintPage">
 <div class="sheetbrand"><span><img src="${asset('mark.svg')}" alt=""> MĒTIS</span><small>Cloud9 × Team Liquid　 /　 Game 03　 /　 Scrim proposal</small></div>
 <div class="sheethead"><h2>First <em>contact.</em></h2><div><b>${pack.coverage}</b>　<small>Modeled lasts covered</small></div></div>
 <p><b>Cloud9</b> · ${pack.squad}<br><b>Liquid</b> · ${pack.versus}</p>
 <div class="rlPrintDraft">${pack.drafts.map(([k, v]) => `<div><small>${k}</small><b>${v}</b></div>`).join('')}</div>
 <p>${pack.changes}.</p>
 <div class="sheetkey"><small>Matched trials　 /　 Lower river</small><small>Fixed five　 /　 Patch 26.11</small></div>
 ${pack.turns.map(([k, , v]) => `<section class="rlPrintCard"><h3>${k}</h3><p>${v}</p></section>`).join('')}
 <section class="rlPrintGuide"><h3>Change resources</h3><p>${pack.repeat}</p><p><b>Stop condition.</b> ${pack.stop}</p>
 ${pack.precedent ? `<p><b>Public records.</b> ${pack.precedent}</p>` : ''}</section>
 <section class="sheetNotes"><small>Observed answer / Yunara entry</small><div></div><div></div></section>
 <div class="sheetend"><div class="sheetSign"><span>Staff call</span><span>Keep</span><span>Retest</span><span>Drop</span><span>Initials　 __________</span></div>
 <p>${pack.caution}</p></div>
 </article>`
}
export function drillScore(ctx, s) {
  const { res, script, v } = examine(s)
  const names = script.map((o) => o.n)
  return `<div class="rlPaper">${rule('Stress test　 /　 ' + count(res.tested, 'set') + ' compared')}
 <h3>${res.count} of ${res.rows.length} <em>fixed calls.</em></h3>
 <p>We search every set of up to ${count(s.plan.budget, 'last pick')}. Test a gap first if there is one. Then maximize the number of different responses on <b>${pair(v.five.pair)}</b>. Each row below is a possible scrim.</p>
 <p>For ties we prefer picks that defeat more distinct fixed instructions across all lineups, then fewer scrims. Remaining ties use the displayed pick order. Collisions earn no credit.</p>
 ${res.options.map((o) => `<div class="rlProofRow">${plain(ctx, 'rlDrillLast', champ(o.n) + ' ' + next, o.n)}<span>${condition[o.condition]}${names.includes(o.n) ? ' · Selected' : ''}</span><b>${o.ruled.length} beaten</b></div>`).join('')}
 <p>The block exposes ${res.count} different fixed instructions to a legal counterexample. Two picks can beat the same instruction. Each is counted once across the block. This measures test coverage, never scrim outcomes.</p>
 <div class="rlActions">${plain(ctx, 'rlLineups', 'All lineups ' + next)}</div></div>`
}

function pack(s) {
  const d = s.line,
    { v, res, script } = examine(s)
  const f = v.five
  const squad = s.data.roles
    .map((r, i) => s.data.players.Cloud9[i] + ' · ' + title(f.mapping[r]))
    .join('　 /　 ')
  const draft = [
    ['11 / 12', 'C9 ' + title(d.opener) + ' · TL ' + title(d.third)],
    ['13–16', 'TL first · ' + d.bans.map(title).join(' → ')],
    ['17–19', 'TL ' + title(d.fourth) + ' · C9 ' + pair(f.pair)],
    ['Assumptions', sourceNames[d.case] + ' · ' + count(d.locks.length, 'series lock')],
  ]
  const rules = caption(d.case) + ' ' + inputs(s.plan) + '.'
  const policy = (f.commit ? 'Call before the last pick. ' : '') + brief(v)
  const coverage = `${f.hits} / ${f.lasts.length}`
  const details = `${count(s.plan.budget, 'scrim')} available. Test ${res.types} of ${res.total} distinct responses. These picks beat ${res.count} of ${res.rows.length} eligible fixed instructions across the available lineups.`
  const groups = ['river', 'side', 'gap'].flatMap((m) => {
    const names = res.options.filter((o) => m === (o.condition === 'gap' ? 'gap' : o.mode)).map((o) => o.n)
    return names.length ? [(modeTitle[m] || 'Stop') + ' · ' + format(names)] : []
  })
  const film = script.some(({ n }) => pastFor(s, n)?.annotated)
    ? 'Film prompt · TL vs Shopify, April 11 G2, 27:06–27:16. Change the angle of K’Sante’s arrival. Different lineups. Liquid won.'
    : ''
  const pin = s.wall && script.some(({ n }) => canPin(d, f.mapping, n)) ? wallNote(s.wall) : ''
  const caution =
    'Model only. Game 3 on June 13, 2026 with announced 2027 rosters. Check all cooldowns and paths on your patch. For preparation off stage. No observed outcomes or win estimates.'
  return { squad, draft, script, policy, rules, coverage, details, groups, caution, film, pin }
}
export function drillHand(ctx, s) {
  const entries = fifthCase(s.line) && entryPack(s)
  if (entries) return entryHand(ctx, entries)
  const { squad, draft, script, policy, rules, coverage, details, groups, caution, film, pin } = pack(s)
  return `<div class="rlPaper">
 ${rule('Cloud9　 /　 Game 03　 /　 Last pick')}
 <h3>${coverage} <em>covered.</em></h3>
 <div class="rlActions">${cta(ctx, 'rlPrint', 'Print or save PDF')}${plain(ctx, 'rlTake', 'Download text ' + next)}${plain(ctx, 'rlLink', 'Copy replay ' + next)}</div>
 <p><b>${policy}</b><br>${squad}</p>
 ${draft.map(([k, v]) => `<div class="rlProofRow"><span>${k}</span><b>${v}</b></div>`).join('')}
 <p>${rules}</p>
 ${script.map((o, i) => `<h4>${num(i + 1)}　${heading(o)}</h4><p>${o.work}</p>`).join('')}
 ${film ? `<p>${film}</p>` : ''}${pin ? `<p>${pin}</p>` : ''}
 <h4>Liquid last</h4>
 <p>${groups.join('<br>')}</p>
 <p>${details}</p>
 <p>${caution}</p>
 </div>`
}
export function drillText(s) {
  const entries = fifthCase(s.line) && entryPack(s)
  if (entries) {
    return [
      'MĒTIS    /    CLOUD9 × TEAM LIQUID    /    FIRST CONTACT',
      entries.signal,
      'Cloud9   ' + entries.squad,
      'Liquid   ' + entries.versus,
      ...entries.drafts.map(([k, v]) => k + '   ' + v),
      entries.changes,
      '',
      ...entries.turns.map(([k, , v]) => k + '   ' + v),
      entries.repeat,
      entries.stop,
      entries.precedent,
      '',
      entries.caution,
      'Replay fragment   ' + route(s),
    ].join('\n')
  }
  const { squad, draft, script, policy, rules, coverage, details, groups, caution, film, pin } = pack(s)
  return [
    'MĒTIS    /    CLOUD9 × TEAM LIQUID    /    LAST PICK',
    'June 13 draft on patch 26.11. Legal final picks covered   ' + coverage,
    ...draft.map((d) => d.join('   ')),
    'History through turn 16   ' + format([...s.line.prefix, s.line.opener, s.line.third, ...s.line.bans]),
    rules,
    '',
    squad,
    policy,
    ...groups,
    '',
    details,
    ...script.flatMap((o, i) => ['', num(i + 1) + '   ' + heading(o), o.work]),
    '',
    ...(pin ? [pin, ''] : []),
    ...(film ? [film, 'https://www.youtube.com/watch?v=Ay2SUAxvr8o&t=2204s', ''] : []),
    caution,
    'See docs/LAST_CALL.md for the rules and counterexamples. Staff notes stay in the journal.',
    'Replay fragment   ' + route(s),
  ].join('\n')
}
export function drillPaper(s) {
  const entries = fifthCase(s.line) && entryPack(s)
  if (entries) return entryPaper(entries)
  if (!exerciseView(s).five?.can.length) return ''
  const { squad, draft, script, policy, rules, coverage, details, groups, caution, film, pin } = pack(s)
  let figure = ''
  if (pin && script.length <= 2) {
    const w = s.wall
    const reset = w.angle !== 0 || w.move !== 0
    const first = { ...w, angle: 0, move: 0, radius: reset ? w.radius : w.radius ? 0 : 70 }
    figure = `<section class="rlInkPair">
    ${inkPlate(inspectCrossing(first), (reset ? 'Straight' : 'Test') + ' ±' + first.radius)}
    ${inkPlate(inspectCrossing(w), 'Drill ±' + w.radius)}
    <p>Solid dot · target　 /　 Diamond · end of push　 /　 Dashed circle · Poppy’s possible starts</p></section>`
  }
  return `<article id="coachSheet" class="rlPrintPage ${script.length > 2 || pin ? 'dense' : ''}">
 <div class="sheetbrand"><span><img src="${asset('mark.svg')}" alt=""> MĒTIS</span><small>Cloud9 × Team Liquid　 /　 Game 03　 /　 Scrim proposal</small></div>
 <div class="sheethead"><h2>The last <em>pick.</em></h2><div><b>${coverage}</b>　<small>Covered</small></div></div>
 <p>${squad}</p>
 <div class="rlPrintDraft">${draft.map(([k, v]) => `<div><small>${k}</small><b>${v}</b></div>`).join('')}</div>
 <p>${rules}</p>
 <div class="sheetkey"><small>Liquid last → Cloud9 call</small><small>Fixed five　 /　 Patch 26.11</small></div>
 ${script.map((o, i) => `<section class="rlPrintCard"><h3>${num(i + 1)}　${heading(o)}</h3><p>${o.work}</p></section>`).join('')}
 <section class="rlPrintGuide"><h3>${policy}</h3><p>${groups.join('　 /　 ')}</p><p>${details}</p>${film ? `<p>${film}</p>` : ''}${pin ? `<p>${pin}</p>` : ''}</section>
 ${figure}
 <div class="sheetend"><div class="sheetSign"><span>Staff call</span><span>Keep</span><span>Retest</span><span>Drop</span><span>Initials　 __________</span></div>
 <p>${caution} See docs/LAST_CALL.md.</p></div>
 </article>`
}
