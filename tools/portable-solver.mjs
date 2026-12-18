// Exact suffix solver for the single-file edition.
// Each bit denotes a free champion. A complete Cloud9 route fixes player
// assignments and jobs before the last pick. Branches are solved on demand
// from exported role inputs, without requesting decisions from a server.
const modes = ['river', 'side']
const goals = ['both', ...modes, 'either', 'same', 'react']
const sort = ([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)
const one = (n) => (n & (n - 1n)) === 0n
const pref = (available, ranking) => ranking.find((n) => available.includes(n)) ?? available[0]
function bits(n) {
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
function branch(data, study, opener, third) {
  const [meta, available, routesByOpener, repliesByThird] = study
  const pool = data.pool
  if (!Object.hasOwn(routesByOpener, opener))
    throw Error('Choose a Cloud9 third with a role-complete finish.')
  if (!Object.hasOwn(repliesByThird, third) || third === opener)
    throw Error('Choose a supported Liquid third still available.')
  const replies = pool[repliesByThird[third]].filter(([a, b]) => a !== opener && b !== opener)
  if (!replies.length) throw Error('Choose a supported Liquid third still available.')
  const free = pool[available].filter((n) => n !== opener && n !== third)
  const code = new Map(free.map((n, i) => [n, 1n << BigInt(i)]))
  const names = (mask) => free.filter((n) => code.get(n) & mask)
  const limit = (1n << BigInt(free.length)) - 1n
  const routes = pool[routesByOpener[opener]]
    .map((i) => pool[i])
    .filter((r) => !r[0].includes(third))
    .map((r) => [...r, code.get(r[0][0]) | code.get(r[0][1])])
  const edges = new Map()
  for (const [a, b, seats, tools] of replies) {
    const info = { seats: pool[seats], tools: pool[tools] }
    for (const [f, l] of [
      [a, b],
      [b, a],
    ]) {
      if (!edges.has(f)) edges.set(f, new Map())
      edges.get(f).set(l, info)
    }
  }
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
    const groups = alternatives(rows, data.desk.roles)
    for (const [pair] of groups.react) relevant |= pair
    obligations.push([f, lasts, groups])
  }
  const reps = free.map((n) => code.get(n)).filter((bit) => bit & relevant)
  const blanks = free.map((n) => code.get(n)).filter((bit) => !(bit & relevant))
  const blankMasks = [0n]
  for (const bit of blanks) blankMasks.push(blankMasks.at(-1) | bit)
  const policies = new Map()
  function policy(goal) {
    if (policies.has(goal)) return policies.get(goal)
    const cache = new Map()
    function weight(group) {
      return goal === 'both' ? Math.min(group.river.length, group.side.length) : group[goal].length
    }
    const priority = [...obligations].sort((a, b) => weight(a[2]) - weight(b[2]))
    function final(blocked) {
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
    function solve(blocked, turn) {
      if (cache.has(blocked)) return cache.get(blocked)
      let answer
      if (turn === 3) answer = Boolean(final(blocked))
      else {
        const used = blanks.length ? bits(blocked & ~relevant) : 0
        const any = turn === 1
        answer = !any
        const blank = blanks[used]
        if (blank && solve(blocked | blank, turn + 1) === any) answer = any
        else {
          for (const bit of reps) {
            if (!(bit & blocked) && solve(blocked | bit, turn + 1) === any) {
              answer = any
              break
            }
          }
        }
      }
      cache.set(blocked, answer)
      return answer
    }
    const view = {
      holds: () => solve(0n, 0),
      options(blocked, depth) {
        if (depth === 3) return names(final(blocked))
        return free.filter((n) => {
          const bit = code.get(n)
          if (blocked & bit) return false
          const mask = blocked | bit
          const kept = mask & relevant
          return solve(kept | blankMasks[bits(mask ^ kept)], depth + 1)
        })
      },
    }
    policies.set(goal, view)
    return view
  }
  function mask(bans) {
    if (new Set(bans).size !== bans.length || bans.some((n) => !code.has(n)))
      throw Error('Choose up to four distinct bans available after turn 12.')
    return bans.reduce((m, n) => m | code.get(n), 0n)
  }
  return { free, names, code, pool, board: pool[meta], edges, routes, matchups, policy, mask }
}
function canReact(rows, roles) {
  const losses = new Map()
  for (const [[, mode, seats], , lost] of rows) {
    for (const { mapping } of seats) {
      const lineup = roles.map((r) => mapping[r]).join('|')
      if (!losses.has(lineup)) losses.set(lineup, { side: [], river: [] })
      const calls = losses.get(lineup)
      const other = mode === 'river' ? calls.side : calls.river
      if (!lost || other.some((bits) => !(bits & lost))) return true
      calls[mode].push(lost)
    }
  }
  return false
}
function score(rows, roles) {
  const passes = { river: new Set(), side: new Set() },
    seatsByMode = { river: new Set(), side: new Set() },
    pairs = new Set()
  for (const [[pair, mode, seats], , lost] of rows) {
    const key = pair.join('|')
    pairs.add(key)
    if (lost) continue
    passes[mode].add(key)
    for (const { mapping } of seats) seatsByMode[mode].add(roles.map((r) => mapping[r]).join('|'))
  }
  const river = passes.river.size,
    side = passes.side.size
  return {
    river,
    side,
    both: Boolean(river && side && new Set([...passes.river, ...passes.side]).size > 1),
    either: Boolean(river || side),
    react: Boolean(river || side || canReact(rows, roles)),
    same: [...seatsByMode.river].some((x) => seatsByMode.side.has(x)),
    pairs: pairs.size,
  }
}
function ledger(fourths, answers, branch, roles) {
  const rows = new Map()
  for (const [index, fourth] of fourths.entries()) {
    for (const [[, mode, seats, tools], live, lost] of answers.get(fourth)) {
      if (lost) continue
      const river = mode === 'river'
      let need = river ? 2 : 0
      for (const [name, { tools: enemy }] of branch.edges.get(fourth)) {
        if (!(branch.code.get(name) & live)) continue
        if (!river) need = Math.max(need, enemy.start.length)
        else if (tools.reach.length <= enemy.anchor.length) need = Math.max(need, enemy.reset.length + 1)
      }
      const credits = river ? tools.start : tools.reset
      for (const seat of seats) {
        const key = [...roles.map((r) => seat.mapping[r]), mode, seat.solo, seat.holder, seat.mover]
          .map((n) => n ?? '')
          .join('\u0000')
        if (!rows.has(key)) rows.set(key, { seat, credits, tiers: new Map() })
        const { tiers } = rows.get(key)
        tiers.set(need, (tiers.get(need) ?? 0n) | (1n << BigInt(index)))
      }
    }
  }
  const entries = [...rows].sort(sort).map(([, { seat, credits, tiers }]) => ({
    ...seat,
    credits,
    tiers: Object.fromEntries([...tiers].map(([need, bits]) => [need, '0x' + bits.toString(16)])),
  }))
  return { fourths, entries }
}
export function createRelayApi(data) {
  let previous
  return (config = {}) => {
    if (!config || Array.isArray(config) || typeof config !== 'object')
      throw Error('Use a relay settings object.')
    const settings = Object.keys(config)
    if (!settings.length) return data.desk
    if (settings.length === 2 && typeof config.player === 'string' && typeof config.champion === 'string') {
      const player = data.desk.counts[config.player]
      const isPatchName = data.champions.includes(config.champion)
      if (!Object.hasOwn(data.desk.counts, config.player) || !isPatchName)
        throw Error('Choose a known player and champion.')
      return (
        data.cards[config.player][config.champion] ?? {
          player: config.player,
          champion: config.champion,
          starts: [],
          earlier: [],
          senior: 0,
          total: player.total,
        }
      )
    }
    const allowed = ['case', 'mid', 'opener', 'third', 'goal', 'bans', 'fourth']
    if (settings.some((k) => !allowed.includes(k) || (k !== 'bans' && typeof config[k] !== 'string')))
      throw Error('Choose a valid study and actions.')
    const {
      case: key = 'flex',
      mid = 'Viktor',
      opener = key.startsWith('tf') ? 'Twisted Fate' : 'Taliyah',
      third = 'Ezreal',
      goal = 'both',
      bans: forced = [],
    } = config
    const studyKey = mid === 'Viktor' ? key : key + '|' + mid
    if (key.includes('|') || !Object.hasOwn(data.studies, key)) throw Error('Choose a known study.')
    if (!Object.hasOwn(data.studies, studyKey))
      throw Error('Choose an available mid from the earlier Maokai study.')
    if (!goals.includes(goal)) throw Error('Unknown guarantee.')
    if (!Array.isArray(forced) || forced.length > 4 || forced.some((n) => typeof n !== 'string'))
      throw Error('Choose up to four distinct bans.')
    const branchKey = JSON.stringify([studyKey, opener, third])
    if (previous?.key !== branchKey)
      previous = { key: branchKey, value: branch(data, data.studies[studyKey], opener, third) }
    const b = previous.value
    b.mask(forced)
    const path = [],
      bans = []
    let blocked = 0n
    for (const [i, ranking] of data.rankings.entries()) {
      const eligible = b.names(~blocked)
      const holds = b.policy(goal).options(blocked, i)
      let good = i % 2 ? holds : eligible.filter((n) => !holds.includes(n))
      if (i % 2 && !good.length && goal !== 'either') good = b.policy('either').options(blocked, i)
      const preferred = pref(good.length ? good : eligible, ranking)
      const chosen = forced[i] ?? preferred
      path.push({
        turn: 13 + i,
        chosen,
        preferred,
        holds,
        available: eligible.length,
        keeps: holds.includes(chosen),
      })
      bans.push(chosen)
      blocked |= b.code.get(chosen)
    }
    const roles = data.desk.roles,
      fourths = {},
      answers = new Map()
    for (const [f, rows] of b.matchups) {
      if (b.code.get(f) & blocked || ![...b.edges.get(f).keys()].some((n) => !(b.code.get(n) & blocked)))
        continue
      const remaining = rows
        .filter(([r, live]) => live & ~blocked && !(r[4] & blocked))
        .map(([r, live, lost]) => [r, live & ~blocked, lost & ~blocked])
      answers.set(f, remaining)
      fourths[f] = score(remaining, roles)
    }
    let fourth = config.fourth || null
    const fourthNames = Object.keys(fourths)
    if (fourth && !Object.hasOwn(fourths, fourth))
      throw Error('Choose a Liquid fourth with a possible last pick.')
    if (!fourth && fourthNames.length) {
      const broken = fourthNames.filter((n) => !fourths[n][goal])
      fourth = pref(broken.length ? broken : fourthNames, data.fourthRank)
    }
    const trials = [],
      enemies = {}
    if (fourth) {
      for (const [[pair, mode, seats, tools], possible, lost] of answers.get(fourth)) {
        trials.push({
          id: trials.length,
          mode,
          pair,
          seats,
          tools,
          lasts: b.names(possible),
          lost: b.names(lost),
        })
      }
      for (const [last, enemy] of [...b.edges.get(fourth)].sort(sort)) {
        if (!(b.code.get(last) & blocked)) enemies[last] = enemy
      }
    }
    const cached = mid === 'Viktor' && data.desk.cases[key]?.[opener]
    const both = cached ? cached.both.includes(third) : b.policy('both').holds()
    const river = cached ? cached.river.includes(third) : both || b.policy('river').holds()
    const side = cached ? cached.side.includes(third) : both || b.policy('side').holds()
    const either = cached ? cached.either.includes(third) : river || side || b.policy('either').holds()
    const same = cached ? cached.same.includes(third) : river && side && b.policy('same').holds()
    const react = cached ? cached.react.includes(third) : either || b.policy('react').holds()
    return {
      case: key,
      mid,
      opener,
      third,
      goal,
      guarantees: { both, river, side, either, same, react },
      ...b.board,
      path,
      bans,
      available: b.free,
      fourths,
      fourth,
      trials,
      enemies,
      sheet: ledger(fourthNames, answers, b, roles),
      ...(goal === 'react'
        ? {
            clock: {
              early: b.policy('either').options(b.mask(bans.slice(0, 3)), 3),
              routes: b.routes.filter((r) => !(r[4] & blocked)).map((r) => r.slice(0, 4)),
              edges: fourthNames.flatMap((f) =>
                [...b.edges.get(f)]
                  .sort(sort)
                  .filter(([n]) => n > f && !(b.code.get(n) & blocked))
                  .map(([n, e]) => [f, n, e.tools]),
              ),
            },
          }
        : {}),
    }
  }
}
