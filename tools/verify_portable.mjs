// Stream one Python result at a time, including ordering and error cases.
import { decisionClock, minimumBook, clockCase } from '../metis/public/relay-clock.js'
import { april, neighbors, opponentSeats, relatedOrder } from '../metis/public/relay-recall.js'
import { resolve, exerciseSet } from '../metis/public/relay-response.js'
import { blank } from '../metis/public/relay-budget.js'
import { deepStrictEqual, equal } from 'node:assert'
import { createInterface } from 'node:readline'
import { createRelayApi } from './portable-solver.mjs'

const input = createInterface({ input: process.stdin, crlfDelay: Infinity })
let solve,
  payload,
  count = 0
const elapsed = [],
  bookTimes = []
let orders = 0
// The small exact-cover routine also has to work for long menus and
// unsatisfiable inputs. Exhaust every subset in small random instances.
let seed = 947
const roll = (m) => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) % m
for (let i = 0; i < 180; i++) {
  const n = 1 + roll(8)
  const masks = Array.from({ length: n }, (_, i) => [i, BigInt(roll(64))])
  const target = 63n
  let goal = Infinity
  for (let set = 0; set < 2 ** n; set++) {
    let size = 0,
      mask = 0n
    for (const [i, m] of masks)
      if (set & (1 << i)) {
        size++
        mask |= m
      }
    if (mask === target) goal = Math.min(size, goal)
  }
  const best = minimumBook(new Map(masks), target)
  equal(best?.length ?? Infinity, goal)
}
function validateClock(data) {
  const prior = decisionClock(data, undefined, true)
  equal(!!prior.proof, data.clock.early.includes(data.bans[3]))
  if (prior.proof) {
    equal(
      prior.proof.rows.every((row) => !row.wait),
      true,
    )
    equal(
      prior.cues.every((c) => !c.name || c.where === 'fourth'),
      true,
    )
  }
  const liveTime = performance.now()
  const r = decisionClock(data)
  bookTimes.push(performance.now() - liveTime)
  const ban = data.bans[3]
  equal(!!r.proof, data.path[3].keeps)
  equal(!!r.proof && !r.waits.length, data.clock.early.includes(ban))
  deepStrictEqual(
    r.blocked.map((x) => x.f),
    Object.keys(data.fourths).filter((n) => !data.fourths[n].react),
  )
  if (!r.proof) return
  const p = r.proof
  const outcomes = new Map(data.clock.edges.map(([f, n, tools]) => [[f, n].join('|'), tools]))
  for (const row of p.rows) {
    const squad = new Set(row.key.split('|'))
    equal(squad.has(row.f), false)
    const match = (n) => outcomes.get([row.f, n].sort().join('|'))
    const available = Object.keys(data.fourths).filter((n) => !squad.has(n) && match(n))
    deepStrictEqual(
      row.lasts.map((o) => o.last),
      available,
    )
    for (const order of row.lasts) {
      const supports = data.clock.routes.filter(
        ([pair, mode, seats]) =>
          mode === order.call &&
          seats.some((s) => payload.desk.roles.map((k) => s.mapping[k]).join('|') === order.key),
      )
      const enemy = match(order.last)
      equal(
        supports.some(([, , , g]) =>
          order.call === 'side'
            ? g.reset.length >= enemy.start.length
            : g.start.length >= 2 &&
              (g.start.length > enemy.reset.length || g.reach.length > enemy.anchor.length),
        ),
        true,
      )
      orders++
    }
  }
  if (
    clockCase(data) &&
    data.case === 'pin' &&
    ban === 'Pantheon' &&
    data.bans.slice(0, 3).join('|') === 'Annie|Gragas|Kennen'
  ) {
    const desk = payload.desk
    const film = relatedOrder({ data: desk, line: data }, r)
    deepStrictEqual([film.fourth, film.last, film.ref, film.tape], ['Poppy', "K'Sante", april, true])
    const pair = opponentSeats(desk, data, film.fourth, film.last)
    const past = neighbors(desk, pair)
    deepStrictEqual(past.hits, [76, 26, 4, 1, 1, 0])
    equal(past.matches[1].g.away.team, 'FlyQuest')
    deepStrictEqual(past.annotated.equal, [true, true, false, true, true])
    const reverse = {
      ...desk,
      opponents: desk.opponents.map((g) => ({
        ...g,
        home: { ...g.home, won: !g.home.won },
        away: { ...g.away, won: !g.away.won },
      })),
    }
    deepStrictEqual(relatedOrder({ data: reverse, line: data }, r), film)
    // Keep each opponent in one set of seats. A per-seat union could
    // produce five matches for a mutually exclusive pair of swaps.
    const [a, b, c, d, e] = desk.roles
    const singles = { roles: desk.roles, opponents: [past.top.g] }
    const opposing = { ...pair[0], [c]: 'Azir' }
    const split = neighbors(singles, [
      { ...opposing, [a]: opposing[b], [b]: opposing[a] },
      { ...opposing, [d]: opposing[e], [e]: opposing[d] },
    ])
    equal(split.top.overlap, 3)
    equal(split.annotated, undefined)
    equal(p.total, 168)
    // The shortest local call and the global read may disagree on an
    // optional cell. Keep the read through the drill and print handoff.
    for (const row of p.rows) {
      const line = solve({
        case: data.case,
        goal: 'react',
        opener: data.opener,
        third: data.third,
        bans: data.bans,
        fourth: row.f,
      })
      const state = { line, call: 'rule', plan: blank() }
      const chosen = resolve(state).lineups.find((x) => x.key === row.key)
      const source = chosen.river || chosen.side
      const view = resolve({ ...state, trial: source.trial, seat: source.seat })
      equal(view.call, 'rule')
      const { options } = exerciseSet(view, 2)
      for (const order of row.lasts) {
        const assignments = (items) => items.map((x) => desk.roles.map((r) => x[r]).join('|')).sort()
        deepStrictEqual(
          assignments(opponentSeats(desk, data, row.f, order.last)),
          assignments(line.enemies[order.last].seats),
        )
        const option = options.find((x) => x.n === order.last)
        equal(option.mode, order.call)
        equal(option.hold.includes(order.call), true)
      }
    }
    deepStrictEqual([p.side, p.river, p.either], [6, 49, 113])
    equal(r.minimum, 2)
    deepStrictEqual(r.cues, [{ where: 'either', name: "K'Sante", yes: 'side' }])
    deepStrictEqual(
      p.scripts.map((x) => x.pair),
      [
        ['Jax', 'Taliyah'],
        ['Ambessa', 'Taliyah'],
      ],
    )
  }
}

for await (const line of input) {
  if (!solve) {
    payload = JSON.parse(line)
    solve = createRelayApi(payload)
    continue
  }
  const [config, expected] = JSON.parse(line)
  let actual
  const start = performance.now()
  try {
    actual = solve(config)
  } catch (error) {
    actual = error.message
  }
  elapsed.push(performance.now() - start)
  try {
    deepStrictEqual(actual, expected)
    if (actual?.clock) validateClock(actual)
  } catch (error) {
    console.error('Disagreement in query', count + 1, config)
    console.error(error.message.slice(0, 1250))
    process.exit(1)
  }
  if (++count === 1) {
    // After checking the desk itself, hide the comparison table. Recompute
    // all six guarantees independently for every tested branch.
    payload.desk.cases = {}
  }
  if (count % 500 === 0) console.log(count, 'matched')
}
bookTimes.sort((a, b) => a - b)
if (bookTimes.length)
  console.log(
    bookTimes.length,
    'clock checks ·',
    orders,
    'orders · p95',
    bookTimes[Math.ceil(0.95 * bookTimes.length) - 1].toFixed(2),
    'ms',
  )
elapsed.sort((a, b) => a - b)
const quantile = (p) => elapsed[Math.ceil(p * elapsed.length) - 1].toFixed(2)
console.log(
  count,
  'identical API replies · JS ms · p50',
  quantile(0.5),
  'p95',
  quantile(0.95),
  'maximum',
  quantile(1),
)
