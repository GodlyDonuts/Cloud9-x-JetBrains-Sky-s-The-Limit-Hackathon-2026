// Decide on a fixed five and one task assignment per map call before
// seeing Liquid's fifth. The only information used later is its name.
import { calls, compare, unit, usable } from './relay-budget.js'

import { clockCase, decisionClock } from './relay-clock.js'
export const agenda = ['open', ...calls, 'react', 'rule', 'wall']
export const feature = (pin = false) => ({
  case: pin ? 'pin' : 'signal',
  opener: 'Sejuani',
  third: 'Gragas',
  goal: 'react',
  bans: ['Annie', 'Maokai', 'Kennen', 'Xin Zhao'],
  fourth: 'Ezreal',
})
export const isStudy = (d) => d && d.goal === 'react'
export const isExample = (d) => {
  const q = feature()
  return (
    isStudy(d) &&
    ['signal', 'pin'].includes(d.case) &&
    d.opener === q.opener &&
    d.third === q.third &&
    d.bans.join('|') === q.bans.join('|') &&
    d.fourth === q.fourth
  )
}
const rank = (a, b) => {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return b[i] - a[i]
  return 0
}
const order = (name) =>
  ['Poppy', 'Vi', 'Wukong', 'Qiyana', 'Naafiri', "K'Sante", 'Gnar', 'Kled'].indexOf(name)
export const artOrder = (names) =>
  [...names].sort((a, b) => (order(a) < 0 ? 99 : order(a)) - (order(b) < 0 ? 99 : order(b)))
export function menu(line, plan) {
  const groups = new Map()
  const rows = []
  for (const t of line.trials)
    for (const [seat, a] of t.seats.entries()) {
      const key = unit(a.mapping)
      const ready = usable(a, plan)
      const lost = t.lasts.filter((n) => !compare(t, a, line.enemies[n].tools, plan).cover)
      const row = {
        a,
        trial: t.id,
        seat,
        mode: t.mode,
        mapping: a.mapping,
        pair: t.pair,
        ready,
        lost,
        lasts: t.lasts,
        hits: t.lasts.length - lost.length,
      }
      rows.push(row)
      if (!groups.has(key))
        groups.set(key, { key, mapping: a.mapping, pair: t.pair, lasts: t.lasts, river: [], side: [] })
      groups.get(key)[t.mode].push(row)
    }
  const lineups = []
  for (const g of groups.values()) {
    let best
    const available = (m) => (g[m].length ? g[m] : [null])
    for (const river of available('river'))
      for (const side of available('side')) {
        const pair = { river, side }
        const lost = g.lasts.filter((n) => calls.every((m) => !pair[m] || pair[m].lost.includes(n)))
        const can = calls.filter((m) => pair[m]?.ready)
        const base =
          !river || (side?.hits ?? 0) > river.hits || (!river.ready && side?.ready) ? 'side' : 'river'
        const other = base === 'river' ? 'side' : 'river'
        const flip = pair[base].lost.filter((n) => !lost.includes(n))
        const hits = g.lasts.length - lost.length
        // A guarantee takes priority over raw count when a pair has denied
        // a future last. Within a lineup, prefer a short exception list.
        const value = [
          Number(can.length > 0),
          Number(!lost.length),
          -lost.length,
          hits,
          -flip.length,
          can.length,
          (river?.hits ?? 0) + (side?.hits ?? 0),
          Number(g.mapping.Top === 'Jax'),
        ]
        if (!best || rank(value, best.value) < 0)
          best = {
            ...pair,
            value,
            base,
            other,
            flip,
            lost,
            hits,
            key: g.key,
            mapping: g.mapping,
            pair: g.pair,
            lasts: g.lasts,
            can,
          }
      }
    lineups.push(best)
  }
  lineups.sort((a, b) => rank(a.value, b.value))
  return {
    rows,
    lineups,
    fixed: rows.filter((r) => !r.lost.length),
    complete: lineups.filter((r) => !r.lost.length),
  }
}

export const at = (five, n, call) => {
  if (call === 'rule' && five.read?.has(n)) return five[five.read.get(n)]
  const selected = calls.includes(call) ? call : five.flip.includes(n) ? five.other : five.base
  return five[selected] || five[five.base]
}
export const seats = (row) => ({ trial: row.trial, seat: row.seat })
const opposing = (five, call) => {
  const losses = calls.includes(call) && five[call] ? five[call].lost : five.lost
  if (!losses.length) return artOrder(five.flip)[0] || artOrder(five.lasts)[0]
  return artOrder(losses)[0]
}
export function resolve(s) {
  const pool = menu(s.line, s.plan)
  const trial = s.line.trials[s.trial]
  const actor = trial?.seats[s.seat] || trial?.seats[0]
  const index = actor ? pool.lineups.findIndex((x) => x.key === unit(actor.mapping)) : -1
  const five = pool.lineups[index] || pool.lineups[0]
  if (!five) return { ...pool, index: -1 }
  let call = calls.includes(s.call) && !five[s.call] ? 'react' : s.call || 'open'

  // A convention across all 19 fourths can differ from a shorter
  // instruction optimized for this single row, especially if both pass.
  // Preserve the convention in the roster, map, drill and exported notes.
  if (clockCase(s.line) && !s.plan.tests.length && !s.plan.veto.length) {
    const recipe = decisionClock(s.line, undefined, s.fixed).proof?.rows.find(
      (r) => r.f === s.line.fourth && r.key === five.key,
    )
    if (recipe && recipe.lasts.every((o) => five[o.call]?.ready && !five[o.call].lost.includes(o.last))) {
      five.read = new Map(recipe.lasts.map((o) => [o.last, o.call]))
      const river = recipe.lasts.filter((o) => o.call === 'river')
      five.base = river.length * 2 >= recipe.lasts.length ? 'river' : 'side'
      five.other = five.base === 'river' ? 'side' : 'river'
      five.flip = recipe.lasts.filter((o) => o.call !== five.base).map((o) => o.last)
      if (call === 'react') call = 'rule'
    }
  }
  if (call === 'rule' && !five.read) call = 'react'
  const last = five.lasts.includes(s.last) ? s.last : opposing(five, call)
  const row = at(five, last, call)
  const fail = row.lost.includes(last)
  return { ...pool, index: Math.max(index, 0), five, call, last, row, fail }
}
export function select(s, call, n, wanted) {
  const view = resolve({ ...s, call })
  const five = wanted ?? view.five
  if (!five) return { trial: null, seat: 0, last: null, call: 'open' }
  const mode =
    call === 'rule' || call === 'react' ? view.call : calls.includes(call) && !five[call] ? 'react' : call
  const last = n && five.lasts.includes(n) ? n : opposing(five, mode)
  return { ...seats(at(five, last, mode)), last: mode === 'open' ? null : last, call: mode, step: 0 }
}

// For each final pick form the set of instructions it refutes. Enumerate
// singleton and two-pick certificates. No inference from different menus.
export function certificate(view) {
  const rows = view.rows.filter((r) => r.ready)
  if (!rows.length) return null
  const intersection = artOrder(rows[0].lasts.filter((n) => rows.every((r) => r.lasts.includes(n))))
  const single = intersection.filter((n) => rows.every((r) => r.lost.includes(n)))
  const doubles = []
  if (!single.length)
    for (const [i, a] of intersection.entries())
      for (const b of intersection.slice(i + 1)) {
        if (rows.every((r) => r.lost.includes(a) || r.lost.includes(b))) doubles.push([a, b])
      }
  return { single, doubles, intersection, rows }
}

// A rehearsal fixes Liquid's last as well as Cloud9's lineup. For each
// supported last, compute (i) which calls are usable on this five and
// (ii) every eligible fixed instruction it can falsify without a pick
// collision. Exhaustive maximum coverage, with unspent slots allowed.
export function exerciseSet(view, budget) {
  const { five } = view
  const rows = view.rows.filter((r) => r.ready)
  const options = artOrder(five.lasts).map((n) => {
    const hold = (five.commit ? [five.commit] : calls).filter(
      (m) => five[m]?.ready && !five[m].lost.includes(n),
    )
    const condition = hold.length === 2 ? 'both' : hold[0] || 'gap'
    const mode = at(five, n, five.read ? 'rule' : 'react').mode
    const ruled = rows.flatMap((r, i) => (r.lost.includes(n) ? [i] : []))
    return { n, condition, hold, mode, ruled }
  })
  const total = new Set(options.map((o) => o.condition)).size
  const target = options.some((o) => o.condition === 'gap')
  let best,
    tested = 0
  const visit = (start, choices, conditions, refuted) => {
    if (choices.length) {
      tested++
      const score = [Number(conditions.has('gap')), conditions.size, refuted.size, -choices.length]
      if (!best || rank(score, best.score) < 0)
        best = { score, choices, types: conditions.size, count: refuted.size }
    }
    if (choices.length >= budget) return
    for (let i = start; i < options.length; i++) {
      const o = options[i]
      visit(i + 1, [...choices, o], new Set([...conditions, o.condition]), new Set([...refuted, ...o.ruled]))
    }
  }
  visit(0, [], new Set(), new Set())
  return { ...best, options, total, target, tested, rows }
}
