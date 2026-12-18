// Coverage is conditional on a single public history through turn 16.
// Each bit means ALL legal fifth picks are covered by a fixed assignment.
// Keep river and side separate to test a common five after recombination.
export const calls = ['river', 'side']
export const flags = {
  split: ['Separate jobs', 'Two players must clear and rotate.'],
  shove: ['Shove spent', 'Remove Taliyah’s exit credit for the four.'],
  root: ['Root late', 'Remove Zyra’s exit credit for the four.'],
  leap: ['No Jax engage', 'Withhold Jax as a starter for Cloud9 only.'],
  annie: ['Annie follows only', 'Remove Annie’s independent start for Cloud9.'],
  follow: [
    'Zyra follows only',
    'Zyra needs an ally’s setup. Remove her independent start, keeping her exit.',
  ],
  bench: ['No Zyra jungle', 'Exclude Zyra from Blaber’s pool.'],
}
export const blank = () => ({ budget: 1, priority: 'river', tests: [], veto: [] })
export const unit = (m) => [m.Top, m.Jungle, m.Mid, m.Bot, m.Support].join('|')
export const same = (m, n) => unit(m) === unit(n)
export const matchSeat = (a, b) =>
  same(a.mapping, b.mapping) &&
  a.mode === b.mode &&
  a.holder === b.holder &&
  a.mover === b.mover &&
  a.solo === b.solo
export const usable = (seat, plan) => {
  if (plan.tests.includes('bench') && seat.mapping.Jungle === 'Zyra') return false
  if (plan.tests.includes('split') && seat.mode === 'side' && seat.holder === seat.mover) return false
  return !plan.veto.includes(unit(seat.mapping))
}
export function supplied(mode, credits, tests) {
  return credits.filter((n) =>
    mode === 'river'
      ? !(
          (n === 'Jax' && tests.includes('leap')) ||
          (n === 'Zyra' && tests.includes('follow')) ||
          (n === 'Annie' && tests.includes('annie'))
        )
      : !((n === 'Zyra' && tests.includes('root')) || (n === 'Taliyah' && tests.includes('shove'))),
  )
}
export function compare(t, seat, foe, plan) {
  const eligible = usable(seat, plan)
  if (t.mode === 'river') {
    const start = supplied(t.mode, t.tools.start, plan.tests)
    const reach = t.tools.reach
    const cover = start.length >= 2 && (start.length > foe.reset.length || reach.length > foe.anchor.length)
    return { start, reach, cover: eligible && cover, eligible }
  }
  const reset = supplied(t.mode, t.tools.reset, plan.tests)
  return { reset, cover: eligible && reset.length >= foe.start.length, eligible }
}
export function group(sheet, counts, plan) {
  const index = new Map()
  for (const seat of sheet.entries) {
    if (!usable(seat, plan)) continue
    const supply = supplied(seat.mode, seat.credits, plan.tests).length
    let mask = 0n
    for (const [min, fourths] of Object.entries(seat.tiers)) if (+min <= supply) mask |= BigInt(fourths)
    if (!mask) continue
    const m = seat.mapping,
      key = unit(m)
    if (!index.has(key))
      index.set(key, {
        mapping: m,
        key,
        river: 0n,
        side: 0n,
        uses: [],
        senior: counts.Frog.champs[m.Top]?.[1] || 0,
      })
    const row = index.get(key)
    row[seat.mode] |= mask
    row.uses.push({ seat, mask })
  }
  return [...index.values()].map((row) => ({ ...row, dual: row.river & row.side }))
}
export const hit = (bits, i) => !!(bits & (1n << BigInt(i)))
export const witness = (card, mode, i) =>
  card?.uses.find(({ seat, mask }) => mode === seat.mode && hit(mask, i))?.seat
function bits32(n) {
  n -= (n >>> 1) & 0x55555555
  n = (n & 0x33333333) + ((n >>> 2) & 0x33333333)
  return (((n + (n >>> 4)) & 0x0f0f0f0f) * 0x01010101) >>> 24
}
export function bits(n) {
  let sum = 0
  while (n) {
    sum += bits32(Number(n & 0xffffffffn))
    n >>= 32n
  }
  return sum
}
const better = (x, y) => {
  for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] > y[i]
  return false
}
// Use the same tie-breaks as metis.relay_book at each exact size.
// Across sizes prefer fewer lineups if coverage and optionality have plateaued.
export function optimize(sheet, counts, plan) {
  const rows = group(sheet, counts, plan)
  const k = Math.min(plan.budget, rows.length)
  const stats = []
  let best, rank
  const current = []
  function visit(at, slots, river, side, dual, senior, log) {
    if (!slots) {
      const a = bits(river),
        b = bits(side),
        score = a + b
      log.tested++
      if (score > log.covered) {
        log.covered = score
        log.tied = 0
      }
      if (score === log.covered) log.tied++
      if (best && score < best.covered) return
      const common = bits(dual),
        kind = new Set(current.map((r) => r.mapping.Jungle)).size
      const value = [score, plan.priority === 'river' ? a : b, common, -current.length, -kind, senior]
      if (!rank || better(value, rank)) {
        rank = value
        best = { cards: [...current], covered: score, dual: common, river, side }
      }
      return
    }
    for (let i = at; i <= rows.length - slots; i++) {
      const r = rows[i]
      current.push(r)
      visit(i + 1, slots - 1, river | r.river, side | r.side, dual | r.dual, senior + r.senior, log)
      current.pop()
    }
  }
  for (let size = 0; size <= k; size++) {
    const log = { covered: 0, tested: 0, tied: 0, size }
    visit(0, size, 0n, 0n, 0n, 0, log)
    if (size) stats.push(log)
  }
  const missing = []
  sheet.fourths.forEach((n, i) => {
    for (const m of calls) if (!hit(best[m], i)) missing.push([n, m])
  })
  return { ...best, stats, rows, missing, fourths: sheet.fourths, cells: sheet.fourths.length * 2 }
}
