// A four-ban rehearsal. The score is the count of first bans for which
// there exists a reply that survives every legal second Liquid ban.
import { pressureStudy } from './relay-pressure.js'
import {
  count,
  phrase,
  title,
  champ,
  face,
  rule,
  lead,
  caps,
  cta,
  plain,
  back,
  next,
  chevron,
  sourceNames,
} from './relay-ui.js'
const digits = (n) => n.toLocaleString('en-US')
const deadlines = { early: 'Before last', late: 'After last' }
const goals = { reserve: 'Save for 16', deny: 'Out by 16', open: 'Any ban' }
const targetName = ({ intent, target }) =>
  intent === 'open' ? 'Any covered ban' : title(target) + (intent === 'reserve' ? ' at 16' : ' out by 16')
const other = (p) => (p.when === 'early' ? 'late' : 'early')
const words = (p) =>
  p.intent === 'open'
    ? 'keep an answer'
    : p.intent === 'reserve'
      ? 'keep the ' + title(p.target) + ' ban'
      : 'deny ' + title(p.target)
const detail = (p) =>
  p.intent === 'open'
    ? 'Any turn-16 ban can pass. A plan must still answer every legal draft.'
    : p.intent === 'reserve'
      ? 'Keep ' +
        title(p.target) +
        ' available through turn 15. We count only histories where neither side has removed that champion.'
      : 'Take ' +
        title(p.target) +
        ' out on either ban. If Liquid removes the pick, Cloud9 still needs a covered finish.'
const view = (p) => {
  const forced = p.oracle?.length === 0
  const lost = p.total - p.test[p.when]
  if (!p.live.length && forced)
    return [
      'No way<br><em>through.</em>',
      'Even knowing Liquid will ban ' +
        title(p.a) +
        ' and ' +
        title(p.c) +
        ', no turn-14 response can ' +
        words(p) +
        '. ' +
        (p.final.length === 1
          ? 'Here, only a ' + title(p.repair) + ' ban keeps a call.'
          : p.final.length
            ? 'Change the target or give up the ban.'
            : 'Change an earlier action or revisit the rules.'),
    ]
  if (!p.live.length)
    return [
      'The ban<br><em>breaks.</em>',
      title(p.c) +
        ' takes away the plan after our ' +
        title(p.b) +
        ' ban. ' +
        (p.blind.length
          ? 'At turn 14 we can still ' + words(p) + ' against every reply.'
          : 'Every turn-14 choice has a counter. Liquid can wait to see ours.'),
    ]
  if (!p.pass)
    return [
      'Another<br><em>choice.</em>',
      title(p.d) +
        ' misses the target. ' +
        count(p.live.length, 'legal ban') +
        (p.live.length === 1 ? ' works' : ' work') +
        ' against every supported fourth and last here.',
    ]
  if (p.counter)
    return [
      p.traps.length === 1 ? 'One<br><em>counter.</em>' : 'They can<br><em>answer.</em>',
      p.traps.length === 1
        ? 'Liquid can still stop us. After ' +
          title(p.a) +
          ' and ' +
          title(p.b) +
          ', only one reply takes away the ' +
          (p.intent === 'open' ? 'plan' : title(p.target) + ' ban') +
          '.'
        : title(p.c) +
          ' lets us ' +
          words(p) +
          '. Replace it with ' +
          title(p.counter) +
          ' and the same plan fails. ' +
          p.traps.length +
          ' replies' +
          ' at turn 15 break this line.',
    ]
  if (p.plan?.check && p.b === p.plan.first(p.a) && p.plan.last(p.prefix) === p.d)
    return [
      'Read<br><em>' + title(p.plan.check) + '.</em>',
      'Ban ' +
        title(p.target) +
        ' first. If already gone, ban ' +
        title(p.plan.backup) +
        '. At 16 take ' +
        title(p.plan.no[0]) +
        ' before ' +
        title(p.plan.no[1]) +
        '. Reverse that order if ' +
        title(p.plan.check) +
        ' is banned.',
    ]
  if (p.safe)
    return [
      'Every<br><em>reply.</em>',
      title(p.b) +
        ' at 14 keeps a way to ' +
        words(p) +
        ' against all ' +
        (p.total - 2) +
        ' replies. ' +
        (lost
          ? count(lost, 'other first ban') + (lost === 1 ? ' stops' : ' stop') + ' us earlier.'
          : 'We can answer every first ban by adapting our own.'),
    ]
  return [
    'One<br><em>line.</em>',
    'This order works. Inspect the earlier choices before making a commitment.',
  ]
}
const focus = {
  Annie: [81, 23],
  Gragas: [59, 21],
  Kennen: [76, 27],
  Pantheon: [49, 22],
  Poppy: [68, 20],
  "K'Sante": [30, 20],
  Maokai: [63, 38],
  Taliyah: [83, 17],
  Sylas: [58, 28],
  'Xin Zhao': [48, 32],
  Gnar: [74, 32],
  Jax: [62, 38],
  Ambessa: [62, 31],
  Ezreal: [61, 31],
  Vi: [67, 24],
}
function banner(p, n, i) {
  const [x, y] = focus[n] || [58, 30]
  const role = i % 2 ? 'C9' : 'TL'
  const state =
    i === 3
      ? p.pass
        ? 'holds'
        : 'breaks'
      : i === 2 && p.traps.includes(n)
        ? 'breaks'
        : i === 1 && p.safe
          ? 'holds'
          : ''
  const marker =
    i === 3
      ? p.pass
        ? 'Holds'
        : 'Miss'
      : i === 2
        ? p.traps.includes(n)
          ? 'Counter'
          : 'Reply'
        : i === 1
          ? p.safe
            ? 'Covers all'
            : 'At risk'
          : 'Opener'
  const label = 13 + i + ' · ' + role + ' ban'
  return `<button class="plain rlBanner ${state}" data-do="rlCounterPick" data-val="${i}" aria-label="Change ${label}, ${title(n)}, ${marker}">
  <span class="rlBanRole">${label}</span>
  <span class="rlStandard" style="--cx:${x}%;--cy:${y}%">
   <span class="rlSilk">${face(n)}</span>
   <svg viewBox="0 0 150 332" preserveAspectRatio="none" aria-hidden="true"><path d="M1 2H149V284L75 330L1 284Z"/><path d="M6 8H144V280L75 323L6 280Z"/><path d="M-5 13L6 1L17 13L6 25ZM133 13L144 1L155 13L144 25ZM70 299L75 291L80 299L75 307Z"/></svg>
   <b style="--name:${Math.min(15, 120 / n.length)}cqw">${title(n)}</b>
  </span>
  <span class="rlBanState">${marker} ${chevron}</span></button>`
}
function instructions(ctx, p) {
  const { plan } = p
  const featured = p.intent === 'reserve' && p.target === 'Pantheon'
  const pick = (at, n, label = 'Try ' + title(n)) => cta(ctx, 'rlCounterSet', label, at + '|' + n)
  const answer = () => cta(ctx, 'rlCounterOpen', p.covered ? 'Play the draft' : 'See the failure')
  const change = () =>
    plain(
      ctx,
      'rlCounterGoal',
      (featured ? 'Deny Poppy' : 'Try Pantheon') + ' ' + next,
      featured ? 'deny|Poppy' : 'reserve|Pantheon',
    )
  const slot = p.oracle?.[0]
  if (!p.pass) {
    if (p.live.length) return [pick(3, p.live[0], 'Use ' + title(p.live[0])), change()]
    if (p.repair && p.intent !== 'open')
      return [
        cta(ctx, 'rlCounterSave', 'Ban ' + title(p.repair), p.repair),
        plain(ctx, 'rlCounterOpen', 'See the failure ' + next),
      ]
    if (p.blind.length) return [pick(1, p.blind[0]), change()]
    if (p.test.finals(p.prefix, other(p)).length)
      return [cta(ctx, 'rlCounterWhen', 'Wait one pick', other(p)), change()]
    if (slot) return [pick(1, slot), plain(ctx, 'rlCounterOpen', 'See the failure ' + next)]
    return [answer(), change()]
  }
  if (p.counter) return [pick(2, p.counter), change()]
  if (plan?.check && p.b === plan.first(p.a)) {
    const flip = p.prefix.includes(plan.check) ? 'Kennen' : plan.check
    if (!p.prefix.includes(flip))
      return [pick(2, flip), plain(ctx, 'rlCounterOpen', 'Play the draft ' + next)]
  }
  return [answer(), change()]
}
export function pressure(ctx, s) {
  const p = pressureStudy(s),
    [big, why] = view(p)
  const rules = !!p.plan?.check
  return `<section class="rlPressure">
  <div class="rlTrail">${plain(ctx, 'rlCounterExit', back + ' Decision clock')}
   ${plain(ctx, 'rlCounterTargets', targetName(p) + ' ' + chevron)}
   <div class="rlTrailEnd">${plain(ctx, 'rlClockRules', ctx.icon('settings', 16) + sourceNames[s.line.case] + ' ' + chevron)}</div>
  </div>
  <div class="rlPressureStage">
   <div class="rlPressureCopy">
    ${rule('Bans 13–16　 /　 ' + deadlines[p.when])}
    <div aria-live="polite" aria-atomic="true">${lead(big)}<p>${why}</p></div>
    <div class="rlTimeActions">${instructions(ctx, p).join('')}</div>
    <div class="rlTimeModel">${plain(ctx, 'rlCounterProof', rules ? 'Why reverse? ' + chevron : 'How rare is this? ' + chevron)}
       ${rules ? plain(ctx, 'rlCounterRule', (s.line.case === 'pin-top' ? 'Remove top flex' : 'Let Poppy flex') + ' ' + next, s.line.case === 'pin-top' ? 'pin' : 'pin-top') : plain(ctx, 'rlCounterTargets', 'All targets ' + next)}</div>
   </div>
   <div class="rlPennants">${s.line.bans.map((n, i) => banner(p, n, i)).join('')}</div>
  </div>
  <div class="rlFirstBans">
    <div>${caps('Cloud9’s aim')}${plain(ctx, 'rlCounterTargets', targetName(p) + ' ' + chevron)}</div>
    <div>${caps('Liquid’s first ban')}<b>${p.total} possibilities</b></div>
    ${Object.entries(deadlines)
      .map(
        ([k, name]) =>
          `<button class="plain" aria-pressed="${k === p.when}" data-do="rlCounterWhen" data-val="${k}">${caps(name)}<b>${p.test[k]} <i>/ ${p.total}</i></b></button>`,
      )
      .join('')}
    <div>${plain(ctx, 'rlCounterProof', 'What counts? ' + chevron)}</div>
  </div>
 </section>`
}

function scoreRows(ctx, p, intent) {
  const test = (n) => p.book.forTarget(n, intent)
  const rows = p.book.enemy.map(test).sort((a, b) => b.late - a.late || b.early - a.early)
  return rows
    .map(
      (t) =>
        `<button data-do="rlCounterGoal" class="plain rlAimRow" data-val="${intent}|${t.name}" aria-pressed="${t.name === p.target && p.intent === intent}">${champ(t.name)}<span>${t.early}</span><b>${t.late}</b>${next}</button>`,
    )
    .join('')
}
export function targets(ctx, s, display) {
  const p = pressureStudy(s)
  const intent = goals[display] ? display : p.intent
  const open = p.book.forTarget('', 'open')
  const n = p.book.available.length - (intent === 'reserve' ? 1 : 0)
  return `<div class="rlPaper">${rule('Turn 12　 /　 Cloud9 objectives')}
  <h3>Whom to <em>deny?</em></h3>
  <div class="rlGoalKeys">${Object.entries(goals)
    .map(
      ([k, m]) =>
        `<button class="plain" data-do="rlCounterTargets" aria-pressed="${k === intent}" data-val="${k}">${m}</button>`,
    )
    .join('')}</div>
  <p>${intent === 'reserve' ? 'Use the last ban on this champion. Assume nobody has taken it away earlier.' : intent === 'deny' ? 'Keep the champion out of Liquid’s hands. Count a ban by either side, on either turn.' : 'Give up the named target. Any two bans can work if they leave a plan against every finish.'}</p>
  <p>For how many of <b>${n} first bans</b> can we still meet the objective against every reply? Compare declaring a map call before and after Liquid’s last pick. Pick a row to try the line.</p>
  <div class="rlAimRow head"><span>Target</span><span>Before</span><span>After</span><span></span></div>
  ${intent === 'open' ? `<button class="plain rlAimRow" data-do="rlCounterGoal" data-val="open|Pantheon"><span>Any ban</span><span>${open.early}</span><b>${open.late}</b>${next}</button>` : scoreRows(ctx, p, intent)}
  <p>Named targets are the ${p.book.enemy.length} champions in Liquid’s role-complete finishes. A start count describes the evidence for the pick. It never weights a reply.</p>
 </div>`
}
export function counterPick(ctx, s, i) {
  const p = pressureStudy(s)
  const n = s.line.bans[i]
  const earlier = s.line.bans.slice(0, i)
  if (i === 3 && p.intent === 'reserve') return targets(ctx, s, 'reserve')
  const pool = (i === 3 ? p.book.available : p.test.eligible).filter((x) => !earlier.includes(x))
  const test = p.test
  const passing = (k) =>
    i === 0
      ? test.firsts(k)
      : i === 1
        ? test.seconds(p.a, k)
        : i === 2
          ? pool.filter((x) => test.finals([p.a, p.b, x], k).length)
          : test.finals(p.prefix, k)
  const early = passing('early'),
    late = passing('late')
  const live = p.when === 'early' ? early : late
  const text = [
    'Can we give one answer at 14 that survives every legal turn 15?',
    'Can this choice at 14 stand up to every reply at 15?',
    'Will any turn-16 ban still meet the objective if Liquid takes this away?',
    'Does this ban meet the objective and leave us an answer to every supported fourth and last?',
  ][i]
  const sorted = pool
    .slice()
    .sort(
      (a, b) =>
        (Number(early.includes(b)) - Number(early.includes(a)) ||
          Number(late.includes(b)) - Number(late.includes(a))) * (i % 2 ? 1 : -1) ||
        Number(p.book.used.includes(b)) - Number(p.book.used.includes(a)),
    )
  return `<div class="rlPaper">${rule((i % 2 ? 'Cloud9' : 'Liquid') + '　 /　 Turn ' + (13 + i))}
   <h3>${live.length} / ${pool.length} <em>hold.</em></h3>
   <p>${text} The objective is to ${words(p)}. This count uses the call <b>${deadlines[p.when].toLowerCase()}</b>.</p>
   <p>${i % 2 ? 'Cloud9 wants a hold.' : 'Liquid can choose a gap.'} Each column evaluates the same ban. Later bans may change.</p>
   <div class="rlAimRow head"><span>Ban</span><span>Before</span><span>After</span><span></span></div>
   ${sorted.map((c) => `<button class="plain rlAimRow" data-do="rlCounterSet" data-val="${i}|${c}" aria-pressed="${c === n}">${champ(c)}<span>${early.includes(c) ? 'Holds' : 'Gap'}</span><b>${late.includes(c) ? 'Holds' : 'Gap'}</b>${next}</button>`).join('')}
 </div>`
}
const sampleNames = (arr) =>
  arr.length ? (arr.length > 4 ? count(arr.length, 'choice') : phrase(arr)) : 'None'
export function counterProof(ctx, s) {
  const p = pressureStudy(s),
    { book, test, plan, when } = p
  const totalHistories = book.available.length * (book.available.length - 2)
  const [x, y] = ['early', 'late'].map((k) => book.unweighted(p.prefix, k).length)
  const occur = book.distribution.get(x + '|' + y)
  const lost = test.eligible.filter((n) => !test.firsts(when).includes(n))
  const label = plan?.check ? 'The switch' : 'The counter'
  return `<div class="rlPaper">${rule(label + '　 /　 Bans 13–16')}
 <h3>${test[when]} / ${p.total} <em>openings.</em></h3>
 <p>${detail(p)} Decide the map call ${deadlines[when].toLowerCase()}. The lineup always locks before the final pick.</p>
 <p>Liquid goes first. We see their ban and choose one response. Liquid sees our answer before banning again. Only then do we choose our last ban. Every supported final draft must leave at least one call.</p>
 ${[
   ['First bans that stop us', sampleNames(lost)],
   ['Our safe replies to ' + title(p.a), sampleNames(p.blind)],
   ['Counters after ' + title(p.b), sampleNames(p.traps)],
   ['Our answers now', sampleNames(p.live)],
 ]
   .map(
     ([k, v], i) =>
       `<div class="rlProofRow">${plain(ctx, 'rlCounterPick', k + ' ' + next, i)}<b>${v}</b></div>`,
   )
   .join('')}
 ${p.oracle?.length === 0 ? `<p>Keep Liquid’s two bans. We also tried all ${p.total - 2} intervening choices with the second ban known in advance. None could ${words(p)}.</p>` : ''}
 ${
   plan?.check
     ? `<h4>One name reverses the priority</h4>
 <p>Ban ${title(p.target)} at 14. If gone, take ${title(plan.backup)}. Across ${digits(totalHistories)} reachable histories, try every pair of Liquid targets as final priorities. Test a fixed order first, then reverse it when one champion appears in the three prior bans.</p>
 <p>${count(plan.plans.length, 'rule')} passed this search. First available of ${plan.no.map(title).join(' → ')}. If ${title(plan.check)} was banned, use ${plan.yes.map(title).join(' → ')}. If both are gone, any remaining ban works.</p>
 <p>${p.b === plan.first(p.a) && p.d === (plan.last(p.prefix) || p.d) ? 'This line follows the rule.' : 'You have edited the line. Reapply the rule to use it.'} Even a covered rule can fail if the underlying champion roles or engage tools change.</p>
 <div class="rlActions">${cta(ctx, 'rlCounterGoal', 'Use the rule', p.intent + '|' + p.target)}${plain(ctx, 'rlClockRules', 'Challenge a role ' + next)}</div>`
     : ''
 }
 <h4>How often does the dial change?</h4>
 <p>Ignore the target for this check. For these first three bans the number of covered final bans goes from <b>${x} to ${y}</b>. That exact count appears on <b>${digits(occur)} of ${digits(book.total)}</b> ordered prefixes. Waiting adds a choice on ${digits(book.more)}.</p>
 <p>${book.used.length} champions occur in a role-complete finish. ${book.extra.length} others only occupy a ban. Solve ${digits(book.classes)} distinct sets and restore the number of ways to name and order each set. Each legal sequence counts once. This is a stress test with no pick frequencies or win estimates.</p>
 <div class="rlActions">${plain(ctx, 'rlCounterTargets', 'All targets ' + next)}${plain(ctx, 'rlClockRules', 'Change a rule ' + next)}</div>
 </div>`
}
