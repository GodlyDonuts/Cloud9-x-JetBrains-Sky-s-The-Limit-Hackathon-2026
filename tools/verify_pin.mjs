import assert from 'node:assert/strict'
import { inspectPin, pinDimensions } from '../metis/public/relay-pin.js'

import {
  presetPin,
  inspectCrossing,
  runPin,
  centerPin,
  restorePin,
  limitRadius,
  drift,
  wallNote,
} from '../metis/public/relay-cross.js'

const preset = {
  origin: { x: 0, y: 0 },
  poppy: { x: 1200, y: 230 },
  targets: [
    { id: 'Yeon', x: 780, y: 156 },
    { id: 'CoreJJ', x: 860, y: 220 },
  ],
  gateAngle: 0,
  angle: 0,
  radius: 70,
  tolerance: 25,
}

const radians = (a) => (a * Math.PI) / 180
const delta = (a, b) => ({ x: a.x - b.x, y: a.y - b.y })
const dot = (a, b) => a.x * b.x + a.y * b.y
const size = (a) => Math.hypot(a.x, a.y)
const unclamped = (a, b, c) => Math.min(c, Math.max(b, a))
const close = (a, b, tolerance = 1e-7) =>
  assert.ok(Math.abs(a - b) <= tolerance, `${a} differs from ${b} by more than ${tolerance}`)
const axes = ({ angle, retreatSide = 1 }) => {
  const forward = { x: Math.cos(radians(angle)), y: Math.sin(radians(angle)) }
  return { forward, retreat: { x: -retreatSide * forward.y, y: retreatSide * forward.x } }
}

function verifyWitness(input, target, report) {
  const { forward, retreat } = axes(input)
  if (report.witness) {
    const { poppy, fullPush, worstAt } = report.witness
    const away = delta(target, poppy)
    const step = delta(fullPush, target)
    assert.ok(size(delta(poppy, input.poppy)) <= input.radius + 1e-7)
    assert.ok(size(away) <= 475 + 1e-7 && size(away) > 0)
    close(size(step), 400)
    close(dot(away, step) / size(away), 400)
    const worst = worstAt === 0 ? target : fullPush
    close(dot(delta(worst, input.origin), retreat) - input.tolerance, report.cushion)
    assert.ok(dot(delta(fullPush, input.origin), forward) > 0)
    assert.ok(dot(delta(fullPush, input.origin), forward) < 2500)
  }
  if (report.contact) {
    const { poppy, to, from, barrier, distance } = report.contact
    const away = delta(target, poppy)
    const step = delta(to, from)
    assert.ok(size(delta(poppy, input.poppy)) <= input.radius + 1e-7)
    assert.ok(size(away) <= 475 + 1e-7 && size(away) > 0)
    assert.ok(distance <= 400 && distance >= 0)
    close(size(step), distance)
    close(dot(away, step) / size(away), distance)
    const toBarrier = delta(to, barrier)
    close(dot(delta(barrier, input.origin), retreat), 0)
    close(dot(toBarrier, forward), 0)
    assert.ok(dot(delta(barrier, input.origin), forward) > 0)
    assert.ok(dot(delta(barrier, input.origin), forward) < 2500)
    if (distance > 0) close(size(toBarrier), input.tolerance)
    if (distance === 0) assert.ok(size(toBarrier) <= input.tolerance + 1e-7)
  }
}

function presetAndBoundaryChecks() {
  const { targets, safeIntervals, correction } = inspectPin(preset)
  close(targets[0].cushion, -2.12520948755)
  close(targets[0].contact.distance, 393.614404076)
  close(targets[1].cushion, 101.21032534)
  assert.equal(targets[1].contact, null)
  close(safeIntervals[0].max, -0.30234230533)
  assert.equal(safeIntervals[0].maxClosed, false)
  close(correction.angle, -3.868717396)
  close(inspectPin({ ...preset, angle: correction.angle }).cushion, 25)
  assert.ok(inspectPin({ ...preset, radius: 200 }).safeIntervals.length)
  assert.equal(inspectPin({ ...preset, radius: 200 }).correction, null)
  assert.deepEqual(inspectPin({ ...preset, radius: 250 }).safeIntervals, [])

  const scenario = (target, poppy, radius, options = {}) => ({
    ...preset,
    poppy,
    targets: [
      { id: 'first', ...target },
      { id: 'second', x: 1210, y: 425 },
    ],
    radius,
    tolerance: 0,
    ...options,
  })
  const first = (input) => {
    const reports = inspectPin(input)
    for (let i = 0; i < 2; i += 1) verifyWitness(input, input.targets[i], reports.targets[i])
    return reports.targets[0]
  }
  const atRangeTouch = first(scenario({ x: 800, y: 156 }, { x: 1315, y: 156 }, 40))
  assert.equal(atRangeTouch.reachable, true)
  close(atRangeTouch.witness.poppy.x, 1275)
  assert.equal(first(scenario({ x: 800, y: 156 }, { x: 1315.001, y: 156 }, 40)).reachable, false)
  const clipped = first(scenario({ x: 800, y: 150 }, { x: 1350, y: 150 }, 80))
  const rayX = (550 ** 2 + 475 ** 2 - 80 ** 2) / (2 * 550)
  const rayY = Math.sqrt(475 ** 2 - rayX ** 2)
  close(clipped.witness.poppy.x, 800 + rayX)
  close(clipped.witness.poppy.y, 150 + rayY)
  close(clipped.cushion, 150 - (400 * rayY) / 475)
  const coincident = first(scenario({ x: 800, y: 156 }, { x: 800, y: 156 }, 0))
  assert.equal(coincident.reachable, false)
  assert.equal(coincident.witness, null)
  const boundary = (y) => scenario({ x: 800, y }, { x: 900, y }, 100)
  const open = first(boundary(400))
  close(open.cushion, 0)
  assert.equal(open.attained, false)
  assert.equal(open.witness, null)
  assert.equal(open.contact, null)
  const throughOpen = first(boundary(399))
  assert.equal(throughOpen.attained, false)
  assert.ok(throughOpen.contact)
  const full = first(scenario({ x: 800, y: 400 }, { x: 800, y: 400 }, 10))
  assert.equal(full.attained, true)
  close(full.contact.distance, 400)
  const wrongSide = first(scenario({ x: 800, y: -50 }, { x: 800, y: -250 }, 0))
  close(wrongSide.cushion, -50)
  close(wrongSide.contact.distance, 50)
  assert.equal(wrongSide.witness.worstAt, 0)
  assert.equal(inspectPin(scenario({ x: 800, y: 0 }, { x: 3000, y: 2000 }, 0)).safe, false)
  assert.equal(first(scenario({ x: 800, y: 0 }, { x: 3000, y: 2000 }, 0)).initialContact, true)
  assert.equal(
    first(scenario({ x: 800, y: 100 }, { x: 3000, y: 2000 }, 0, { tolerance: 100 })).initialContact,
    true,
  )
  assert.equal(
    first(scenario({ x: 800, y: 100.1 }, { x: 3000, y: 2000 }, 0, { tolerance: 100 })).initialContact,
    false,
  )

  assert.throws(() => inspectPin({ ...preset, radius: 251 }), RangeError)
  assert.throws(() => inspectPin({ ...preset, tolerance: -0.01 }), RangeError)
  assert.throws(() => inspectPin({ ...preset, tolerance: 250.01 }), RangeError)
  assert.throws(() => inspectPin({ ...preset, gateAngle: -361 }), RangeError)
  assert.throws(() => inspectPin({ ...preset, angle: 14.001 }), RangeError)
  assert.throws(() => inspectPin({ ...preset, retreatSide: 0 }), RangeError)
  assert.throws(() => inspectPin({ ...preset, poppy: { x: NaN, y: 0 } }), RangeError)
  assert.throws(() => inspectPin({ ...preset, targets: preset.targets.slice(1) }), TypeError)
  assert.throws(() => inspectPin(scenario({ x: 400, y: 0 }, preset.poppy, 0)), /both wall ends/)
  // Maximum forward projection is at the interior angular critical point.
  assert.throws(() => inspectPin(scenario({ x: 2100, y: 0 }, preset.poppy, 0)), /both wall ends/)
  assert.deepEqual(pinDimensions, {
    wallLength: 2500,
    castRange: 475,
    carry: 400,
    gateHalfWidth: 14,
    correctionMargin: 25,
  })
}

const steps = 8192
const directions = Array.from({ length: steps }, (_, i) => ({
  x: Math.cos((i / steps) * 2 * Math.PI),
  y: Math.sin((i / steps) * 2 * Math.PI),
}))

// Independent sampled oracle. For each direction use the closest point on the
// 475-unit reverse segment, compared directly to the disk center in Cartesian space.
// This deliberately does not compute any angular cone, support or roots.
function brute(input, target) {
  const { retreat } = axes(input)
  const source = delta(target, input.poppy)
  const signed = dot(delta(target, input.origin), retreat)
  let min = signed
  let max = signed
  let count = 0
  for (const unit of directions) {
    const step = unclamped(dot(unit, source), 0, 475)
    const x = source.x - step * unit.x
    const y = source.y - step * unit.y
    const squared = x * x + y * y
    if (step > 0 ? squared > input.radius ** 2 : squared >= input.radius ** 2) continue
    count += 1
    const end = signed + 400 * dot(unit, retreat)
    min = Math.min(min, end)
    max = Math.max(max, end)
  }
  return {
    cushion: min - input.tolerance,
    count,
    contact: count > 0 && min <= input.tolerance && max >= -input.tolerance,
  }
}

function lcg() {
  let seed = 539916
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 4294967296
  }
}

function randomizedChecks() {
  const random = lcg()
  const choose = (low, high) => low + random() * (high - low)
  const origin = { x: 0, y: 0 }
  let oracleEvaluations = 0
  let worstGap = 0
  let rotations = 0
  for (let i = 0; i < 320; i += 1) {
    const retreatSide = i % 2 === 0 ? -1 : 1
    const input = {
      origin,
      poppy: { x: choose(550, 1550), y: choose(-700, 700) },
      targets: [
        { id: 'Yeon', x: choose(590, 1290), y: choose(-430, 430) },
        { id: 'CoreJJ', x: choose(590, 1290), y: choose(-430, 430) },
      ],
      gateAngle: choose(-12, 12),
      radius: choose(20, 250),
      tolerance: choose(0, 250),
      retreatSide,
    }
    input.angle = input.gateAngle + choose(-14, 14)
    const result = inspectPin(input)
    assert.equal(result.safe, result.cushion > 0)
    for (let j = 0; j < 2; j += 1) {
      const target = input.targets[j]
      const report = result.targets[j]
      verifyWitness(input, target, report)
      const sampled = brute(input, target)
      oracleEvaluations += 1
      assert.equal(sampled.count > 0, report.reachable)
      assert.equal(Boolean(report.contact), sampled.contact)
      assert.ok(sampled.cushion >= report.cushion - 1e-7)
      // One angular step moves a 400-unit endpoint by at most 400 * (2π/8192).
      assert.ok(sampled.cushion - report.cushion <= 0.307)
      worstGap = Math.max(worstGap, sampled.cushion - report.cushion)
    }

    const { min, max } = result.gate
    const member = (a) =>
      result.safeIntervals.some(
        (interval) =>
          (a > interval.min || (a === interval.min && interval.minClosed)) &&
          (a < interval.max || (a === interval.max && interval.maxClosed)),
      )
    const sector = Array.from({ length: 51 }, (_, j) => (j === 50 ? max : min + (j * (max - min)) / 50))
    let previous
    for (const angle of sector) {
      const current = inspectPin({ ...input, angle })
      assert.equal(current.safe, member(angle))
      if (previous) assert.ok(retreatSide * (current.cushion - previous.cushion) < 0)
      if (result.correction && current.cushion >= 25) {
        assert.ok(Math.abs(result.correction.rotation) <= Math.abs(angle - input.angle) + 1e-9)
      }
      if (!result.correction) assert.ok(current.cushion < 25)
      previous = current
    }
    if (result.correction) {
      const { angle, cushion, rotation } = result.correction
      assert.ok(cushion >= 25)
      assert.ok(angle >= min && angle <= max)
      if (rotation !== 0) {
        rotations += 1
        close(cushion, 25)
        const closer = inspectPin({ ...input, angle: angle - Math.sign(rotation) * 1e-5 })
        assert.ok(closer.cushion < 25)
      }
    }
    if (result.safeIntervals.length > 0) {
      const boundary = result.safeIntervals[0]
      if (!boundary.minClosed || !boundary.maxClosed) {
        const angle = boundary.minClosed ? boundary.max : boundary.min
        close(inspectPin({ ...input, angle }).cushion, 0)
      }
    }
    const expanded = inspectPin({ ...input, radius: Math.min(250, input.radius + 10) })
    for (let j = 0; j < 2; j += 1) {
      assert.ok(expanded.targets[j].cushion <= result.targets[j].cushion + 1e-7)
    }

    const reflect = (p) => ({ ...p, y: -p.y })
    const mirrored = inspectPin({
      ...input,
      origin: reflect(input.origin),
      poppy: reflect(input.poppy),
      targets: input.targets.map(reflect),
      retreatSide: -retreatSide,
      angle: -input.angle,
      gateAngle: -input.gateAngle,
    })
    close(mirrored.cushion, result.cushion)
    assert.equal(mirrored.safe, result.safe)
    if (result.correction) close(mirrored.correction.angle, -result.correction.angle)

    const theta = radians(340)
    const transform = (p) => ({
      ...p,
      x: 244 + p.x * Math.cos(theta) - p.y * Math.sin(theta),
      y: -335 + p.x * Math.sin(theta) + p.y * Math.cos(theta),
    })
    const moved = inspectPin({
      ...input,
      origin: transform(input.origin),
      poppy: transform(input.poppy),
      targets: input.targets.map(transform),
      angle: input.angle + 340,
      gateAngle: input.gateAngle + 340,
    })
    close(moved.cushion, result.cushion)
    if (result.correction) close(moved.correction.angle, result.correction.angle + 340)
  }
  assert.ok(rotations >= 10)
  console.log(
    `${oracleEvaluations} independent dense-ray comparisons (${steps} directions each), worst sampling gap ${worstGap.toFixed(6)} units.`,
  )
  console.log(
    `320 rigid transforms and reflections, 16,320 angle checks, ${rotations} nonzero nearest corrections.`,
  )
}

presetAndBoundaryChecks()
randomizedChecks()

function rehearsal() {
  assert.deepEqual(presetPin({ angle: 140.1, move: 2, radius: null, watch: 3, tolerance: 666 }), presetPin())
  const start = inspectCrossing(presetPin())
  // Horizontal baseline, Yeon at y=400 exactly 400 from Poppy. The
  // extreme normal drop for this player equals the disk radius (220).
  const exactBoundary = presetPin({ radius: 220, move: 100, tolerance: 155 })
  assert.equal(runPin(exactBoundary).cushion, 25)
  const atContact = runPin({ ...exactBoundary, tolerance: 180 })
  assert.equal(atContact.safe, false)
  assert.equal(atContact.cushion, 0)
  close(atContact.targets[0].contact.distance, 400)
  assert.equal(start.safe, false)
  close(start.cushion, -11.488229, 1e-5)
  assert.equal(start.spot.safe, true)
  assert.equal(start.clearThrough, 57)
  assert.equal(start.marginThrough, 30)
  close(start.worst.contact.distance, 371.544097, 1e-5)
  assert.equal(start.precise.angle, -49)
  assert.equal(start.remedy.angle, -90)
  assert.equal(start.remedy.move, 0)
  const exact = inspectCrossing(start.precise),
    room = inspectCrossing(start.remedy)
  assert.equal(exact.holds, false)
  assert.equal(room.holds, true)
  close(room.allowance, 40.376351, 1e-5)
  const lost = inspectCrossing({ ...room.state, radius: 250 })
  assert.equal(lost.safeIntervals.length, 0)
  assert.equal(lost.precise.move, 50)
  assert.equal(lost.precise.angle, -125)
  assert.equal(lost.remedy.move, 75)
  assert.equal(lost.remedy.angle, -110)
  assert.equal(inspectCrossing(lost.remedy).holds, true)
  assert.match(wallNote(lost.remedy), /Yeon \+50.6 units/)
}

// Independent projection over the actual exercise, whose tangency is in
// range for both targets. Tolerance translates every minimum equally.
// For each radius and movement cache the forward rays just once. Then
// exhaust the integer command dial and all allowed backstep distances.
function controlCheck(full) {
  const count = (n, tick) => Array.from({ length: n }, (_, i) => tick * i)
  const allRadius = full ? count(251, 1) : [0, 1, 10, 29, 30, 57, 58, 70, 120, 175, 250]
  const bands = full ? count(51, 5) : [0, 25, 100, 150, 215, 250]
  const moves = count(11, 25)
  let checked = 0,
    adjusted = 0
  for (const radius of allRadius) {
    const dial = moves.map((move) => {
      const push = [
        [800, 300 + move],
        [900, 350 + move],
      ].map(([x, y]) => {
        const d = Math.hypot(1200 - x, 400 - y)
        assert.ok(radius < d && d < 475)
        const offset = Math.atan2(400 - y, 1200 - x)
        const spread = Math.asin(radius / d)
        return (a) => {
          const slope = radians(a / 10)
          const toward = Math.max(0, Math.sin(offset + spread - slope))
          return Math.cos(slope) * y - Math.sin(slope) * x - 400 * toward
        }
      })
      return count(281, 1).map((i) => Math.min(...push.map((fn) => fn(i - 140))))
    })
    for (const tolerance of bands)
      for (const [j, move] of moves.entries()) {
        const angle = ((37 * radius + 48 * move + 41 * tolerance) % 281) - 140
        const s = presetPin({ angle, radius, move, tolerance })
        const run = runPin(s)
        const clearance = (k, a) => {
          const c = dial[k][a + 140] - tolerance
          return Math.abs(c - 25) < 1e-10 ? 25 : c
        }
        close(run.cushion, clearance(j, angle))
        const room = (k, a) =>
          Math.abs(a) <= 120 && Math.min(clearance(k, a - 20), clearance(k, a + 20)) >= 25
        const simple = restorePin(s, run)
        const next = centerPin(s, run)
        if (clearance(j, angle) >= 25) assert.equal(simple, null)
        else {
          assert.ok(simple)
          const finish = moves.indexOf(simple.move)
          for (let i = j; i < finish; i++) assert.ok(dial[i].every((_, h) => clearance(i, h - 140) < 25))
          assert.ok(
            clearance(finish, simple.angle) >= 25,
            JSON.stringify({
              s,
              simple,
              solver: runPin(simple).cushion,
              oracle: clearance(finish, simple.angle),
            }),
          )
          if (simple.angle !== angle)
            assert.ok(simple.angle < angle && clearance(finish, simple.angle + 1) < 25)
        }
        if (room(j, angle)) assert.equal(next, null)
        else {
          assert.ok(next)
          const finish = moves.indexOf(next.move)
          assert.ok(next.move >= move && next.angle % 10 === 0)
          assert.ok(room(finish, next.angle))
          for (let i = j; i < finish; i++) for (let a = -120; a <= 120; a += 10) assert.ok(!room(i, a))
          if (!full) close(drift(next), clearance(finish, next.angle + 20))
          adjusted++
        }
        if (!full) {
          for (const required of [0, 25]) {
            const edge = limitRadius(s, required)
            const ok = (r) =>
              required === 0 ? runPin({ ...s, radius: r }).safe : runPin({ ...s, radius: r }).cushion >= 25
            assert.ok(edge === -1 || ok(edge))
            assert.ok(edge === 250 || !ok(edge + 1))
          }
        }
        checked++
      }
  }
  console.log(
    `${checked} radius / movement / tolerance controls, ${adjusted} buffered adjustments rechecked.`,
  )
}
rehearsal()
controlCheck(process.argv.includes('--all'))
console.log('Synthetic geometry checks passed.')
