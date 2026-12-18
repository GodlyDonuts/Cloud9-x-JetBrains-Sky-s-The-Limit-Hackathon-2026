import { link } from './proof.js'
import { portrait } from './map.js'

const number = (n) => n.toLocaleString('en-US')
const health = (d, v) => {
  if (!v) return '0'
  if (v < d.units) return '<1'
  if (v % d.units === 0) return number(v / d.units)
  return '≈' + number(Math.round(v / d.units))
}
const left = (d, v) => health(d, v).replace('<', '&lt;')
const units = (d, v) => (v / d.units).toLocaleString('en-US', { maximumFractionDigits: 2 })
const stack = (k) => (k === 2 ? 'Two drakes' : 'Soul point')
const tier = (key) => (key ? number(key) + ' Smite' : 'No Smite')
const small = (t) => `<span class="inLabel">${t}</span>`
const model = (d) => d.soul.paths[0]
function onlyOrder(d) {
  if (d.soul.paths.length !== 2 || !d.soul.clear) return null
  const safe = d.soul.paths.find((p) => p.state === 'clear')
  const open = d.soul.paths.find((p) => p.state === 'open')
  if (!open) return null
  const [a, b] = safe.order
  const hit = safe.steps[1].units
  const after = hit ? `leaves ${units(d, hit)} HP before ${b}` : 'kills the drake'
  return `${a} first ${after}. ${b} first gives Vi a Smite window. Verify the ${number(d.settings.rend)} Rend in a two-drake test.`
}

export function judgement(d) {
  const p = model(d)
  if (p.state === 'before')
    return [
      'Setup already lethal',
      'Replay the preceding damage. The two finishing actions arrive too late to test access.',
    ]
  if (p.state === 'short')
    return [
      'Damage short',
      `The same actions leave ${health(d, d.soul.left)} HP even if Cloud9 resolves everything first.`,
    ]
  const single = onlyOrder(d)
  if (single) return ['One order passes at these inputs', single]
  if (p.state === 'open')
    return [
      'Vi can answer',
      `Vi can Smite after ${p.reply === 'Setup' ? 'the setup' : p.reply}, before Cloud9’s next hit.`,
    ]
  return [
    'Clears one check',
    d.settings.access && d.settings.enemy
      ? 'The assumed order skips the opposing Smite window. Verify the actual timing, vision and other enemy burst.'
      : 'The total is lethal under the stated exclusion. Verify what keeps Vi off the objective.',
  ]
}

function plot(d) {
  const { settings: t, hp } = d
  const meter = (branch, k) => {
    const q = k === 2 ? 1 : d.rate / d.units
    const applies = d.available * q
    const fixed = t.fixed
    const smite = t.smite
    const blocks = [
      ['Hits', applies],
      ['Pet or true', fixed],
      ['Smite', smite],
      ['Left', branch.left / d.units],
    ]
    let pos = 0
    const paint = blocks
      .map(([name, n], i) => {
        const span = Math.max(0, Math.min(hp - pos, n))
        pos += span
        if (!span) return ''
        return `<span class="inColor${i}" style="width:${(100 * span) / hp}%" title="${name} · ${number(Math.round(n))}"></span>`
      })
      .join('')
    return `<div class="inScale">
         <div class="inLine"><div><strong>${stack(k)}</strong> <small>${k === 2 ? '30' : '45'}% reduction</small></div><b class="${branch.left ? 'inGap' : ''}">${branch.left ? left(d, branch.left) + ' HP left' : branch.surplus >= d.units ? left(d, branch.surplus) + ' excess' : 'Lethal total'}</b></div>
         <div class="inBlocks" aria-hidden="true">${paint}</div>
         <div class="inSum">${number(Math.round(applies))} from hits${fixed ? ' + ' + number(fixed) + ' true' : ''} + ${tier(smite)}</div>
        </div>`
  }
  return `<div class="inPlot">
      <div class="inRule"><div>${small('Derived test　/　Same burst')}<h2>${number(hp)} <em>HP</em></h2></div>
        <div class="inKey">${[
          ['Hits', 0],
          ['Other true', 1],
          ['Smite', 2],
          ['HP left', 3],
        ]
          .filter((v) => v[1] !== 1 || t.fixed)
          .map(([v, i]) => `<span><i class="inColor${i}"></i>${v}</span>`)
          .join('')}</div>
      </div>
      ${meter(d.baseline, 2)}${meter(d.soul, 3)}
      <p>${t.damage === d.basis && !t.lost ? 'Start with exactly enough for two drakes.' : 'Use the same two-drake inputs at soul point.'} At soul point the same hits deal <b>21.4% less</b>. Smite stays fixed. Bars stop at zero HP. This is a rehearsal, with Cloud9 resolving first.</p>
    </div>`
}

function decision(d, ctx) {
  const { button, icon } = ctx
  const { settings: t, soul: a } = d
  const path = model(d)
  let title, body, cta
  if (path.state === 'short') {
    title = `${left(d, a.left)} HP <em>left.</em>`
    body = `To finish on soul point, the two-drake test needs ${number(a.target)} from physical and magic hits. That’s ${number(a.short)} more than the credited amount.`
    cta = button('inRaise', 'Add ' + number(a.short) + ' damage ' + icon('arrow', 18), 'inPrimary')
  } else if (onlyOrder(d)) {
    title = 'One order passes <em>at this HP.</em>'
    body = onlyOrder(d)
    cta = button('inStress', 'Test a 1 HP change ' + icon('arrow', 18), 'inPrimary', 1)
  } else if (path.state === 'open') {
    const i = path.steps.findIndex((v) => v.after === path.reply)
    title = 'Enough damage. <em>Vi can answer.</em>'
    body = `After ${path.reply === 'Setup' ? 'the setup' : path.reply}, the drake has ${units(d, path.steps[i].units)} HP. A ready ${number(t.enemy)} Smite can take it before ${path.order[i] === 'Smite' ? 'Blaber can Smite' : 'Tactical can Rend'}.`
    cta = button('inAccess', 'Test with Vi denied ' + icon('arrow', 18), 'inPrimary', '0')
  } else if (path.state === 'before') {
    title = 'Already <em>lethal.</em>'
    body =
      'The setup alone kills the drake. We cannot judge access before those hits. Start at higher HP or lower the setup.'
    cta = button('inSettings', 'Edit the burst ' + icon('arrow', 18), 'inPrimary')
  } else {
    title = 'Passes <em>this check.</em>'
    body = judgement(d)[1]
    cta = d.precision.probes.length
      ? button('inStress', 'Vary the starting HP ' + icon('arrow', 18), 'inPrimary', 1)
      : button('inPractice', 'Set up two trials ' + icon('arrow', 18), 'inPrimary')
  }
  return `<div class="inPaper inAnswer" aria-live="polite">
     ${small('Model　/　' + (t.access ? (t.enemy ? 'Vi can Smite' : 'No KC Smite') : 'Vi denied'))}
     <h2>${title}</h2>
     <p>${body}</p>
     ${cta}
     ${path.state === 'open' && d.minimumLast && !t.rend ? button('inEdge', 'Try a ' + number(d.minimumLast) + ' Rend instead ' + icon('arrow', 14), 'plain inSkip', d.minimumLast) : button('inBaseline', icon('reset', 14) + ' Reset to the two-drake limit', 'plain inSkip')}
  </div>`
}

function pathTest(d, ctx) {
  const p = d.soul,
    t = d.settings
  const preferred = t.rend && !t.lost
  const strip = (x) =>
    `<div class="inPath">${x.steps
      .map(
        (step, i) => `<div class="${step.after === x.reply ? 'inVulnerable' : ''}">
      ${small(i ? step.after : 'After setup')}
      <strong>${units(d, step.units)} <em>HP</em></strong>
      <span>${x.reply === step.after ? 'Vi can Smite' : step.units ? 'Remaining' : 'Lethal'}</span>
   </div>`,
      )
      .join('<span aria-hidden="true">→</span>')}</div>`
  const edge = t.rend === d.minimumLast
  const action = d.minimumLast
    ? ctx.button(
        'inEdge',
        (edge
          ? 'Test one less · ' + number(d.minimumLast - 1)
          : 'Test a final Rend of ' + number(d.minimumLast)) +
          ' ' +
          ctx.icon('arrow', 15),
        'plain',
        edge ? d.minimumLast - 1 : d.minimumLast,
      )
    : ''
  return `<div class="inChecks">
     <div>${small('After setup　/　Three drakes')}
       <h2>When can <em>Vi reply?</em></h2>
       <p>${t.access && t.enemy && !d.precision.bands.length && t.smite && t.smite <= t.enemy && !t.rend ? 'For a last Smite to kill, the drake must already be in Vi’s lethal range. Moving the same damage earlier can’t fix that. Deny her access or measure a bigger single hit.' : 'Give Cloud9 the setup. Let Vi use one ready Smite between the last hits or after them. Equal HP is enough. No priority for a simultaneous cast.'}</p>
       ${ctx.button('inFormula', 'Check the math ' + ctx.icon('arrow', 16), 'plain')}
     </div>
     <div>
       ${p.paths.map(strip).join('')}
       <p>${d.minimumLast ? `If Cloud9 uses Smite first, the last Rend needs at least <b>${number(d.minimumLast)}</b> of the two-drake total to skip Vi’s window. Check whether that single hit is even possible.` : t.frame ? 'No new Rend is credited after Tactical dies.' : !t.access ? 'Vi is assumed out of reach. A knockup alone cannot guarantee this.' : !t.enemy ? 'No KC Smite is credited. Enemy burst remains possible.' : t.lost ? 'Rend is withdrawn. Remove any other missed carry damage from the setup.' : preferred ? 'Rend is included only if Tactical survives, has spears and can cast.' : 'No separate Rend is assumed. Other burst and simultaneous hits are outside this test.'}</p>
       ${action}
       ${d.precision.probes.length ? ctx.button('inStress', 'Vary starting HP ' + ctx.icon('arrow', 15), 'plain inSecond', 1) : ''}
     </div>
   </div>`
}
export function modelView(d, ctx) {
  const { button, icon } = ctx
  const { settings: t } = d
  const sample = (i, v) =>
    `<button class="plain" data-do="inSample" data-val="${i}" aria-pressed="${t.frame === i}">${v}</button>`
  return `<div class="inCommands">
     <div>${sample(0, '34:05 · Vi reviving')}${sample(1, '34:16 · Kalista down')}<small>Switching resets inputs</small></div>
     <span>${button('inSettings', icon('settings', 16) + ' Edit assumptions', 'plain')}${button('inFormula', 'Method', 'plain')}</span>
   </div>
   <div class="inSpread inComparison">${plot(d)}${decision(d, ctx)}</div>
   <div class="inBottom">
     <div>${button('inSettings', number(d.available) + ' from hits · ' + tier(t.smite) + ' · ' + (t.access ? tier(t.enemy) + ' for KC' : 'Vi denied') + ' ' + icon('settings', 15), 'plain')}</div>
     <div>${button('inFrame', 'View film notes', 'plain', t.frame === 1 ? 3 : 1)}${button('inPractice', 'Practice the call ' + icon('arrow', 16), 'plain')}</div>
   </div>
   ${pathTest(d, ctx)}`
}

const field = (name, title, n, max) =>
  `<label>${title}<input type="number" min="0" step="1" max="${max}" required inputmode="numeric" id="in-${name}" value="${n}"></label>`
const smite = (key, c, label, v) =>
  `<label><span>${portrait(c)} ${label}</span><select id="in-${key}">${[1400, 1000, 600, 0].map((t) => `<option value="${t}" ${v === t ? 'selected' : ''}>${tier(t)}</option>`).join('')}</select></label>`
export function settings(d, ctx) {
  const t = d.settings
  return `<div class="inNotes">
  ${small('Assumptions　/　' + d.clock + ' · ' + number(d.hp) + ' HP')}
  <p>Enter whole HP from a controlled test with <b>two prior drakes</b>. Start above the damage total so overkill doesn’t hide part of the hit. The initial example assumes full Smites and just enough damage to finish.</p>
  <div class="inInputs">
    ${field('damage', 'Physical + magic, including any Rend', t.damage, t.frame ? 20000 : 40000)}
    ${field('fixed', 'Other true damage, excluding Smite', t.fixed, d.hp)}
    ${smite('smite', 'Wukong', 'Blaber', t.smite)}
    ${smite('enemy', 'Vi', 'Yike', t.enemy)}
    ${!t.frame ? field('rend', 'Of the first amount, final Rend alone', t.rend, 20000) : ''}
    ${!t.frame ? `<label class="inCheck"><input type="checkbox" id="in-lost" ${t.lost ? 'checked' : ''}> Remove this Rend from the finish</label>` : ''}
    <label class="inCheck"><input type="checkbox" id="in-access" ${t.access ? 'checked' : ''}> Vi can see the drake and Smite between actions</label>
  </div>
  <p>${t.frame ? 'Tactical was down at this checkpoint. Give no credit for a new Rend.' : 'Keep Rend at zero to group all hits into setup. Check a specific last hit only if Tactical can cast. A lost Rend does not remove other attacks automatically.'}</p>
  <p class="inMessage" role="alert"></p>
  <div class="row">${ctx.button('inApply', 'Recompute', 'primary')}${ctx.button('inFormula', 'Read the assumptions', 'plain')}</div></div>`
}
export function readInputs(d) {
  const values = { frame: d.settings.frame }
  for (const key of ['smite', 'enemy', 'damage', 'fixed', 'rend', 'access', 'lost']) {
    const el = document.querySelector('#in-' + key)
    if (!el) continue
    if (el.type === 'number' && !el.reportValidity()) return null
    values[key] = el.type === 'checkbox' ? el.checked : Number(el.value)
  }
  if (values.rend > values.damage) {
    document.querySelector('.inMessage').textContent =
      'Final Rend must be part of the physical and magic amount.'
    return null
  }
  if (values.damage - (values.lost ? values.rend : 0) > 20000) {
    document.querySelector('.inMessage').textContent = 'Use at most 20,000 damage after any Rend removal.'
    return null
  }
  return values
}
export function formula(d, ctx) {
  return `<div class="inNotes">
   ${small('Conditional model　/　Patch 26.20')}
   <h3>Two drakes to three.</h3>
   <p>${link('https://www.leagueoflegends.com/en-us/news/game-updates/patch-26-1-notes/', 'Riot’s rules')} give the drake 30% damage reduction against a team with two prior drakes, 45% with three. True damage, including Smite, is unaffected. ${link('https://www.leagueoflegends.com/en-us/news/game-updates/league-of-legends-patch-26-20-notes/', 'Worlds patch')}</p>
   <div class="inEquation"><span>Damage in a two-drake test</span><b>${number(d.available)} × 55/70 = ${units(d, d.available * d.rate)} HP</b><span>Plus ${number(d.settings.fixed)} other true damage and ${number(d.settings.smite)} Smite.</span></div>
   <p>At soul point the same physical and magic damage sources must do <b>27.3% more</b> to land the same amount. The defense stats, champion stats and target health are held fixed. A dragon at another level needs a fresh measurement.</p>
   <p>Use damage already measured against the dragon with two stacks. ${link('https://wiki.leagueoflegends.com/en-us/Kalista', 'Rend')} already takes the epic-monster penalty in that number. Do not halve it again. The live spear count is unknown.</p>
   <h3>Give Vi one action.</h3>
   <p>The setup is granted to Cloud9. With access on, Vi may Smite once at any later positive health at or below her tier. The model checks each cast order. It has no client ticks, cooldowns, movement, simultaneous packets, other enemy damage or priority rule. Setup that already killed the drake stays unevaluated.</p>
   <h3>Which starting HP works?</h3><p>Let P be every hit before the final one, F the final hit and E the opposing Smite. For an uninterrupted finish we need <b>P + E &lt; HP ≤ P + F</b>. Positive damage means that all earlier gaps must be at least as large. The upper end is hardest to finish. The lower end is easiest to steal. We test the same order at every health. A higher single hit can widen the interval. More early damage just moves it.</p><p>The ± controls are hypothetical starting-health differences. One extra point of early true damage has the same effect here as starting one HP lower. No probability or broadcast error range is implied.</p>
   <p>All comparisons use exact fractions. Display values round. The reported 3,716 and 1,802 are observer readings. The actual damage, spell tier, access and timing are unknown. Recheck the model in practice. See <code>docs/INFERNAL.md</code>.</p>
   ${ctx.button('inSettings', 'Edit the test ' + ctx.icon('arrow', 16), 'primary')}
   </div>`
}

// Keep one order for the whole interval. The other order is still available on the comparison.
export function stressView(d, radius, ctx) {
  const { button, icon } = ctx
  const { precision, settings: t } = d
  const options = precision.probes
  const { cases, required } = options.find((p) => p.radius === radius)
  const answer = precision.bands.find((b) => b.order.join() === 'Smite,Rend')
  const survives = answer && answer.radius >= radius
  const one = answer && answer.radius === 0 && answer.high === answer.low
  const reason = () => {
    if (!answer) return 'There is no whole starting HP where Smite into Rend passes this check.'
    if (one)
      return (
        'The order passes only at ' +
        number(answer.low) +
        ' HP. More damage early lets Vi in. Less leaves the drake alive.'
      )
    return (
      'This order works from ' +
      number(answer.low) +
      ' to ' +
      number(answer.high) +
      ' whole HP. The same starting health must satisfy both limits.'
    )
  }
  function point(v, i) {
    const step = v.steps.find((p) => p.after === 'Smite')
    const progress = step?.units ?? 0
    const result = v.steps.at(-1).units
    const headline = {
      before: 'Setup lethal',
      clear: v.steps.length === 3 ? 'Pass' : 'Smite kills',
      short: 'Short',
      open: 'Exposed',
    }[v.state]
    const mark =
      v.state === 'before'
        ? 'Unknown'
        : v.reply === 'Setup'
          ? 'Vi before Smite'
          : v.reply === 'Smite'
            ? 'Vi can Smite'
            : v.reply
              ? 'Vi after Rend'
              : step?.units
                ? 'Beyond Vi'
                : 'Smite kills'
    return `<div class="inProbe inProbe-${v.state}">
        ${small(['−' + radius + ' HP', 'Reference', '+' + radius + ' HP'][i])}
        <strong>${number(v.hp)}</strong><div class="inMeasure"><i></i></div>
        <b>${headline}</b><div class="inHandoff">${step ? units(d, progress) + ' HP' : '—'}</div>
        <span>${mark}</span>
        <span>${result ? units(d, result) + ' HP left' : '0 HP left'}</span></div>`
  }
  const text = required
    ? `For ±${radius} HP, the smallest two-drake total is <b>${number(required.damage)}</b> from hits, with at least <b>${number(required.rend)}</b> in one final Rend at that total. Measure before giving credit.`
    : 'The lower endpoint is already too close to Vi’s threshold after Smite alone. Keep her out or change the finish.'
  return `<div class="inCommands">
       <div>${button('inBack', icon('arrow', 15) + ' Back to the comparison', 'plain inReverse')}</div>
       <span>${button('inSettings', icon('settings', 16) + ' Edit assumptions', 'plain')}${button('inFormula', 'Method', 'plain')}</span>
     </div>
     <div class="inSpread inComparison">
       <section class="inPlot inStress">
         <div class="inRange">${small('Starting HP　/　Soul point')}
          <div role="group" aria-label="Starting health tolerance">${options.map((p) => `<button class="plain" data-do="inStress" data-val="${p.radius}" aria-pressed="${p.radius === radius}">±${p.radius}</button>`).join('')}</div>
         </div>
         <div class="inProbes">${cases.map(point).join('')}</div>
         <p><b>Smite → Rend.</b> Middle values show HP after Smite. Vi can take any positive value up to ${number(t.enemy)}. Final HP assumes she waits. These variations test a model, with no estimate of the observer’s error.</p>
       </section>
       <section class="inPaper inAnswer" aria-live="polite">
         ${small('One order　/　±' + radius + ' HP')}
         <h2>${survives ? 'Passes the <em>range.</em>' : one ? 'One HP <em>either way.</em>' : 'The gap <em>reopens.</em>'}</h2>
         <p>${reason()}</p>
         ${button('inAccess', 'Test with Vi denied ' + icon('arrow', 17), 'inPrimary', '0')}
         ${button('inPractice', 'Plan the rehearsal ' + icon('arrow', 14), 'plain inSkip')}
       </section>
     </div>
     <div class="inBottom"><p>${number(t.damage)} physical and magic at two drakes, including ${number(t.rend)} Rend. Plus ${number(t.fixed)} other true and ${tier(t.smite)}.</p>
        ${button('inFormula', 'Check the math ' + icon('arrow', 16), 'plain')}</div>
     <div class="inChecks inBound">
       <div>${small('Calibration　/　Theoretical minimum')}<h2>What would <em>hold?</em></h2></div>
       <div><p>${text}</p>
        ${required && (t.rend !== required.rend || t.damage !== required.damage) ? button('inCalibrate', 'Try those inputs ' + icon('arrow', 15), 'plain', radius) : button('inSettings', 'Use measured values ' + icon('arrow', 15), 'plain')}</div>
     </div>`
}
