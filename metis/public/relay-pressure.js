// The counterfactual starts at turn 12. The opponent acts at 13 and
// 15. A winning turn-14 response may see 13 but must work for every 15.
// Waiting affects only the call after the five are locked.
import { bits, groupsFor, finishAt16 } from './relay-bans.js'

const unique = (names) => [...new Set(names)].sort()
const bit = (i) => 1n << BigInt(i)
const deadlines = ['early', 'late']

// All champions outside both teams' role-complete finishes are
// interchangeable *for coverage*. Their names, multiplicities and the
// rule against banning a name twice still matter when choosing actions.
function problem(line, roles) {
  const { clock, available } = line
  const all = [...clock.edges, ...clock.removed.edges]
  const routes = [...clock.routes, ...clock.removed.routes]
  const own = unique(routes.flatMap(([pair]) => pair))
  const enemy = unique(all.flatMap(([a, b]) => [a, b]))
  const used = unique([...own, ...enemy])
  const extra = available.filter((n) => !used.includes(n))
  if (extra.length < 5) throw Error('This draft needs literal enumeration of unused bans.')
  const code = new Map(used.map((name, i) => [name, bit(i)]))
  const token = (n) => code.get(n) || 0n
  const outside = bit(used.length)
  const mask = (names) => names.reduce((acc, n) => acc | token(n), 0n)
  const universe = (outside << 1n) - 1n
  const literal = (blocked, accept) =>
    available.filter((n) => !blocked.includes(n) && accept & (token(n) || outside))
  const edges = new Map(enemy.map((n) => [n, new Map()]))
  for (const [a, b, tools] of all) {
    edges.get(a).set(b, { tools })
    edges.get(b).set(a, { tools })
  }
  const choices = routes.map((r) => [...r, mask(r[0])])
  const { obligations } = groupsFor(code, edges, choices, roles)
  return { own, enemy, used, extra, token, outside, mask, literal, universe, obligations }
}

export function compilePressure(line, roles) {
  const { own, enemy, used, extra, token, outside, mask, literal, universe, obligations } = problem(
    line,
    roles,
  )
  const upon = ['either', 'react'].map((goal) => finishAt16(obligations, universe, goal))
  const available = line.available
  const raw = new Map()
  const distribution = new Map()
  const representative = [...used.map(token), 0n]
  // Compute each unordered set exactly once. Number of concrete orders
  // is 3! times the number of ways to fill its anonymous positions.
  function enumerate(start, blocked, left) {
    const early = upon[0](blocked),
      late = upon[1](blocked)
    if (early & ~late) throw Error('Delaying a call removed a legal ban.')
    raw.set(blocked, { early, late })
    const actual = (b) => bits(b & ~outside) + (b & outside ? extra.length - left : 0)
    const count = [
      6,
      6 * extra.length,
      3 * extra.length * (extra.length - 1),
      extra.length * (extra.length - 1) * (extra.length - 2),
    ][left]
    const key = actual(early) + '|' + actual(late)
    distribution.set(key, (distribution.get(key) || 0) + count)
    if (left)
      for (let j = start; j < used.length; j++) enumerate(j + 1, blocked | representative[j], left - 1)
  }
  enumerate(0, 0n, 3)
  const initial = []
  for (const i of representative) {
    const response = []
    for (const j of representative) {
      if (i & j) continue
      const row = {
        pick: j,
        early: { reserve: universe, deny: universe, open: true },
        late: { reserve: universe, deny: universe, open: true },
      }
      for (const k of representative) {
        if (k & (i | j)) continue
        const final = raw.get(i | j | k)
        for (const when of deadlines) {
          const aim = row[when],
            valid = final[when]
          // Reserve a target for the *last* ban. A third ban that took
          // the target is outside this conditional question. A second
          // copy of the neutral class is always legal at turn 15.
          aim.reserve &= (valid | k) & ~(i | j)
          // Force a target out by 16. A prior ban counts only if some
          // legal final ban still covers the entire draft.
          aim.deny &= valid ? valid | i | j | k : 0n
          aim.open &&= !!valid
        }
      }
      response.push(row)
    }
    const merge = (when) =>
      response.reduce(
        (r, m) => ({
          reserve: r.reserve | m[when].reserve,
          deny: r.deny | m[when].deny,
          open: r.open || m[when].open,
        }),
        { reserve: 0n, deny: 0n, open: false },
      )
    initial.push({
      pick: i,
      response,
      early: merge('early'),
      late: merge('late'),
    })
  }
  const table = new Map(initial.map((row) => [row.pick, row]))
  const forTarget = (name, objective) => {
    const target = token(name) || outside
    const active = objective !== 'open'
    const reserve = objective === 'reserve'
    const scored = (value) => (active ? Boolean(value[objective] & target) : value.open)
    const eligible = available.filter((n) => !reserve || n !== name)
    // If the target itself is outside all completions, distinguish it
    // from the other unused names. Any other neutral ban is still legal.
    const idle = objective === 'deny' && target === outside
    const firsts = (when) =>
      eligible.filter((n) => {
        const row = table.get(token(n))
        if (!idle) return scored(row[when])
        return n === name ? row[when].open : scored(row[when]) || row.response.find((r) => !r.pick)[when].open
      })
    function seconds(first, when) {
      if (!eligible.includes(first)) return []
      const candidates = new Map(table.get(token(first)).response.map((row) => [row.pick, row[when]]))
      return eligible.filter((n) => {
        if (n === first) return false
        const cell = candidates.get(token(n))
        return idle && (first === name || n === name) ? cell.open : scored(cell)
      })
    }
    function finals(bans, when) {
      const value = raw.get(mask(bans))[when]
      const free = objective === 'open' || (objective === 'deny' && bans.includes(name))
      return free ? literal(bans, value) : value & target && !bans.includes(name) ? [name] : []
    }
    function threats(first, second, when) {
      return eligible.filter((n) => n !== first && n !== second && !finals([first, second, n], when).length)
    }
    const totals = Object.fromEntries(deadlines.map((when) => [when, firsts(when).length]))
    return { name, objective, eligible, firsts, seconds, finals, threats, ...totals }
  }
  const unweighted = (bans, when) => literal(bans, raw.get(mask(bans))[when])
  // A deployment rule has to bind turn 14 before seeing Liquid's reply.
  // Try the target immediately. If it is gone, try the chosen backup.
  // For 16 we seek one pair of priorities, reversible by one name.
  function policy(name, backup, when) {
    if (!enemy.includes(name) || !used.includes(backup) || backup === name) return null
    const goal = forTarget(name, 'deny')
    if (goal[when] !== available.length) return null
    const first = (n) => (n === name ? backup : name)
    const states = new Map()
    const sampled = [...used, ...extra.slice(0, 2)]
    for (const left of sampled) {
      const answer = first(left)
      for (const right of sampled) {
        if (right === left || right === answer) continue
        const h = mask([left, answer, right])
        const ok = raw.get(h)[when]
        if (!ok) return null
        if (ok !== (universe & ~h)) states.set(h, ok)
      }
    }
    // Cases permitting any legal ban need no rule. For the others
    // collect constraints on the order of each pair of target names.
    const rows = [...states]
    if (!rows.length) return { first, names: [], always: true, plans: [] }
    const plans = []
    for (const [i, a] of enemy.entries()) {
      if (a === name) continue
      for (const b of enemy.slice(i + 1)) {
        if (b === name) continue
        const x = token(a),
          y = token(b)
        const mustA = [],
          mustB = []
        let possible = true
        for (const [bans, ok] of rows) {
          if (!(ok & (x | y))) {
            possible = false
            break
          }
          if (!(bans & (x | y))) {
            if (!(ok & y)) mustA.push(bans)
            if (!(ok & x)) mustB.push(bans)
          }
        }
        if (!possible) continue
        if (!mustA.length || !mustB.length) {
          plans.push({ check: null, yes: null, no: mustB.length ? [b, a] : [a, b] })
          continue
        }
        // The first answer is the target unless Liquid already removed
        // it. Test presence in the first three bans, in either order.
        for (const check of used) {
          const bit = token(check)
          if (mustA.every((m) => m & bit) && mustB.every((m) => !(m & bit)))
            plans.push({ check, yes: [a, b], no: [b, a] })
          if (mustB.every((m) => m & bit) && mustA.every((m) => !(m & bit)))
            plans.push({ check, yes: [b, a], no: [a, b] })
        }
      }
    }
    if (!plans.length) return null
    const chosen = plans.find((p) => !p.check) || plans[0]
    const priority = (bans) => (chosen.check && bans.includes(chosen.check) ? chosen.yes : chosen.no)
    const last = (bans) => priority(bans).find((n) => !bans.includes(n))
    return { first, backup, last, plans, ...chosen }
  }
  const total = available.length * (available.length - 1) * (available.length - 2)
  const more = [...distribution].reduce((sum, [key, n]) => {
    const [lo, hi] = key.split('|').map(Number)
    return sum + (hi > lo ? n : 0)
  }, 0)
  return {
    own,
    enemy,
    used,
    extra,
    available,
    distribution,
    total,
    more,
    forTarget,
    unweighted,
    policy,
    classes: raw.size,
  }
}

// Only the fixed opening is admitted by the router. Bans and local
// practice edits cannot change this pre-ban computation.
const books = new Map()
export function pressureBook(s) {
  const d = s.line
  const key = [d.case, d.opener, d.third, d.mid].join('|')
  if (!books.has(key)) books.set(key, compilePressure(d, s.data.roles))
  return books.get(key)
}
const prefer = (pool, names) => names.find((n) => pool.includes(n)) || pool[0]
const firstBackup = ['Gragas', "K'Sante", 'Maokai', 'Poppy', 'Pantheon']
const block = 'Poppy'
export function pressureStudy(s) {
  const book = pressureBook(s)
  const when = s.phase === 'early' ? 'early' : 'late'
  const intent = s.intent || 'reserve'
  const target = s.target || 'Pantheon'
  const test = book.forTarget(target, intent)
  const [a, b, c, d] = s.line.bans
  const prefix = [a, b, c]
  const blind = test.seconds(a, when)
  const traps = test.threats(a, b, when)
  const live = test.finals(prefix, when)
  const final = book.unweighted(prefix, when)
  const counter = prefer(traps, ['Taliyah', 'Annie', 'Kennen', 'Sylas'])
  const plan = intent === 'deny' && target === block ? book.policy(target, 'Gragas', when) : null
  const repair = prefer(final, ["K'Sante", 'Gragas', 'Maokai', 'Poppy'])
  const options = test.eligible.filter((n) => n !== a && n !== c)
  const oracle = !live.length ? options.filter((n) => test.finals([a, n, c], when).length) : null
  return {
    book,
    test,
    plan,
    when,
    intent,
    target,
    a,
    b,
    c,
    d,
    prefix,
    blind,
    traps,
    live,
    final,
    repair,
    counter,
    oracle,
    pass: live.includes(d),
    covered: final.includes(d),
    safe: blind.includes(b),
    total: test.eligible.length,
  }
}

// Changing an opponent ban keeps the other actions unless they collide.
// Applying a policy explicitly chooses 14 with only 13 visible, then
// chooses 16 after both opposing bans. The UI can also override either.
export function changePressure(s, edits = {}) {
  const book = pressureBook(s)
  const when = edits.phase || (s.phase === 'early' ? 'early' : 'late')
  const target = edits.target || s.target || 'Pantheon'
  const intent = edits.intent || s.intent || 'reserve'
  const test = book.forTarget(target, intent)
  const manual = edits.index
  const prev = s.line.bans
  const choose = (i, blocked, first, defaultName) => {
    const pool = test.eligible.filter((n) => !blocked.includes(n))
    return prefer(pool, [...(i === manual ? [edits.value] : []), first, prev[i], defaultName])
  }
  const a = choose(0, [], null, 'Annie')
  const rule = intent === 'deny' && target === block ? book.policy(target, 'Gragas', when) : null
  const follow = edits.follow || (rule && prev[1] === rule.first(prev[0]) && (manual === 0 || manual === 2))
  const best = prefer(test.seconds(a, when), [target, ...firstBackup])
  const b = choose(1, [a], follow ? rule?.first(a) || best : null, 'Gragas')
  const c = choose(2, [a, b], null, 'Kennen')
  const prefix = [a, b, c]
  const good = test.finals(prefix, when)
  const recommended = follow && b === rule?.first(a) ? rule.last?.(prefix) : null
  const fallback = book.available.filter((n) => !prefix.includes(n))
  const d =
    manual === 3
      ? edits.value
      : intent === 'reserve'
        ? target
        : prefer(good.length ? good : fallback, [recommended, target, prev[3], ...firstBackup])
  return { bans: [...prefix, d], target, intent, phase: when }
}
