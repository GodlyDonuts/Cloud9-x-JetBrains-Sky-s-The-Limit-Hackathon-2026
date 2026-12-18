import {
  champ,
  icon,
  caps,
  face,
  rule,
  lead,
  title,
  pair,
  count,
  next,
  back,
  chevron,
  plain,
  cta,
  unique,
  format,
  sourceNames,
  modeTitle,
} from './relay-ui.js'
import { calls, flags, hit, unit, bits, witness, blank, optimize } from './relay-budget.js'

const integer = (n) => n.toLocaleString('en-US')
export function current(s) {
  return optimize(s.line.sheet, s.data.counts, s.plan)
}
export function label(s, m) {
  return s.data.roles
    .map((r) => m[r])
    .filter((n) => ![...s.line.picks.F, s.line.opener].includes(n))
    .map(title)
    .join(' + ')
}
export function tryCard(s, op, c, r = null) {
  const row = op.cards[c]
  if (!row) return null
  const mode = r || (row.side ? 'side' : 'river')
  const pool = op.fourths.filter((n, i) => hit(row[mode], i))
  const fourth = ['Jax', 'Gragas', s.line.fourth].find((n) => pool.includes(n)) || pool[0]
  const slot = op.fourths.indexOf(fourth)
  return { seat: witness(row, mode, slot), mode, fourth, slot }
}

function pitch(s, res) {
  const n = res.fourths.length,
    blocked = unique(res.missing.map((x) => x[0])),
    filters = s.plan.tests,
    used = res.cards.length
  if (!n)
    return [
      'No <em>finish.</em>',
      'No Liquid fourth leaves a role-complete last. Loosen a pool restriction or change the bans before drawing conclusions.',
    ]
  if (!used)
    return [
      'No <em>cover.</em>',
      'No available lineup covers a full Liquid last-pick set under these assumptions. Try restoring a player or changing the draft.',
    ]
  const m = res.cards[0].mapping
  const flat = used < s.plan.budget
  const zero = blocked.length === 0
  const hold = modeTitle[res.missing[0]?.[1]]
  const missing = blocked.length === 1 ? title(blocked[0]) : ''
  if (zero && res.dual === n)
    return [
      'Both <em>open.</em>',
      'All ' + n + ' Liquid fourths have a response that keeps the river and side calls on the same five.',
    ]
  if (zero)
    return [
      'Both <em>open.</em>',
      'Either call is available after all ' +
        n +
        ' Liquid fourth picks. ' +
        (res.dual
          ? res.dual + ' let Cloud9 change calls with the same five.'
          : 'Changing calls requires a different finish.'),
    ]
  if (flat)
    return [
      'Save a <em>slot.</em>',
      'Stop at ' +
        count(used, 'lineup') +
        '. An extra lineup adds no coverage. ' +
        (filters.includes('shove') && res.missing.every((c) => c[1] === 'side')
          ? 'The side call is exposed after ' + count(blocked.length, 'fourth pick') + ' with Shove spent.'
          : 'Test the remaining gaps before booking more practice.'),
    ]
  if (missing && res.missing.length === 2 && res.dual === n - 1)
    return [
      'Train <em>' + title(m.Top) + '.</em>',
      pair([m.Top, m.Jungle]) +
        ' can play both calls into ' +
        (n - 1) +
        ' of ' +
        n +
        ' Liquid fourth picks. The exception is Liquid taking ' +
        missing +
        ' first.',
    ]
  if (missing && res.missing.length === 1)
    return [
      'One <em>gap.</em>',
      'Liquid can take ' +
        missing +
        ' fourth. ' +
        hold +
        ' is the only uncovered call. ' +
        (s.plan.budget === 2
          ? 'Change the priority to test the trade-off.'
          : 'Check the other call before spending more time.'),
    ]
  if (filters.includes('shove') && res.missing.every((c) => c[1] === 'side'))
    return [
      'Shove <em>spent.</em>',
      count(blocked.length, 'fourth pick') +
        ' can still expose the four. Check each missing exit before adding another top.',
    ]
  return [
    res.dual ? 'Two <em>calls.</em>' : 'Split <em>duties.</em>',
    count(bits(res.river), 'river option') +
      ' and ' +
      count(bits(res.side), 'side option') +
      ' across ' +
      n +
      ' Liquid fourths. ' +
      (res.dual
        ? res.dual + ' let the same five do both.'
        : 'No fourth lets this menu keep both calls on a single lineup.'),
  ]
}
function composition(ctx, s, res) {
  if (!res.cards.length)
    return `<div class="rlNoLineups">${rule('Current restrictions')}${plain(ctx, 'rlSettings', 'Review assumptions ' + chevron)}${plain(ctx, 'rlPage', 'Reopen the tree ' + next, 1)}</div>`
  const one = res.cards.length === 1
  const frames = one
    ? s.data.roles
        .map((r) => [r, res.cards[0].mapping[r]])
        .filter(([role, n]) => ![...s.line.picks.F, s.line.opener].includes(n))
        .map(([r, n]) => [0, n, r])
    : res.cards.map((c, i) => [i, c.mapping.Top, 'Top'])
  return `<div class="rlProofArt">
  <div class="rlPrints ${one ? 'one' : ''}">${frames
    .map(([i, n, r]) => {
      const card = res.cards[i],
        m = card.mapping
      const label = one
        ? s.data.players.Cloud9[s.data.roles.indexOf(r)]
        : [bits(card.river) ? 'River' : '', bits(card.side) ? 'Side' : ''].filter(Boolean).join(' + ')
      const sub = one ? label : label + ' · ' + title(m.Jungle)
      return `<button class="plain rlPrint" data-do="rlDrill" data-val="${i}" data-face="${ctx.esc(n)}">${face(n)}<span class="srOnly">Rehearse ${pair([m.Top, m.Jungle])} on the Rift · </span>
     <span>${caps(sub)}<b>${title(n)} ${next}</b></span></button>`
    })
    .join('')}</div>
 <div class="rlProofFooter"><div><strong>${res.covered} <i>/</i> ${res.cells}</strong><div>${caps('Calls covered')}${plain(ctx, 'rlScore', 'See the count ' + chevron)}</div></div>
 ${cta(ctx, 'rlHand', 'Coach sheet')}</div></div>`
}
function cell(ctx, s, res, i, mode, index) {
  const mixed = !mode
  const n = res.fourths[i]
  const candidates = res.cards.flatMap((r, k) => (mode && hit(r[mode], i) ? [k] : []))
  const stamp = mixed ? icon(n) : candidates.length ? candidates.map((k) => `<i>${k + 1}</i>`).join(' ') : '×'
  const tip = mixed
    ? title(n) + ' fourth'
    : title(n) +
      ' · ' +
      modeTitle[mode] +
      ' · ' +
      (candidates.length ? candidates.map((k) => label(s, res.cards[k].mapping)).join(' or ') : 'Gap')
  return `<button class="plain rlMark ${mixed ? 'foe' : candidates.length ? 'hit' : 'miss'}" data-do="rlCell" data-val="${i}|${mode || ''}" aria-label="${mixed ? '' : candidates.length ? candidates.map((k) => k + 1).join(' ') + ' · ' : '× '}${tip}" tabindex="${mixed && i === 0 ? 0 : -1}">${stamp}<span aria-hidden="true" class="rlTip ${index < 3 ? 'start' : index >= res.fourths.length - 3 ? 'end' : ''}">${tip}</span></button>`
}
function matrix(ctx, s, res) {
  if (!res.fourths.length) return ''
  return `<div class="rlCoverage">
  <div class="rlStandfirst"><div>${plain(ctx, 'rlScore', 'Liquid fourth ' + chevron)}
    <span>${count(res.rows.length, 'eligible lineup')}　 /　 ${res.dual} of ${res.fourths.length} keep the same five</span></div>
    <div class="rlAssignments">${res.cards.map((c, i) => plain(ctx, 'rlDrill', `<i>${i + 1}</i> ${label(s, c.mapping)}`, i)).join('')}</div></div>
  <div class="rlMatrix" style="--cols:${res.fourths.length}" role="group" aria-label="Liquid fourth by Cloud9 call. Use arrow keys to move, Enter to inspect.">
   ${[null, ...calls].map((m, row) => `<div class="rlAxisRow"><span>${m ? modeTitle[m] : 'Liquid'}</span>${res.fourths.map((n, i) => cell(ctx, s, res, i, m, i)).join('')}</div>`).join('')}
  </div>
  <div class="rlKeyBottom"><span>Numbers match lineups. ${res.missing.length ? 'Select × to investigate a gap.' : 'Every call has a lineup.'}</span>${plain(ctx, 'rlSettings', 'Adjust assumptions ' + next)}</div>
 </div>`
}
export function prep(ctx, s, records) {
  const res = current(s)
  const [header, body] = pitch(s, res)
  const choice = (key, value, text, selected) =>
    `<button data-do="${key}" data-val="${value}" aria-pressed="${selected}" class="plain">${text}</button>`
  return `<section class="rlProgram">
 <div class="rlTrail">
 ${plain(ctx, 'rlPage', back + 'The Rift', 2)}
 ${plain(ctx, 'rlBoard', sourceNames[s.line.case] + ' · ' + pair([s.line.opener, s.line.third]) + ' ' + chevron)}
 <div class="rlTrailEnd">${plain(ctx, 'rlJournal', count(records.length, 'recorded rep') + ' ' + chevron)}</div></div>
 <div class="rlPortfolio">
  <div class="rlBrief">
   ${rule('Practice budget　 /　 Model')}
   ${lead(header)}
   <p aria-live="polite">${body}</p>
   <div class="rlConstraint"><span>Lineup limit</span><div class="rlAlternates" role="group" aria-label="Lineup limit">${[1, 2, 3].map((n) => choice('rlBudget', n, n, s.plan.budget === n)).join('')}</div></div>
   <div class="rlConstraint"><span>Break ties for</span><div class="rlAlternates" role="group" aria-label="Preferred call">${calls.map((k) => choice('rlPrefer', k, k === 'river' ? 'River' : 'Side', s.plan.priority === k)).join('')}</div></div>
   <div class="rlChecks">${['shove', 'split']
     .filter((k) =>
       s.line.sheet.entries.some((e) =>
         k === 'shove'
           ? e.mode === 'side' && e.credits.includes('Taliyah')
           : e.holder && e.holder === e.mover,
       ),
     )
     .map(
       (k) =>
         `<button class="plain rlRisk" data-do="rlRisk" data-val="${k}" aria-pressed="${s.plan.tests.includes(k)}">${flags[k][0]}</button>`,
     )
     .join(
       '',
     )}${plain(ctx, 'rlSettings', ctx.icon('settings', 15) + (s.plan.tests.length + s.plan.veto.length ? count(s.plan.tests.length + s.plan.veto.length, 'change') : 'All tests') + ' ' + chevron)}</div>
  </div>
  ${composition(ctx, s, res)}
 </div>
 ${matrix(ctx, s, res)}
 </section>`
}
export function settingsDialog(ctx, s) {
  const res = current(s),
    p = s.plan
  const base = optimize(s.line.sheet, s.data.counts, { ...blank(), budget: p.budget, priority: p.priority })
  const toggles = Object.entries(flags)
    .map(([k, [label, desc]]) =>
      ctx.button(
        'rlEdit',
        `<span>${label}<small>${desc}</small></span><b>${p.tests.includes(k) ? 'On' : 'Off'}</b>`,
        'plain rlSetting ' + (p.tests.includes(k) ? 'active' : ''),
        k,
      ),
    )
    .join('')
  const names = res.cards.map((c) => unit(c.mapping))
  const withheld = [...new Set([...p.veto, ...names])]
  return `<div class="rlPaper">${rule('Sensitivity　 /　 Turns 17–20')}
 <h3>${res.covered} / ${res.cells} <em>calls.</em></h3>
 <p>With the original assumptions this budget covers ${base.covered} calls after these same four bans. Change only Cloud9’s practice permissions below. The draft tree keeps its own rules.</p>
 ${toggles}
 <p>Test one lost job, then combine failures. Repeated engages, terrain and spell timing still need a live drill. A switch has no effect if no eligible finish uses the job.</p>
 ${
   withheld.length
     ? `<h4>Unavailable lineups</h4><p>Exclude a recommended five to see the next best plan.</p>
 ${withheld.map((k) => ctx.button('rlVeto', `<span>${format(k.split('|'))}</span><b>${p.veto.includes(k) ? 'Restore' : 'Exclude'}</b>`, 'plain rlSetting', k)).join('')}`
     : ''
 }
 <div class="rlActions">${cta(ctx, 'rlDone', 'Apply to rehearsal')}${plain(ctx, 'rlClearRisks', 'Reset these tests')}</div>
 </div>`
}
export function scoreDialog(ctx, s) {
  const res = current(s)
  return `<div class="rlPaper">${rule('Full enumeration　 /　 After turn 16')}
 <h3>${res.covered} <em>of ${res.cells}.</em></h3>
 <p>Count each Liquid fourth pick twice, once for river and once for side. Each call requires one role assignment that answers every legal last pick without changing the plan. An unplayable last earns no credit.</p>
 ${res.stats.map((r) => `<div class="rlProofRow"><b>${count(r.size, 'lineup')}</b><span>${integer(r.tested)} tested · ${integer(r.tied)} at best coverage</span><b>${r.covered} / ${res.cells}</b></div>`).join('')}
 <p>First maximize total coverage, then ${s.plan.priority === 'side' ? 'side' : 'river'} coverage, then the number of fourths with both calls on one lineup. Prefer fewer lineups, fewer different junglers and more top starts in the stricter window. Break remaining ties alphabetically by role assignment.</p>
 <p>All fourths have equal weight. A lineup is one set of five champions assigned to players. The budget measures lineups, without estimating scrim count, training time or win probability.</p>
 ${res.cards.map((c, i) => `<details><summary>${i + 1}　${format(s.data.roles.map((r) => c.mapping[r]))}</summary><p>${calls.map((m) => modeTitle[m] + ' · ' + (format(res.fourths.filter((n, j) => hit(c[m], j))) || 'None')).join('<br>')}</p><p>Frog played ${title(c.mapping.Top)} top ${c.senior} times in the stricter 2026 sample.</p>${plain(ctx, 'rlDrill', 'Rehearse on map ' + next, i)}</details>`).join('')}
 ${res.missing.length ? `<p>Missing calls</p>${res.missing.map(([n, m]) => ctx.button('rlCell', champ(n) + modeTitle[m] + next, 'plain rlTestMid', res.fourths.indexOf(n) + '|' + m)).join('')}` : ''}
 </div>`
}
export function cellDialog(ctx, s, value) {
  const res = current(s)
  const [i, mode] = value.split('|'),
    index = +i
  const n = res.fourths[index],
    filtered = mode ? [mode] : calls
  const examples = filtered
    .map((m) => {
      const which = res.cards.filter((c) => hit(c[m], index))
      const possible = res.rows.filter((c) => hit(c[m], index))
      const opts = which.length
        ? which
        : possible
            .slice()
            .sort((a, b) => b.senior - a.senior)
            .slice(0, 3)
      const buttons = opts
        .map((c) =>
          ctx.button(
            'rlPlayCell',
            champ(c.mapping.Top) +
              champ(c.mapping.Jungle) +
              `<span>${title(c.mapping.Mid)} mid</span>` +
              next,
            'plain rlTestMid',
            i + '|' + m + '|' + res.rows.indexOf(c),
          ),
        )
        .join('')
      return `<section class="rlCellBlock">${caps(modeTitle[m] + '　 /　 ' + (which.length ? 'Covered' : 'Gap'))}
    <p>${which.length ? 'Practice this response.' : possible.length ? count(possible.length, 'eligible lineup') + ' outside this budget. Test an alternative before increasing the limit.' : 'No eligible five covers this call through every last pick. Try changing a practice test or the bans.'}</p>${buttons}</section>`
    })
    .join('')
  return `<div class="rlPaper">${rule('Liquid　 /　 Turn 17')}
 <h3>${title(n)} <em>fourth.</em></h3>
 ${examples}
 <div class="rlActions">${plain(ctx, 'rlOpenEnd', 'Review original draft rules ' + next, n + '|' + mode)}${plain(ctx, 'rlSettings', 'Adjust assumptions ' + chevron)}</div>
 </div>`
}
