const degrees = Math.PI / 180
const wallLength = 2500
const castRange = 475
const carry = 400
const gateHalfWidth = 14
const correctionMargin = 25
const geometryEpsilon = 1e-9

const add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y })
const subtract = (a, b) => ({ x: a.x - b.x, y: a.y - b.y })
const scale = (v, k) => ({ x: v.x * k, y: v.y * k })
const dot = (a, b) => a.x * b.x + a.y * b.y
const direction = (angle) => ({ x: Math.cos(angle), y: Math.sin(angle) })
const bearing = (v) => Math.atan2(v.y, v.x)
const norm = (v) => Math.hypot(v.x, v.y)
const wrap = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle))

const pinDimensions = Object.freeze({ wallLength, castRange, carry, gateHalfWidth, correctionMargin })

function checkNumber(value, low, high, name) {
  if (!Number.isFinite(value) || value < low || value > high) {
    throw new RangeError(`${name} must be between ${low} and ${high}.`)
  }
}

function checkPoint(point, name) {
  checkNumber(point?.x, -1000000, 1000000, `${name} x`)
  checkNumber(point?.y, -1000000, 1000000, `${name} y`)
}

// Return both extrema of the forward projection over the whole angular gate.
function validateTarget(relative, low, high, name) {
  const start = dot(relative, direction(low))
  const end = dot(relative, direction(high))
  const heading = bearing(relative)
  const middle = (low + high) / 2
  const halfWidth = (high - low) / 2
  const extrema = [start, end]
  for (const critical of [heading, heading + Math.PI]) {
    if (Math.abs(wrap(critical - middle)) <= halfWidth) {
      extrema.push(dot(relative, direction(critical)))
    }
  }
  if (
    Math.min(...extrema) <= carry + geometryEpsilon ||
    Math.max(...extrema) >= wallLength - carry - geometryEpsilon
  ) {
    throw new RangeError(
      `${name} needs 400 units of forward clearance from both wall ends across the whole gate.`,
    )
  }
}

// The reverse ray from the target must meet the Poppy disk at a distance in (0, 475].
function makeCone(target, poppy, radius) {
  const delta = subtract(target, poppy)
  const distance = norm(delta)
  if (distance - radius > castRange || (distance === 0 && radius === 0)) return null
  if (distance < radius) return { full: true, distance, radius }
  const axis = bearing(delta)
  if (distance === radius) {
    return { axis, halfWidth: Math.PI / 2, open: true, distance, radius }
  }
  // Circle tangency controls the cone unless the 475-unit range circle clips it first.
  const tangentDistance = Math.sqrt((distance - radius) * (distance + radius))
  const sine = radius / distance
  const halfWidth =
    tangentDistance <= castRange
      ? Math.asin(sine)
      : 2 *
        Math.asin(
          Math.sqrt(
            Math.max(
              0,
              ((radius - (distance - castRange)) * (radius + (distance - castRange))) /
                (4 * distance * castRange),
            ),
          ),
        )
  return { axis, halfWidth, open: false, distance, radius, poppy }
}

function support(cone, toward) {
  const heading = bearing(toward)
  if (cone.full) return { heading, component: 1, attained: true }
  const offset = wrap(heading - cone.axis)
  const inside = Math.abs(offset) < cone.halfWidth
  if (inside) return { heading, component: 1, attained: true }
  const closest = cone.axis + Math.sign(offset) * cone.halfWidth
  const separation = Math.abs(offset)
  return {
    heading: closest,
    component: cone.open ? Math.sin(Math.PI - separation) : Math.cos(separation - cone.halfWidth),
    attained: !cone.open,
  }
}

function sourceAt(target, cone, heading) {
  if (cone.radius === 0) return { x: cone.poppy.x, y: cone.poppy.y }
  const unit = direction(heading)
  if (cone.full) {
    const step = Math.min(castRange, (cone.radius - cone.distance) / 2)
    return add(target, scale(unit, -step))
  }
  const offset = wrap(heading - cone.axis)
  const along = cone.distance * Math.cos(offset)
  const perp = cone.distance * Math.abs(Math.sin(offset))
  const root = Math.sqrt(Math.max(0, (cone.radius - perp) * (cone.radius + perp)))
  // The ray segment within the disk is centered at 'along'. At an open arc
  // endpoint only zero separation is possible, so callers use interior rays.
  const step = Math.min(castRange, along)
  if (step <= 0 || step < along - root - geometryEpsilon) {
    throw new Error('The selected Poppy witness is outside the feasible ray.')
  }
  return add(target, scale(unit, -step))
}

// At tangency two equivalent projections can differ by a few ulps.
// Treat numerical equality as contact at zero and as passing at +25.
const snap = (value, edge = 0) => (Math.abs(value - edge) <= geometryEpsilon ? edge : value)
function worstAt(target, normal, tolerance) {
  const signedStart = dot(target.relative, normal)
  const extreme = target.cone && support(target.cone, scale(normal, -1))
  const drop = extreme ? carry * Math.max(0, extreme.component) : 0
  return {
    signedStart,
    cushion: snap(snap(signedStart - drop - tolerance), correctionMargin),
    extreme,
    attained: drop === 0 || extreme.attained,
  }
}

function firstContact(target, normal, tolerance, worst) {
  if (!target.cone) return null
  const absoluteStart = Math.abs(worst.signedStart)
  const toward = scale(normal, worst.signedStart >= 0 ? -1 : 1)
  let extreme = worst.signedStart >= 0 ? worst.extreme : support(target.cone, toward)
  const gap = snap(absoluteStart - tolerance)
  if (gap <= 0) {
    // Initial contact needs only an arbitrary feasible direction.
    if (!extreme.attained) extreme = { heading: target.cone.axis }
    return {
      poppy: sourceAt(target.position, target.cone, extreme.heading),
      from: target.position,
      to: target.position,
      distance: 0,
    }
  }
  const reach = snap(carry * extreme.component, gap)
  if (reach < gap || (reach === gap && !extreme.attained)) return null
  let heading = extreme.heading
  let approach = extreme.component
  if (!extreme.attained) {
    // A boundary ray with no source can certify an infimum. Find an interior
    // direction producing contact, approaching the limit only as needed.
    for (let i = 0; i < 53; i += 1) {
      const fraction = 1 - 2 ** -i
      const trial = target.cone.axis + fraction * (extreme.heading - target.cone.axis)
      if (trial === extreme.heading) break
      const component = dot(direction(trial), toward)
      if (component * carry >= gap) {
        heading = trial
        approach = component
        break
      }
    }
    if (heading === extreme.heading) return null
  }
  const distance = Math.min(carry, gap / approach)
  return {
    poppy: sourceAt(target.position, target.cone, heading),
    from: target.position,
    to: add(target.position, scale(direction(heading), distance)),
    distance,
  }
}

function reportTarget(target, normal, tolerance) {
  const worst = worstAt(target, normal, tolerance)
  const extreme = worst.extreme
  let witness = null
  if (extreme && worst.attained) {
    const heading = extreme.attained ? extreme.heading : target.cone.axis
    witness = {
      poppy: sourceAt(target.position, target.cone, heading),
      from: target.position,
      fullPush: add(target.position, scale(direction(heading), carry)),
      worstAt: extreme.component > 0 ? carry : 0,
    }
  }
  const contact = firstContact(target, normal, tolerance, worst)
  if (contact) {
    const offset = dot(target.relative, normal) + dot(subtract(contact.to, contact.from), normal)
    contact.barrier = subtract(contact.to, scale(normal, offset))
  }
  return {
    id: target.position.id,
    directions: !target.cone
      ? null
      : {
          center: target.cone.axis ?? 0,
          halfWidth: target.cone.halfWidth ?? Math.PI,
          open: Boolean(target.cone.open),
        },
    reachable: Boolean(target.cone),
    signedStart: worst.signedStart,
    initialContact: snap(Math.abs(worst.signedStart) - tolerance) <= 0,
    cushion: worst.cushion,
    attained: worst.attained,
    witness,
    contact,
  }
}

// Degrees remain unwrapped so the nearest correction is unambiguous within the supplied gate.
function inspectPin({ origin, poppy, targets, gateAngle, angle, radius, tolerance, retreatSide = 1 }) {
  checkPoint(origin, 'Taliyah')
  checkPoint(poppy, 'Poppy')
  checkNumber(gateAngle, -360, 360, 'Gate center angle')
  const low = gateAngle - gateHalfWidth
  const high = gateAngle + gateHalfWidth
  checkNumber(angle, low, high, 'Wall angle')
  checkNumber(radius, 0, 250, 'Poppy radius')
  checkNumber(tolerance, 0, 250, 'Contact tolerance')
  if (retreatSide !== 1 && retreatSide !== -1) throw new RangeError('Retreat side must be +1 or −1.')
  if (!Array.isArray(targets) || targets.length !== 2) throw new TypeError('Supply two targets.')
  const geometry = targets.map((target) => {
    checkPoint(target, target?.id ?? 'Target')
    const relative = subtract(target, origin)
    validateTarget(relative, low * degrees, high * degrees, target.id ?? 'Target')
    return {
      relative,
      position: { id: target.id, x: target.x, y: target.y },
      cone: makeCone(target, poppy, radius),
    }
  })
  const normalAt = (degreesAngle) => {
    const wall = direction(degreesAngle * degrees)
    return { x: -retreatSide * wall.y, y: retreatSide * wall.x }
  }
  const cushionAt = (degreesAngle) =>
    Math.min(...geometry.map((target) => worstAt(target, normalAt(degreesAngle), tolerance).cushion))
  // All modeled positions project strictly forward. Their signed clearance is decreasing
  // in angle for side +1 and increasing for side −1. The minimum preserves monotonicity.
  const best = retreatSide === 1 ? low : high
  const worst = retreatSide === 1 ? high : low
  const bestCushion = cushionAt(best)
  const worstCushion = cushionAt(worst)

  function interval(margin, strict) {
    const passes = (value) => (strict ? value > margin : value >= margin)
    if (!passes(bestCushion)) return []
    if (passes(worstCushion)) return [{ min: low, max: high, minClosed: true, maxClosed: true }]
    if (worstCushion === margin && strict) {
      return [{ min: low, max: high, minClosed: retreatSide === 1, maxClosed: retreatSide === -1 }]
    }
    let passing = best
    let failing = worst
    for (let i = 0; i < 55; i += 1) {
      const middle = (passing + failing) / 2
      if (middle === passing || middle === failing) break
      if (passes(cushionAt(middle))) passing = middle
      else failing = middle
    }
    const edge = strict ? failing : passing
    return [
      retreatSide === 1
        ? { min: low, max: edge, minClosed: true, maxClosed: !strict }
        : { min: edge, max: high, minClosed: !strict, maxClosed: true },
    ]
  }

  const safeIntervals = interval(0, true)
  const correctionIntervals = interval(correctionMargin, false)
  // The correction interval includes its endpoints and is bounded by the supplied gate.
  const corrected = correctionIntervals.length
    ? Math.min(correctionIntervals[0].max, Math.max(correctionIntervals[0].min, angle))
    : null
  const reports = geometry.map((target) => reportTarget(target, normalAt(angle), tolerance))
  const cushion = Math.min(...reports.map((target) => target.cushion))
  return {
    angle,
    gate: { min: low, max: high },
    wallEnd: add(origin, scale(direction(angle * degrees), wallLength)),
    targets: reports,
    cushion,
    safe: cushion > 0,
    safeIntervals,
    marginIntervals: correctionIntervals,
    correction:
      corrected === null
        ? null
        : {
            angle: corrected,
            rotation: corrected - angle,
            cushion: cushionAt(corrected),
          },
  }
}

export { inspectPin, pinDimensions }
