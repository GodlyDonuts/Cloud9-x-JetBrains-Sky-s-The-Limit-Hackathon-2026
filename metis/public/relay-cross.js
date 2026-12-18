// One static exercise in game units, with round inputs chosen for a
// whiteboard. No position is estimated from the footage or the minimap.
import { inspectPin, pinDimensions } from './relay-pin.js'
import { faces } from './relay-recall.js'

const goal = pinDimensions.correctionMargin
export const gauges = {
  angle: ['Wall angle', -140, 140, 1, 0],
  radius: ['Poppy’s position ±', 0, 250, 1, 70],
  move: ['Duo backstep', 0, 250, 25, 0],
  tolerance: ['Contact band ±', 0, 250, 5, 150],
}
export const presetPin = (sample = {}) => {
  const state = { watch: sample.watch === 1 ? 1 : 0 }
  for (const [key, [, low, high, tick, initial]] of Object.entries(gauges)) {
    const n = sample[key]
    state[key] = Number.isSafeInteger(n) && n >= low && n <= high && (n - low) % tick === 0 ? n : initial
  }
  return state
}
export const canPin = (d, mapping, n) =>
  d?.goal === 'react' && !!n && mapping?.Mid === 'Taliyah' && !!d.enemies[n] && faces(d, n, 'Poppy')

export const markAngle = (n) =>
  (n === 0 ? '0' : (n < 0 ? '−' : '+') + (Math.abs(n) / 10).toFixed(n % 10 ? 1 : 0)) + '°'
export const markUnits = (n) =>
  n === 0 ? '0' : (n < 0 ? '−' : '+') + (Math.abs(n) < 0.05 ? '<0.1' : Math.abs(n).toFixed(1))
function setup({ angle, radius, move, tolerance }) {
  return {
    origin: { x: 0, y: 0 },
    poppy: { x: 1200, y: 400 },
    targets: [
      { id: 'Yeon', x: 800, y: 300 + move },
      { id: 'CoreJJ', x: 900, y: 350 + move },
    ],
    gateAngle: 0,
    angle: angle / 10,
    radius,
    tolerance,
  }
}
export const runPin = (state) => inspectPin(setup(state))

// Round the proposed correction toward the retreat side, then CHECK it.
// Find the smallest permitted backstep if no angle alone earns the margin.
export function restorePin(state, run = runPin(state)) {
  if (run.cushion >= goal) return null
  for (let move = state.move; move <= 250; move += gauges.move[3]) {
    const result = move === state.move ? run : runPin({ ...state, move })
    if (!result.correction) continue
    const angle = Math.floor(result.correction.angle * 10)
    const next = { ...state, angle, move }
    if (runPin(next).cushion >= goal) return next
  }
  return null
}

// A coach needs room on both sides of a command. Pick a whole degree
// in the middle of the +25 interval at the smallest viable backstep.
// The upper ray is worst for this side, checked in continuous geometry.
export const aimRoom = 20 // tenths of a degree
export function drift(state) {
  if (Math.abs(state.angle) > 140 - aimRoom) return null
  return runPin({ ...state, angle: state.angle + aimRoom }).cushion
}
export function centerPin(state, run = runPin(state)) {
  if (drift(state) >= goal) return null
  for (let move = state.move; move <= 250; move += gauges.move[3]) {
    const result = move === state.move ? run : runPin({ ...state, move })
    const [arc] = result.marginIntervals
    if (!arc) continue
    const angle = 10 * Math.round((arc.min + arc.max) / 2)
    const next = { ...state, move, angle }
    if (drift(next) >= goal) return next
  }
  return null
}
// Enlarging a closed origin disk cannot remove a previously legal attack.
// Find the last whole-unit radius that preserves the specified clearance.
export function limitRadius(state, required = goal) {
  let a = -1,
    b = 251
  while (b - a > 1) {
    const radius = (a + b) >> 1
    const margin = runPin({ ...state, radius }).cushion
    if (required === 0 ? margin > 0 : margin >= required) a = radius
    else b = radius
  }
  return a
}
export function inspectCrossing(state) {
  const input = setup(state),
    result = inspectPin(input),
    allowance = drift(state)
  const worst = result.targets[Number(result.targets[1].cushion < result.targets[0].cushion)]
  return {
    ...result,
    input,
    state,
    allowance,
    worst,
    watch: result.targets[state.watch],
    target: input.targets[state.watch],
    spot: state.radius === 0 ? result : runPin({ ...state, radius: 0 }),
    remedy: centerPin(state, result),
    precise: restorePin(state, result),
    clearThrough: limitRadius(state, 0),
    marginThrough: limitRadius(state),
    holds: allowance >= goal,
  }
}

export function wallNote(state) {
  const { worst, holds, safe } = inspectCrossing(state)
  return (
    'Wall test · Synthetic. Aim ' +
    markAngle(state.angle) +
    ', Poppy ±' +
    state.radius +
    ', duo back ' +
    state.move +
    ', band ±' +
    state.tolerance +
    '. ' +
    worst.id +
    ' ' +
    markUnits(worst.cushion) +
    ' units. ' +
    (holds
      ? '±2° clears by 25+. Verify in client.'
      : safe
        ? 'Hold Wall. No ±2° buffer.'
        : 'Hold Wall. Retest the pin.')
  )
}
