// Role-for-role recall is a film search. Neither the distance nor the
// previous winner is ever an input to a ban, a task assignment or a test.
export const april = 'LOLTMNT01_363148'

// When a draft is still flexible, take the closest *complete* assignment
// for each recorded map. Never add matches across two incompatible fives.
export function neighbors(data, seats) {
  if (!seats?.length) return null
  const targets = seats.map((row) => data.roles.map((r) => row[r]))
  const hits = Array(6).fill(0)
  const matches = data.opponents.map((g) => {
    const enemy = g.away.roles.map(([, champ]) => champ)
    const seen = targets.map((target) => target.map((n, i) => n === enemy[i]))
    const counts = seen.map((row) => row.filter(Boolean).length)
    const overlap = Math.max(...counts)
    const at = counts.indexOf(overlap)
    hits[overlap]++
    return { g, target: targets[at], equal: seen[at], overlap }
  })
  matches.sort((a, b) => b.overlap - a.overlap || b.g.day.localeCompare(a.g.day) || b.g.game - a.g.game)
  const top = matches[0]
  // A hand-annotated study exists only for this particular game.
  // Surface it only when the two interacting champions are also present.
  const annotated = matches.find(
    ({ g, overlap, equal }) =>
      g.ref === april && overlap === top.overlap && overlap >= 4 && equal[0] && equal[1],
  )
  return { matches, hits, top, targets, annotated }
}
export function pastFor(s, last) {
  return neighbors(s.data, s.line?.enemies[last]?.seats)
}

// The order view stores a pair once, with no assigned team. Rebuild
// legal seats for a film lead using the same five individual role pools.
export function opponentSeats(data, d, f, n) {
  const list = []
  function place(i, names, assignment) {
    if (i === data.roles.length) {
      list.push({ ...assignment })
      return
    }
    const role = data.roles[i]
    for (const name of names)
      if (d.pools.S[role].includes(name)) {
        assignment[role] = name
        place(
          i + 1,
          names.filter((x) => x !== name),
          assignment,
        )
      }
  }
  place(0, [...d.picks.S, d.third, f, n], {})
  return list
}
export function relatedOrder(s, book) {
  // Prefer a forced choice after a fourth that makes delay necessary.
  // Break ties by matching more of the opposing roles previously faced,
  // then the recency of the film. A record never changes a covered cell.
  const orders = book.proof?.orders.filter((o) => book.waits.includes(o.fourth) && o.river !== o.side) || []
  let best
  const cache = new Map()
  for (const order of orders) {
    const { fourth: f, last: n } = order
    const key = [f, n].sort().join('|')
    if (!cache.has(key)) cache.set(key, neighbors(s.data, opponentSeats(s.data, s.line, f, n)))
    const prior = cache.get(key)
    if (!prior) continue
    const { overlap, g } = prior.top
    if (!best || overlap > best.overlap || (overlap === best.overlap && g.day > best.day)) {
      best = { ...order, overlap, day: g.day, tape: !!prior.annotated, ref: g.ref }
    }
  }
  return best
}

// Check the entire opposing five. A pick may be visible before the last two.
export function faces(d, last, name) {
  return [...d.picks.S, d.third, d.fourth, last].includes(name)
}
export function crossing(d, last) {
  return faces(d, last, "K'Sante") && faces(d, last, 'Poppy')
}
