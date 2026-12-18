// Draft feasibility shared by both editions. For a supported fourth,
// each candidate commits to the same roles before the last pick.
// Blank bans are legal but have no effect on the role-complete finishes.
const one = (n) => (n & (n - 1n)) === 0n
const sort = ([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)
export function bits(n) {
  let count = 0
  while (n) {
    n &= n - 1n
    count++
  }
  return count
}
function compact(rows) {
  const unique = new Map()
  for (const [pair, possible, losses] of rows) {
    const count = bits(losses)
    if (count <= 4) unique.set([pair, possible, losses].join(), [pair, possible, losses, count])
  }
  return [...unique.values()].sort((a, b) => a[3] - b[3] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
}
function alternatives(rows, roles) {
  const byMode = { river: [], side: [] }
  const jobs = new Map()
  for (const [route, live, lost] of rows) {
    const [, mode, seats, , pair] = route
    const candidate = [pair, live, lost]
    // A long loss list can still have an empty intersection with the
    // other call. Delay the four-ban cutoff until after matching roles.
    byMode[mode].push(candidate)
    for (const { mapping } of seats) {
      const key = roles.map((r) => mapping[r]).join('|')
      if (!jobs.has(key)) jobs.set(key, { river: [], side: [] })
      jobs.get(key)[mode].push(candidate)
    }
  }
  const river = compact(byMode.river)
  const side = compact(byMode.side)
  const same = compact(
    [...jobs.values()].flatMap((group) =>
      group.river.flatMap((a) => group.side.map((b) => [a[0], a[1], a[2] | b[2]])),
    ),
  )
  const either = compact([...river, ...side])
  const react = compact([
    ...either,
    ...[...jobs.values()].flatMap((group) =>
      group.river.flatMap((a) => group.side.map((b) => [a[0], a[1], a[2] & b[2]])),
    ),
  ])
  const groups = new Map()
  for (const entry of either) {
    if (!groups.has(entry[0])) groups.set(entry[0], [])
    groups.get(entry[0]).push(entry)
  }
  return { river, side, same, either, react, pairs: [...groups.values()] }
}
function covered(candidates, blocked, wanted) {
  let found = 0n
  for (const [pair, possible, losses] of candidates) {
    if (pair & blocked) continue
    const need = losses & ~blocked
    if (!one(need)) continue
    const live = possible & ~blocked
    if (!live) continue
    let bans = wanted & ~pair
    if (need) bans &= need
    if (one(live)) bans &= ~live
    found |= bans
    if (found === wanted) break
  }
  return found
}
function twoPairs(groups, blocked, wanted) {
  let once = 0n,
    twice = 0n
  for (const group of groups) {
    const viable = covered(group, blocked, wanted & ~twice)
    twice |= once & viable
    once |= viable
    if (twice === wanted) break
  }
  return twice
}

export function groupsFor(code, edges, routes, roles) {
  const matchups = new Map(),
    obligations = []
  let relevant = 0n
  for (const [fourth, enemies] of [...edges].sort(sort)) {
    const f = code.get(fourth)
    const lasts = [...enemies.keys()].reduce((mask, n) => mask | code.get(n), 0n)
    relevant |= f | lasts
    const rows = []
    for (const route of routes) {
      const [, mode, , tools, pair] = route
      const live = lasts & ~pair
      if (f & pair || !live) continue
      let lost = 0n
      for (const [last, { tools: reply }] of enemies) {
        const l = code.get(last)
        if (
          l & live &&
          (mode === 'side'
            ? tools.reset.length < reply.start.length
            : tools.start.length <= reply.reset.length && tools.reach.length <= reply.anchor.length)
        )
          lost |= l
      }
      rows.push([route, live, lost])
      if (bits(lost) <= 4) relevant |= pair
    }
    matchups.set(fourth, rows)
    const groups = alternatives(rows, roles)
    for (const [pair] of groups.react) relevant |= pair
    obligations.push([f, lasts, groups])
  }
  return { matchups, obligations, relevant }
}

// One bit per possible ban on 16. Each enemy fourth constrains every
// ban that leaves it legal. A fourth with no remaining last is absent.
// Require at least one surviving enemy order to claim a feasible plan.
export function finishAt16(obligations, limit, goal) {
  function weight(group) {
    return goal === 'both' ? Math.min(group.river.length, group.side.length) : group[goal].length
  }
  const priority = [...obligations].sort((a, b) => weight(a[2]) - weight(b[2]))
  return function final(blocked) {
    const allowed = limit & ~blocked
    let result = allowed,
      active = 0n
    for (const [fourth, lasts, groups] of priority) {
      if (fourth & blocked) continue
      const left = lasts & ~blocked
      if (!left) continue
      let live = allowed & ~fourth
      if (one(left)) live &= ~left
      active |= live
      const test = result & live
      if (!test) continue
      let works
      if (goal === 'both') {
        works = covered(groups.side, blocked, test)
        if (works) works = covered(groups.river, blocked, works)
        if (works) works = twoPairs(groups.pairs, blocked, works)
      } else works = covered(groups[goal], blocked, test)
      result &= ~test | works
      if (!result) return 0n
    }
    return result & active
  }
}
