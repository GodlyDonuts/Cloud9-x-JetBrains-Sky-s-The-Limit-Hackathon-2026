import { pinPlate, plateAngle } from './relay-scope.js'
import { presetPin, inspectCrossing, markAngle, markUnits, gauges } from './relay-cross.js'
import { rule, lead, plain, back, next, chevron, redo, cta, link } from './relay-ui.js'
import { pastFor } from './relay-recall.js'
import { assignment } from './relay-rift.js'

export function adjustWall(state, action) {
  const v = inspectCrossing(state)
  if (action === 'restore') return v.remedy || state
  if (action === 'reset') return presetPin()
  if (action === 'exact') return v.precise || state
  return { ...state, radius: +action }
}
const plateTitle = (v) => {
  const { state, worst, spot, holds, remedy } = v
  const n = worst.id
  const threat = worst.initialContact
    ? n +
      ' starts inside the contact band. Test the cast first. It could displace the target before Poppy acts.'
    : worst.contact
      ? 'Poppy can push ' +
        n +
        ' into Weaver’s Wall after <b>' +
        Math.round(worst.contact.distance) +
        ' of 400</b> units.'
      : n + ' would be on the wrong side of the wall. Keep both players on the upper side.'
  if (!remedy && !holds) return ['Hold the<br><em>wall.</em>', threat, 'Try a different setup.']
  if (holds)
    return [
      'Both<br><em>clear.</em>',
      n +
        ' has the least room at this angle. Even the worst push leaves <b>' +
        worst.cushion.toFixed(1) +
        ' units</b> beyond the band.',
      'Miss the aim by 2° and both still clear by at least ' +
        (Math.floor(v.allowance * 10) / 10).toFixed(1) +
        ' units.',
    ]
  if (remedy.move > state.move)
    return [
      'Hold the<br><em>wall.</em>',
      !v.safeIntervals.length
        ? 'No angle in the 28° opening keeps both players clear. ' + threat
        : 'An exact angle can keep both clear, but leaves too little room for a 2° error.',
      'Move both back ' +
        (remedy.move - state.move) +
        ' units and aim ' +
        markAngle(remedy.angle) +
        ' to leave room for a 2° miss.',
    ]
  if (v.safe)
    return [
      'Too<br><em>close.</em>',
      n +
        ' clears the band by <b>' +
        worst.cushion.toFixed(1) +
        ' units</b>. A 2° miss could cost the margin or put the wall outside the opening.',
      'Aim ' + markAngle(remedy.angle) + ' to protect the 25-unit margin for both.',
    ]
  const start = spot.safe && state.radius ? 'At the center, both clear. Near the edge, ' : ''
  return [
    'Our wall.<br><em>Their pin.</em>',
    start + threat,
    (v.precise && v.precise.move === state.move ? markAngle(v.precise.angle) + ' gives 25 units. ' : '') +
      'Aim ' +
      markAngle(remedy.angle) +
      ' to allow a 2° miss.',
  ]
}
const actions = (ctx, v) => {
  const [heading, words, hint] = plateTitle(v)
  const {
    state: { radius, move },
    remedy,
  } = v
  const primary = remedy
    ? cta(
        ctx,
        'rlWallEdit',
        remedy.move > move ? 'Step back +' + (remedy.move - move) : 'Aim ' + markAngle(remedy.angle),
        'restore',
      )
    : v.holds && radius < 250
      ? cta(ctx, 'rlWallEdit', radius === 0 ? 'Lose sight ±70' : 'Test ±250', radius === 0 ? 70 : 250)
      : cta(ctx, 'rlPage', 'Plan practice', 3)
  const secondary =
    radius > 0
      ? plain(ctx, 'rlWallEdit', 'Spot Poppy ' + next, '0')
      : plain(ctx, 'rlWallEdit', 'Reset ' + redo, 'reset')
  return `${lead(heading)}<p>${words}</p><p class="rlWallHint">${hint}</p>
 <div class="rlWallActions">${primary}${secondary}</div>`
}
const readings = (v) =>
  v.targets
    .map(
      (
        r,
        i,
      ) => `<button class="plain" data-do="rlWallWatch" data-val="${i}" aria-pressed="${v.state.watch === i}">
 <span>${r.id}</span><b class="${r.cushion <= 0 ? 'danger' : r.cushion < 25 ? 'thin' : ''}">${markUnits(r.cushion)}</b></button>`,
    )
    .join('')

const measure = (k, n) => (k === 'angle' ? markAngle(n) : k === 'move' ? n + ' u' : '±' + n + ' u')
const knob = ([key, [label, min, max, step]], state) => `<label class="rlWallKnob">
 <span>${label}<b data-reading="${key}">${measure(key, state[key])}</b></span>
 <input type="range" id="rlKnob-${key}" aria-label="${label}" aria-valuetext="${measure(key, state[key])}" data-wall="${key}" value="${state[key]}" min="${min}" max="${max}" step="${step}">
 </label>`
export function wall(ctx, s) {
  const p = assignment(s)
  const w = s.wall || presetPin()
  const v = inspectCrossing(w)
  const prior = pastFor(s, p.last)?.annotated
  return `<section class="rlWall">
 <div class="rlTrail">${plain(ctx, 'rlPage', back + ' The Rift', 2)}
 ${plain(ctx, 'rlWallProof', 'Heroic Charge × Weaver’s Wall ' + chevron)}
 <div class="rlTrailEnd">${plain(ctx, 'rlWallEdit', redo + ' Reset drill', 'reset')}</div></div>
 <div class="rlWallRoom">
 <div class="rlWallType">
 ${rule('Synthetic　 /　 Wall test')}
 <div class="rlWallSignal" aria-live="polite" aria-atomic="true">${actions(ctx, v)}</div>
 <div class="rlWallIndex">${plain(ctx, 'rlWallProof', 'Read the geometry ' + chevron)}${plain(ctx, 'rlWallTrial', 'Test in client ' + chevron)}</div>
 </div>
 <div class="rlWallLens">
 <div class="rlWallPlate">${pinPlate(v, p.a.mapping)}</div>
 <div class="rlWallVerdict"><span>Worst clearance</span><div role="group" aria-label="Show the worst charge against">${readings(v)}</div><span>Game units</span></div>
 </div>
 </div>
 <div class="rlWallKnobs">${Object.entries(gauges)
   .map((q) => knob(q, w))
   .join('')}</div>
 <div class="rlWallEnd">
 <span>Drag the brass arm or adjust the angle. <b>Static model · Verify on your patch.</b></span>
 <div>${prior ? plain(ctx, 'rlFilm', 'April tape ' + next) : plain(ctx, 'rlLink', 'Copy test ' + next)}${plain(ctx, 'rlPage', 'Plan practice ' + next, 3)}</div>
 </div></section>`
}
// Keep native inputs and the captured pointer alive through a drag.
// Write only the committed state to session history.
export function bindWall(ctx, get, commit) {
  let held, frame
  function change(key, value) {
    const s = get()
    if (!s) return
    const node = document.querySelector('.rlWall')
    if (!node) return
    const w = presetPin({ ...s.wall, [key]: value })
    if (s.wall?.[key] === w[key]) return
    s.wall = w
    const v = inspectCrossing(w)
    const read = node.querySelector(`[data-reading="${key}"]`)
    const control = node.querySelector(`[data-wall="${key}"]`)
    read.textContent = measure(key, w[key])
    control.value = w[key]
    control.setAttribute('aria-valuetext', read.textContent)
    node.querySelector('.rlWallSignal').innerHTML = actions(ctx, v)
    node.querySelector('.rlWallPlate').innerHTML = pinPlate(v, assignment(s).a.mapping)
    node.querySelector('.rlWallVerdict div').innerHTML = readings(v)
  }
  document.addEventListener('input', (e) => {
    if (e.target.matches?.('.rlWall [data-wall]')) change(e.target.dataset.wall, +e.target.value)
  })
  document.addEventListener('change', (e) => {
    if (e.target.matches?.('.rlWall [data-wall]') && get()) commit()
  })
  document.addEventListener('pointerdown', (e) => {
    const node = e.target.closest?.('.rlArmDrag')?.parentElement
    if (!node || !get() || e.button !== 0 || !e.isPrimary) return
    held = e.pointerId
    frame = node.getBoundingClientRect()
    node.setPointerCapture(held)
    change('angle', plateAngle(frame, e))
  })
  document.addEventListener('pointermove', (e) => {
    if (e.pointerId !== held) return
    const node = e.target.closest?.('.rlWallPlate')
    if (node) change('angle', plateAngle(frame, e))
  })
  const stop = (e) => {
    if (e.pointerId !== held) return
    held = undefined
    if (get()) commit()
  }
  for (const name of ['pointerup', 'pointercancel', 'lostpointercapture'])
    document.addEventListener(name, stop)
}
const coordinates = (p) => '(' + [p.x, p.y].map((n) => String(+n.toFixed(1))).join(', ') + ')'
export function wallProof(ctx, s) {
  const v = inspectCrossing(s.wall || presetPin())
  const { input, watch, state } = v
  const first = watch.contact
  const charge = first || watch.witness
  const endpoint = first?.to || charge?.fullPush
  const limit = (n) => (n < 0 ? 'None' : n === 250 ? 'Through 250' : 'Up to ' + n)
  return `<div class="rlPaper">${rule('Synthetic　 /　 Flat ground')}
 <h3>One charge <em>at a time.</em></h3>
 <p>Can either bot player be pushed into an already formed wall? Keep both on its upper side. The hatched strip extends ${state.tolerance} units each way. Touching it fails. The extra 25 units are a staff target.</p>
 <p>Start at Loki (0, 0). Right is positive x, up is positive y. Yeon is at ${coordinates(input.targets[0])} and CoreJJ at ${coordinates(input.targets[1])}. Backstep moves both straight up. The pink circle covers possible Poppy positions within ${state.radius} units of (1200, 400).</p>
 <h4>${watch.id}　 /　 ${markAngle(state.angle)}</h4>
 <p>${charge ? 'Start Poppy at <b>' + coordinates(charge.poppy) + '</b>. Follow the dashed approach to ' + watch.id + '. ' + (first ? (first.distance === 0 ? 'The target starts in the band. The model cannot resolve displacement as the wall forms.' : 'The push reaches the band at ' + coordinates(endpoint) + ' after ' + first.distance.toFixed(1) + ' units.') : 'The full push ends at ' + coordinates(endpoint) + '.') : 'No eligible charge.'} The diamond ends the solid path. Each target has a separate worst case.</p>
 <p>Clearance is the smallest signed distance from the band over the start and the full hypothetical 400-unit push. A negative reading measures how far the hypothetical path violates that boundary. Actual contact can stop it early.</p>
 <div class="rlProofRow"><span>Poppy radius · both clear</span><b>${limit(v.clearThrough)}</b></div>
 <div class="rlProofRow"><span>With a 25-unit margin</span><b>${limit(v.marginThrough)}</b></div>
 <p>Whole-unit limits up to 250 at this exact angle. The cyan arc gives all angles that clear the band for both. The outer mark spans ±2° around your aim. The 28° opening is a drill constraint. The gold ruler continues off the plate to 2,500 units.</p>
 <p>We choose a whole degree near the center of the 25-unit interval and require 2° of error on either side. These are rehearsal targets. ${v.allowance === null ? 'A 2° miss could land outside the opening.' : 'With that error the lower bound is ' + markUnits(v.allowance) + ' units.'}</p>
 ${v.precise ? `<div class="rlActions">${plain(ctx, 'rlWallEdit', 'Try exact aim ' + markAngle(v.precise.angle) + (v.precise.move !== state.move ? ' · back ' + v.precise.move : '') + next, 'exact')}</div>` : ''}
 <details><summary>How we find the worst push</summary>
 <p>Intersect the pink circle with a 475-unit targeting disk around each player. Take every direction from that region through the player, then maximize travel toward the wall. The furthest point is the start or the end of the push. The fan shows all nominal endpoints, including paths that could stop early.</p>
 <p>Every tested path projects between the wall endpoints throughout the opening. Rotating down increases clearance, so binary search finds the 25-unit threshold. Exact aim uses the nearest passing tenth of a degree. Each method increases backsteps in increments of 25 only if needed. Both recheck the result.</p></details>
 <h4>What needs a client test?</h4>
 <p>These are fixed points. We simplify edge targeting to a 475-unit center distance and use a uniform strip in place of wall segments. A possible origin can overlap terrain. No hitboxes, movement, timing, terrain displacement, collision engine, cooldowns or vision. The result leaves the draft test unchanged.</p>
 <p>${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Poppy.json', 'Riot · Poppy E')}　${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Taliyah.json', 'Riot · Taliyah R')}　${link('https://wiki.leagueoflegends.com/en-us/Poppy', '400-unit carry')}</p>
 <p>${link('https://wiki.leagueoflegends.com/en-us/Size', 'Wall chunk · 150 radius')} informs the default band. Exact contact needs testing. A ${link('https://www.mobafire.com/league-of-legends/build/26-21-the-poppy-support-encyclopedia-eleven-years-of-knowledge-613177', 'Poppy specialist')} lists the interaction for both teams. The April game had no Taliyah.</p>
 <div class="rlActions">${plain(ctx, 'rlWallTrial', 'Run the test ' + next)}${plain(ctx, 'rlLink', 'Copy drill ' + next)}</div>
 </div>`
}

export function wallTrial(ctx, s) {
  const v = inspectCrossing(s.wall || presetPin())
  const spot = v.watch.contact || v.watch.witness
  return `<div class="rlPaper">${rule('Custom game　 /　 Proposed controls')}
 <h3>Test the <em>pin.</em></h3>
 <p>Bring Taliyah, ${v.watch.id} and an opposing Poppy to open ground. Record the patch, initial positions, wall state and target HUD. Keep natural terrain out of the push.</p>
 <h4>01　No wall</h4>
 <p>Start Poppy near ${spot ? coordinates(spot.poppy) : '(1200, 400)'}, relative to Loki. Aim through ${v.watch.id} at ${coordinates(v.target)}. Mark the landing point without a wall.</p>
 <h4>02　Add the wall</h4>
 <p>Repeat the same approach after Weaver’s Wall forms at ${markAngle(v.state.angle)}. Check the stun label and second damage hit. Discard the rep if the cast moved anyone.</p>
 <h4>03　Change one thing</h4>
 <p>Keep the players in place and rotate until the charge misses. Then repeat the original cast with the duo one step back. If the stun disagrees with the model, keep the footage and revise the band before using this call.</p>
 <div class="rlActions">${plain(ctx, 'rlLink', 'Copy drill ' + next)}${plain(ctx, 'rlNotes', 'Record a rep ' + next)}</div></div>`
}
