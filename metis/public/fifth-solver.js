// The preparation unit is an assigned top and jungle, with the same
// Annie / Yunara / Lulu core. A set has to be chosen *before* turn 12.
const KS = "K'Sante"
const key = (top, jungle) => top + '|' + jungle
const bitCount = (n) => {
  let z = 0
  for (; n; n &= n - 1) z++
  return z
}
const tag = (s, n, k) => s.tags[n].includes(k)
const choose4 = (n) => (n * (n - 1) * (n - 2) * (n - 3)) / 24
const includes = (c, name) => c.top === name || c.jungle === name
const cache = new WeakMap()
export const fifthCase = (d) => d?.opener === 'Annie' && d.case.startsWith('fifth-')
export const optionsFor = (bits) => ({
  skarner: !!(bits & 1),
  nidalee: !!(bits & 2),
  senior: !!(bits & 4),
  ksante: !(bits & 8),
  lillia: !!(bits & 16),
})
const stable = (a, b) => (a < b ? -1 : a > b ? 1 : 0)

function board(data, bits, archive = data.fifth.archive) {
  const { roles, owner, liquid, tags } = data.fifth,
    opts = optionsFor(bits)
  const top = roles.top.filter((n) => !opts.senior || data.counts.Frog.champs[n][1] >= 2)
  const jungle = [...roles.jungle, ...(opts.lillia ? ['Lillia'] : [])].sort()
  const jf = [
    ...roles.enemyJungle,
    ...(opts.skarner ? ['Skarner'] : []),
    ...(opts.nidalee ? ['Nidalee'] : []),
  ].sort()
  const s = {
    ...opts,
    bits,
    top,
    jungle,
    enemyTop: roles.enemyTop,
    enemyJungle: jf,
    bot: roles.enemyBot,
    owner,
    liquid,
    tags,
  }
  const shared = top.filter((n) => s.jungle.includes(n))
  const active = Array.from(new Set([...top, ...s.jungle]))
  if (active.length > 30 || shared.length > 1 || shared.some((n) => n !== 'Ambessa'))
    throw Error('Recheck the role overlap.')
  s.code = new Map(active.map((n, i) => [n, 1 << i]))
  s.cards = []
  for (const t of top)
    for (const j of s.jungle) {
      if (t === j) continue
      const five = [...owner, t, j]
      const start = five.filter((n) => tag(s, n, 'start') && (opts.ksante || n !== KS))
      if (start.length < 2 || !five.some((n) => tag(s, n, 'zone'))) continue
      const reach = five.filter((n) => tag(s, n, 'reach'))
      const [allT, senT] = data.counts.Frog.champs[t]
      const [allJ, senJ] = data.counts.Blaber.champs[j]
      const senior = senT > 1 && senJ > 1
      s.cards.push({
        key: key(t, j),
        top: t,
        jungle: j,
        mask: s.code.get(t) | s.code.get(j),
        start,
        reach,
        senior,
        record: archive.pairs[key(t, j)] || null,
        evidence: senT + senJ,
        floor: Math.min(senT, senJ),
        total: allT + allJ,
        stealT: s.enemyTop.includes(t),
        stealJ: s.enemyJungle.includes(j),
        // A third entry that remains when both enemy picks supply resets.
        strong: start.length === 3 && [t, j].every((n) => !tag(s, n, 'reset')),
      })
    }
  s.index = new Map(s.cards.map((c) => [c.key, c]))
  const orders = new Map()
  for (const t of s.enemyTop)
    for (const j of s.enemyJungle)
      for (const b of s.bot) {
        const picks = [t, j, b]
        if (new Set(picks).size < 3) continue
        const team = [...liquid, ...picks]
        const answer = {
          top: t,
          jungle: j,
          bot: b,
          reset: team.filter((n) => tag(s, n, 'reset')),
          anchor: team.filter((n) => tag(s, n, 'anchor')),
        }
        for (const third of picks)
          for (const fourth of picks)
            if (third !== fourth) {
              const k = key(third, fourth)
              if (!orders.has(k)) orders.set(k, { third, fourth, lasts: new Map() })
              const last = picks.find((n) => n !== third && n !== fourth)
              orders.get(k).lasts.set(last, answer)
            }
      }
  s.orders = [...orders.values()].sort((a, b) => stable(a.third, b.third) || stable(a.fourth, b.fourth))
  s.opponents = Array.from(new Set(s.orders.map((r) => r.third)))
  s.order = (third, fourth) => orders.get(key(third, fourth))
  // These are role-neutral substitutes. A ban can never be repeated.
  s.free = data.available.filter((n) => n !== 'Annie')
  s.blanks = s.free.filter((n) => !active.includes(n) && !s.opponents.includes(n))
  return s
}
export function handFits(c, answers) {
  return c.start.length > answers.reset.length || c.reach.length > answers.anchor.length
}
export function faceOrder(c, o, banned = []) {
  const stop = [o.third, ...banned, o.fourth].find((n) => includes(c, n))
  if (stop) return { stop, live: [], lost: [], ok: false }
  const live = [],
    lost = []
  for (const [n, a] of o.lasts)
    if (!banned.includes(n) && !includes(c, n)) {
      live.push(n)
      if (!handFits(c, a)) lost.push(n)
    }
  return { live, lost, ok: !!live.length && !lost.length }
}
// Two Liquid bans cannot cut three replies with no champion in common.
// The three can vary by pick order. Turn 20 must remain possible even if
// Liquid deliberately uses both bans on the same remaining role.
export const binds = ['Xin Zhao', 'Pantheon']
export const patchBans = ['Pantheon', null]
function holds(c, o, targets) {
  const r = faceOrder(c, o)
  // Natural substitutes are neutral. Count both targets here even
  // when one was already unavailable. At most two further names go.
  return r.ok && r.live.filter((n) => !targets.includes(n)).length >= 3
}
function triple(working) {
  return working.some((a, i) =>
    working.some(
      (b, j) => j > i && !(a.mask & b.mask) && working.some((c, k) => k > j && !(c.mask & (a.mask | b.mask))),
    ),
  )
}
export function auditSet(s, book, targets = binds, allowReuse = false) {
  const uses = book.reduce((m, c) => m | c.mask, 0)
  const reuse = bitCount(uses) !== book.length * 2
  if (reuse && !allowReuse) return null
  if (book.some((c) => targets.some((n) => includes(c, n)))) return null
  const failures = []
  let fewest = book.length,
    thin = 0
  for (const o of s.orders) {
    const working = book.filter((c) => holds(c, o, targets))
    if (working.length < fewest) fewest = working.length
    if (working.length === 3) thin++
    if (working.length < 3 || (reuse && !triple(working))) failures.push({ order: o, working })
  }
  return { orders: s.orders.length, fewest, thin, failures }
}

// Can two picks hit all the rows? Choose either member of one row.
// Every row left over must share a single name for the second hit.
function cuttable(a, b, c, d) {
  const first = a || b || c || d
  if (!first) return true
  for (let t = first; t; t &= t - 1) {
    const x = t & -t
    if ((!a || a & x ? -1 : a) & (!b || b & x ? -1 : b) & (!c || c & x ? -1 : c) & (!d || d & x ? -1 : d))
      return true
  }
  return false
}
function oneSteal(s, cards) {
  for (const n of s.enemyTop) {
    const a = s.code.get(n)
    if (!a) continue
    const [i, j, k, l] = cards
    if ((i | j | k | l) & a && cuttable(i & a ? 0 : i, j & a ? 0 : j, k & a ? 0 : k, l & a ? 0 : l))
      return true
  }
  return false
}
// Under the checked role domains, any four containing a shared jungler
// lose. Two separate stealable top rows are necessary, else Liquid can
// force a double reset. Take one top, the shared jungle in another row,
// then ban the other two. See docs/FIFTH.md and tools/verify_fifth.py.
function solveFour(s) {
  const under = s.cards.filter((c) => !c.stealJ)
  const triple = s.enemyJungle.filter((n) => tag(s, n, 'reset') && n !== KS).map((n) => s.order(KS, n))
  if (triple.length !== 3 || triple.some((o) => !o || o.lasts.size < 3))
    throw Error('Recheck the double reset.')
  const mask = under.map((c) => (triple.some((o) => faceOrder(c, o).ok) ? c.mask : 0))
  const total = choose4(s.cards.length),
    remaining = choose4(under.length)
  let live = 0
  const valid = []
  // A group of four must avoid two simultaneous losses. Check every
  // order once per row, even when hundreds of candidate groups overlap.
  const failures = new Map()
  function verified(selected) {
    if (bitCount(selected.reduce((m, c) => m | c.mask, 0)) !== 8) return false
    const losses = selected.map((c) => {
      if (!failures.has(c.key)) {
        const bits = new Uint32Array(Math.ceil(s.orders.length / 32))
        s.orders.forEach((o, i) => {
          if (!holds(c, o, binds)) bits[i >> 5] |= 1 << (i & 31)
        })
        failures.set(c.key, bits)
      }
      return failures.get(c.key)
    })
    for (let i = 0; i < losses[0].length; i++) {
      let lost = 0
      for (const set of losses) {
        if (lost & set[i]) return false
        lost |= set[i]
      }
    }
    return selected.every((c) => !binds.some((n) => includes(c, n)))
  }
  for (let i = 0; i < under.length; i++)
    for (let j = i + 1; j < under.length; j++)
      for (let k = j + 1; k < under.length; k++)
        for (let l = k + 1; l < under.length; l++) {
          if (cuttable(mask[i], mask[j], mask[k], mask[l])) continue
          live++
          const selected = [under[i], under[j], under[k], under[l]]
          if (
            oneSteal(
              s,
              selected.map((c) => c.mask),
            )
          )
            continue
          // Never discard an inconclusive survivor and claim a minimum.
          if (!verified(selected)) throw Error('Unresolved four-lineup candidate.')
          valid.push(selected)
        }
  return { total, remaining, live, valid }
}

const beats = (a, b) => {
  if (!b) return true
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] > b[i]
  return false
}
function value(c, keep) {
  return [
    Number(keep.has(c.key)),
    Number(c.senior),
    Number(c.reach.length > 0),
    c.evidence,
    -(c.evidence ** 2),
  ]
}
const empty = [0, 0, 0, 0, 0]
const plus = (a, b) => a.map((v, i) => v + b[i])
const rating = (book, keep) => book.reduce((r, c) => plus(r, value(c, keep)), empty)
function sortFour(rows) {
  const blank = new Set()
  rows.sort((a, b) =>
    beats(rating(a, blank), rating(b, blank)) ? -1 : beats(rating(b, blank), rating(a, blank)) ? 1 : 0,
  )
}
// Count and optimize a sufficient five-pair construction. Three starters
// on three disjoint rows that cannot be taken in a double-reset draft.
// Otherwise any surviving pair supplies the required two starts.
// Use one top at a time. Track the jungles already in use and reserve
// Ambessa in both roles. Merge equivalent prefixes by the ranking below.
export function chooseFive(s, prior = [], omit = [], rule = {}) {
  const { targets = binds, accept = () => true, rank = value } = rule
  const keep = new Set(prior.map((c) => c.key))
  const withhold = new Set([...targets, ...omit])
  const rows = s.cards.filter((c) => accept(c) && !withhold.has(c.top) && !withhold.has(c.jungle))
  const start = { taken: 0, strong: 0, count: 1, score: empty, selected: [] }
  let states = new Map([[0, start]])
  const joint = s.code.get('Ambessa')
  for (const [i, top] of s.top.entries()) {
    const candidates = rows
      .filter((c) => c.top === top)
      .map((c) => ({
        c,
        reserve: s.code.get(c.jungle) | (top === 'Ambessa' ? joint : 0),
        value: rank(c, keep),
      }))
    const next = new Map()
    for (const [slot, partial] of states) {
      const size = partial.selected.length
      if (size + s.top.length - i - 1 >= 5) next.set(slot, { ...partial })
    }
    for (const partial of states.values()) {
      const size = partial.selected.length
      if (size === 5) continue
      for (const { c, reserve, value: gain } of candidates) {
        if (reserve & partial.taken) continue
        const strong = Math.min(3, partial.strong + Number(c.strong))
        if (size + 1 - strong > 2) continue
        const taken = partial.taken | reserve
        const slot = taken * 32 + (size + 1) * 4 + strong
        const prior = next.get(slot)
        const score = plus(partial.score, gain)
        if (beats(score, prior?.score))
          next.set(slot, {
            taken,
            strong,
            count: partial.count + (prior?.count || 0),
            score,
            selected: [...partial.selected, c],
          })
        else prior.count += partial.count
      }
    }
    states = next
  }
  let count = 0,
    best
  for (const row of states.values()) {
    count += row.count
    if (beats(row.score, best?.score)) best = row
  }
  if (!best) return null
  const selected = best.selected.sort((a, b) => {
    const rank = (c) => (keep.has(c.key) ? prior.findIndex((p) => c.key === p.key) : prior.length)
    return rank(a) - rank(b)
  })
  const audit = auditSet(s, selected, targets)
  if (!audit || audit.failures.length) throw Error('Five-pair verification failed.')
  return { count, selected, audit, targets, retained: selected.filter((c) => keep.has(c.key)).length }
}
export function exploreFifth(data, bits = 0) {
  if (!Number.isInteger(bits) || bits < 0 || bits > 31) throw Error('Unknown roster assumption.')
  if (!cache.has(data)) cache.set(data, new Map())
  const memo = cache.get(data)
  if (memo.has(bits)) return memo.get(bits)
  const s = board(data, bits)
  const proof = solveFour(s)
  sortFour(proof.valid)
  const original = bits ? exploreFifth(data, 0).proof.valid : proof.valid
  const study = { s, proof, original, repairs: new Map() }
  memo.set(bits, study)
  return study
}
function proofBest(books, keep) {
  let best
  for (const b of books) {
    const score = rating(b, keep)
    if (!best || beats(score, best.score)) best = { selected: b, score, targets: binds, retained: score[0] }
  }
  return best || null
}
export function fifthChoice(study, menu = 0, omit = []) {
  const key = [menu, ...omit].join('|')
  const { s, original, repairs } = study
  if (!repairs.has(key)) {
    const prior = original[menu]
    if (!prior) throw Error('Unknown rehearsal menu.')
    const four = prior.map((c) => s.index.get(c.key) || { ...c, unavailable: true })
    const repair = chooseFive(s, prior, omit)
    const keep = new Set(prior.map((c) => c.key))
    const short = proofBest(study.proof.valid, keep)
    repairs.set(key, { four, repair, short })
  }
  return repairs.get(key)
}

// A second question ignores preparation cost. What is the highest minimum
// prior co-start count even an unlimited list can guarantee? Restrict TL
// to K'Sante, two top bans, then a reset jungler. Give C9 an *easier*
// problem. It sees both targets before banning and gets the friendliest
// bot ending that could remain. This bounds every policy from above.
const maps = (c, metric) => c.record?.[metric] ?? 0
export function limitFourths(s, field = 'prior', accept = () => true) {
  const forks = s.enemyJungle.filter((n) => tag(s, n, 'reset') && n !== KS)
  if (forks.length !== 3 || forks.some((f) => s.order(KS, f)?.lasts.size !== 3))
    throw Error('Check the three-fork bound.')
  const free = s.top.filter((n) => n !== KS && !forks.includes(n) && !s.bot.includes(n))
  const candidates = forks.map((f) => {
    const o = s.order(KS, f)
    return s.cards
      .filter(
        (c) =>
          accept(c) &&
          !includes(c, KS) &&
          !includes(c, f) &&
          [...o.lasts.values()].some((answer) => handFits(c, answer)),
      )
      .sort((a, b) => maps(b, field) - maps(a, field))
  })
  let best
  for (let i = 0; i < free.length; i++)
    for (let j = i + 1; j < free.length; j++) {
      const removed = [free[i], free[j]]
      const active = candidates.map((rows) => rows.filter((c) => !removed.some((n) => includes(c, n))))
      const options = []
      for (let m = 0; m < 7; m++) {
        const taken = forks.filter((n, d) => m & (1 << d))
        const banned = new Set(taken)
        const response = forks
          .map((n, d) => {
            if (banned.has(n)) return null
            const pair = active[d].find((c) => !banned.has(c.top) && !banned.has(c.jungle))
            return { fourth: n, pair, limit: pair ? maps(pair, field) : 0 }
          })
          .filter(Boolean)
        options.push({ taken, response, limit: Math.min(...response.map((r) => r.limit)) })
      }
      const limit = Math.max(...options.map((r) => r.limit))
      if (!best || best.limit > limit) best = { limit, third: KS, removed, forks, options }
    }
  return best
}

const robust = new WeakMap()
// Restrict proposals to those valid under the most skeptical settings.
// Maximize the weakest prior count, also requiring one prior on patch.
// Only report an optimum if both the upper and lower bounds meet.
export function patchChoice(data, relax = false) {
  const archive = relax ? data.fifth.archive.inclusive : data.fifth.archive
  if (robust.has(archive)) return robust.get(archive)
  const broad = board(data, 16, archive)
  const strict = board(data, 15, archive)
  const ceiling = limitFourths(broad)
  const patchLimit = limitFourths(broad, 'priorBoard', (c) => maps(c, 'prior') >= ceiling.limit)
  const coreLimit = limitFourths(broad, 'withCore')
  const accept = (c) => maps(c, 'prior') >= ceiling.limit && maps(c, 'priorBoard') >= patchLimit.limit
  const result = chooseFive(strict, [], [], {
    targets: patchBans,
    accept,
    rank: (c) => [maps(c, 'priorBoard'), maps(c, 'prior'), maps(c, 'priorAnnie'), c.floor, c.evidence],
  })
  if (!result || !patchLimit.limit) throw Error('Unresolved prior co-start threshold.')
  const proof = { ...result, ceiling, patchLimit, coreLimit, archive }
  robust.set(archive, proof)
  return proof
}
