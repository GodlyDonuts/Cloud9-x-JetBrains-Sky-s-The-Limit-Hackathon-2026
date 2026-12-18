// Compile the last four picks into a rule a coach can say aloud. The
// draft engine supplies available assignments and raw tools. All prior
// commitments are respected, including one fixed five for each fourth.
// No opponent ordering is assigned a frequency.
import { blank, compare, unit, usable } from './relay-budget.js'
export const exampleClock = (
  variant = 'pin',
  ban = "K'Sante",
  fourth = 'Xin Zhao',
  prefix = ['Annie', 'Gragas', 'Kennen'],
) => ({
  case: variant,
  opener: 'Sejuani',
  third: 'Ezreal',
  goal: 'react',
  bans: [...prefix.slice(0, 3), ban],
  ...(fourth ? { fourth } : {}),
})
export const clockCase = (d) =>
  d &&
  (d.case === 'pin' || d.case === 'signal' || d.case.startsWith('pin-')) &&
  d.opener === 'Sejuani' &&
  d.third === 'Ezreal' &&
  d.goal === 'react' &&
  d.mid === 'Viktor' &&
  !!d.clock?.removed

const bit = (i) => 1n << BigInt(i)
const has = (mask, code) => !!(mask & code)
const size = (n) => {
  let total = 0
  for (; n; n &= n - 1n) total++
  return total
}
const ordered = (a, b) => (a < b ? -1 : a > b ? 1 : 0)

// Start at the most constrained uncovered fourth, and try each possible
// lineup for it. Identical or strictly dominated masks can be removed
// when only the minimum number of lineups matters.
export function minimumBook(input, wanted, resilience = new Map()) {
  if (wanted === 0n) return []
  const distinct = new Map()
  const depth = (key) => resilience.get(key) || 0
  for (const [key, mask] of input)
    if (mask && (!distinct.has(mask) || depth(key) > depth(distinct.get(mask)))) distinct.set(mask, key)
  // Among equally short menus, prefer assignments which would still work
  // in more fourth-pick branches. Then prefer more two-call orders.
  const weight = (menu) => menu.reduce(([a, b], k) => [a + size(input.get(k)), b + depth(k)], [0, 0])
  const wins = (a, b) => {
    if (!b || a.length !== b.length) return !b || a.length < b.length
    const [x, y] = weight(a),
      [u, v] = weight(b)
    return x === u ? y > v : x > u
  }
  const top = [...distinct].filter(([m]) => ![...distinct.keys()].some((n) => m !== n && (m & n) === m))
  const seen = new Map([[0n, []]])
  function solve(todo) {
    if (seen.has(todo)) return seen.get(todo)
    let open = todo,
      next
    while (open) {
      const one = open & -open
      const pool = top.filter(([m]) => has(m, one))
      if (!next || pool.length < next.length) next = pool
      open ^= one
      if (next.length === 0) break
    }
    let best = null
    for (const [m, key] of next) {
      const tail = solve(todo & ~m)
      if (tail && wins([key, ...tail], best)) best = [key, ...tail]
    }
    seen.set(todo, best)
    return best
  }
  return solve(wanted)
}

function compile(line, plan) {
  const { clock } = line
  const names = Object.keys(line.fourths)
  const code = new Map(names.map((n, i) => [n, bit(i)]))
  const group = new Map(names.map((n) => [n, new Map()]))
  for (const [a, b, tools] of clock.edges) {
    group.get(a).set(b, tools)
    group.get(b).set(a, tools)
  }
  const priority = (key) => (key.startsWith('Jax|') ? 0 : 1)
  const states = names.map((f) => {
    const all = group.get(f)
    const rows = new Map()
    for (const [pair, mode, seats, tools] of clock.routes) {
      if (pair.includes(f)) continue
      const filtered = seats.filter((x) => usable(x, plan))
      if (!filtered.length) continue
      let live = 0n,
        loss = 0n
      for (const [n, reply] of all)
        if (!pair.includes(n)) {
          live |= code.get(n)
          if (!compare({ mode, tools }, filtered[0], reply, plan).cover) loss |= code.get(n)
        }
      if (!live) continue
      for (const seat of filtered) {
        const key = unit(seat.mapping)
        if (!rows.has(key)) rows.set(key, { key, pair, live, mapping: seat.mapping, river: [], side: [] })
        rows.get(key)[mode].push({ loss, seat })
      }
    }
    const ready = []
    for (const row of rows.values()) {
      const arms = (mode) => (row[mode].length ? row[mode] : [{ loss: row.live, seat: null }])
      for (const r of arms('river'))
        for (const s of arms('side')) {
          if (!(r.loss & s.loss)) ready.push({ ...row, river: r, side: s })
        }
    }
    ready.sort((a, b) => priority(a.key) - priority(b.key) || ordered(a.key, b.key))
    const immediate = ready.some((r) => !r.river.loss || !r.side.loss)
    // A common literal counter must remain after each possible denial.
    const killers = [...all.keys()].filter(
      (n) =>
        rows.size &&
        [...rows.values()].every(
          (r) => has(r.live, code.get(n)) && [...r.river, ...r.side].every((c) => has(c.loss, code.get(n))),
        ),
    )
    return { f, code: code.get(f), ready, immediate, killers, legal: all.size }
  })
  return { states, names, code, all: bit(names.length) - 1n }
}
function assignments(table, cue) {
  const coverage = new Map()
  const witnesses = new Map()
  const { name, where, yes } = cue || {}
  const match = name ? table.code.get(name) : 0n
  let union = 0n
  for (const { f, code, ready } of table.states) {
    for (const r of ready) {
      // Compare only instructions on the same role assignment. If a
      // denied last was the only exception, its arm need not be usable.
      if (cue) {
        const hit =
          (!name || name === f) && where !== 'last' ? r.live : where === 'fourth' ? 0n : match & r.live
        const river = yes === 'river' ? hit : r.live ^ hit
        if (river & r.river.loss || (r.live ^ river) & r.side.loss) continue
      }
      union |= code
      coverage.set(r.key, (coverage.get(r.key) || 0n) | code)
      if (!witnesses.has(r.key)) witnesses.set(r.key, new Map())
      if (!witnesses.get(r.key).has(f)) witnesses.get(r.key).set(f, r)
    }
    if (!(union & code)) return null
  }
  if (union !== table.all || !union) return null
  const resilience = new Map(
    [...witnesses].map(([key, refs]) => [
      key,
      [...refs.values()].reduce((t, r) => t + size(r.live & ~r.river.loss & ~r.side.loss), 0),
    ]),
  )
  const menu = minimumBook(coverage, table.all, resilience)
  if (!menu) return null
  const priority = menu.sort(
    (a, b) =>
      size(coverage.get(b)) - size(coverage.get(a)) ||
      Number(b.startsWith('Jax|')) - Number(a.startsWith('Jax|')) ||
      ordered(a, b),
  )
  const takes = new Map(
    table.states.map(({ f }) => {
      const key = priority.find((k) => witnesses.get(k).has(f))
      return [f, witnesses.get(key).get(f)]
    }),
  )
  return { menu: priority, coverage, takes, cue }
}

export function instruction(cue, f, n) {
  const flag =
    !cue.name || (cue.where !== 'last' && cue.name === f) || (cue.where !== 'fourth' && cue.name === n)
  return flag ? cue.yes : cue.yes === 'side' ? 'river' : 'side'
}

function proofFor(table, result, fixed) {
  const { takes, menu, cue } = result
  const orders = []
  const rows = table.states.map((x) => {
    const r = takes.get(x.f)
    const lasts = table.names
      .filter((n) => has(r.live, table.code.get(n)))
      .map((n) => {
        const river = !has(r.river.loss, table.code.get(n)),
          side = !has(r.side.loss, table.code.get(n))
        const call = cue ? instruction(cue, x.f, n) : (fixed ? !r.river.loss : river) ? 'river' : 'side'
        if (!(call === 'river' ? river : side)) throw Error('The instruction does not cover this last pick.')
        const order = { fourth: x.f, last: n, call, river, side, key: r.key }
        orders.push(order)
        return order
      })
    return {
      f: x.f,
      key: r.key,
      slot: menu.indexOf(r.key),
      pair: r.pair,
      lasts,
      wait: new Set(lasts.map((l) => l.call)).size > 1,
      immediate: x.immediate,
    }
  })
  const scripts = menu.map((key) => ({
    key,
    pair: [...takes.values()].find((r) => r.key === key).pair,
    after: rows.filter((r) => r.key === key).map((r) => r.f),
  }))
  return {
    rows,
    scripts,
    cue,
    orders,
    total: orders.length,
    river: orders.filter((o) => !o.side).length,
    side: orders.filter((o) => !o.river).length,
    either: orders.filter((o) => o.river && o.side).length,
  }
}

export function decisionClock(d, plan = blank(), fixed = false) {
  const table = compile(d, plan)
  const waits = table.states.filter((x) => x.ready.length && !x.immediate).map((x) => x.f)
  // Under the earlier deadline we may choose the call from the fourth,
  // but cannot choose a different instruction from any possible last.
  if (fixed) for (const x of table.states) x.ready = x.ready.filter((r) => !r.river.loss || !r.side.loss)
  const blocked = table.states.filter((x) => !x.ready.length)
  const base = { names: table.names, blocked, waits }
  if (!table.names.length || blocked.length) return { ...base, proof: null }
  const best = assignments(table, null)
  const matches = []
  // A single constant, followed by all yes/no name tests with either
  // polarity over each final seat and both seats together. Evaluate the
  // witness under every legal order, never swap the lineup after 19.
  const tryCue = (name, where, yes) => {
    const solved = assignments(table, { name, where, yes })
    if (solved) matches.push(solved)
  }
  for (const m of ['river', 'side']) tryCue(null, 'either', m)
  const constant = matches.length > 0
  if (!constant) {
    for (const name of table.names)
      for (const where of fixed ? ['fourth'] : ['either', 'fourth', 'last'])
        for (const m of ['side', 'river']) tryCue(name, where, m)
  }
  matches.sort((a, b) => a.menu.length - b.menu.length)
  return {
    ...base,
    minimum: best.menu.length,
    constant,
    cues: matches.map((m) => m.cue),
    proof: proofFor(table, matches[0] || best, fixed),
  }
}
