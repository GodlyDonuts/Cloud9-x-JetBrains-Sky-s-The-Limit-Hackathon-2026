// Replay the best-effort attack against the *announced* four. Keep it
// fixed when comparing a repair. A selected TL fourth cannot see the
// future Cloud9 reply. The same reply has to pass against every last.
import { supplied } from './relay-budget.js'
import { auditSet, binds, exploreFifth, faceOrder, fifthChoice, patchChoice } from './fifth-solver.js'

export const pages = ['open', 'try', 'file', 'cut', 'fix', 'echo', 'limit']
export const edits = ['pick', 'ban', 'us', 'deny', 'also', 'take']
const indexOf = (key) => pages.indexOf(key)
const initialBits = (page) => (indexOf(page) < 3 ? 0 : 1)
const top = (a) => [a.top, a.jungle]
const free = (a, moves) => !moves.some((n) => top(a).includes(n))
const keyOrder = (a, b) => (a < b ? -1 : a > b ? 1 : 0)
const forks = (s, third, blocked) =>
  s.orders.filter(
    (o) =>
      o.third === third &&
      !blocked.includes(o.fourth) &&
      [...o.lasts.keys()].some((n) => !blocked.includes(n)),
  )
const bounded = (x, min, max) => (Number.isSafeInteger(x) && x >= min && x <= max ? x : min)
const set = (q, k, v) => {
  if (v) q.set(k, v)
}

export const startFifth = () => ({
  page: 'open',
  bits: 0,
  menu: 0,
  mode: 'add',
  custom: [],
  inclusive: false,
  high: false,
  guess: '',
  minute: 15,
  focus: null,
  last: null,
  alternate: null,
})
export function writeFifth(q, f) {
  if (!f) return
  set(q, 'scene', f.page !== 'open' && f.page)
  if (f.bits !== initialBits(f.page)) q.set('rules', f.bits)
  set(q, 'menu', f.menu)
  set(q, 'compact', f.mode === 'short' && 1)
  set(q, 'clubs', f.inclusive && 1)
  set(q, 'raise', f.high && 1)
  set(q, 'vote', f.guess)
  set(q, 'early', f.minute === 10 && 1)
  set(q, 'duo', f.focus)
  set(q, 'partner', f.alternate)
  set(q, 'marksman', f.last)
  for (const [i, name] of f.custom.entries()) set(q, edits[i], name)
}
export function readFifth(q, data) {
  const f = startFifth()
  if (pages.includes(q.get('scene'))) f.page = q.get('scene')
  f.bits = indexOf(f.page) < 3 ? 0 : q.has('rules') ? bounded(+q.get('rules'), 0, 31) : initialBits(f.page)
  f.menu = bounded(+q.get('menu'), 0, exploreFifth(data).original.length - 1)
  f.mode = q.get('compact') === '1' ? 'short' : 'add'
  f.inclusive = q.get('clubs') === '1'
  f.high = q.get('raise') === '1'
  f.guess = ['first', 'second', 'show'].includes(q.get('vote')) ? q.get('vote') : ''
  f.minute = q.get('early') === '1' ? 10 : 15
  f.custom = edits.map((k) => q.get(k))
  f.focus = q.get('duo')
  f.alternate = q.get('partner')
  f.last = q.get('marksman')
  return normalize(data, f)
}

// Select among equally destructive blind steals by public starts. No
// map outcome, actual turn-17 choice or fifth-pick cue goes into it.
function attack(data, s, prior) {
  const loan = !s.skarner && s.nidalee ? 'Nidalee' : 'Skarner'
  const target = prior.find((c) => c.jungle === loan)
  const starts = (n) => data.counts.Morgan.champs[n]?.[0] || 0
  const first = prior
    .filter((c) => c !== target)
    .flatMap(top)
    .filter((n) => s.enemyTop.includes(n))
    .sort((a, b) => starts(b) - starts(a) || keyOrder(a, b))[0]
  const order = [...prior].sort((a, b) => b.start.length - a.start.length || keyOrder(a.key, b.key))
  const deny = (moves) => {
    const viable = order.filter((c) => !c.unavailable && free(c, moves))
    return (viable.find((c) => c !== target) || viable[0])?.top
  }
  return { first, deny, aim: [loan], target }
}

function path(data, s, prior, f, archive) {
  const guide = archive
    ? {
        first: archive.ceiling.third,
        deny: (m) => archive.ceiling.removed.find((n) => !m.includes(n)),
        aim: ['Xin Zhao', 'Maokai', 'Poppy'],
      }
    : attack(data, s, prior)
  const targets = archive?.targets || binds
  const moves = [],
    legal = [],
    natural = []
  const choose = (pool, candidate) => {
    if (!pool.length) throw Error('No legal continuation.')
    const standard = pool.includes(candidate) ? candidate : s.blanks.find((n) => pool.includes(n)) || pool[0]
    const selected = f.custom[moves.length]
    moves.push(pool.includes(selected) ? selected : standard)
    legal.push(pool)
    natural.push(standard)
  }
  choose(s.opponents, guide.first)
  const third = moves[0]
  const orders = s.orders.filter((o) => o.third === third)
  for (let i = 1; i < 5; i++) {
    const now = moves.slice(1)
    const options = s.free.filter(
      (n) =>
        !moves.includes(n) &&
        orders.some(
          (o) =>
            n !== o.fourth &&
            !now.includes(o.fourth) &&
            [...o.lasts.keys()].some((a) => n !== a && !now.includes(a)),
        ),
    )
    choose(options, i % 2 ? guide.deny(moves) : targets[i / 2 - 1])
  }
  const bans = moves.slice(1)
  const remaining = forks(s, third, bans)
  const relevant = (c) => !c.unavailable && free(c, moves)
  const assessed = remaining
    .map((o) => {
      const safe = prior.filter((c) => relevant(c) && faceOrder(c, o, bans).ok)
      const aim = guide.aim.indexOf(o.fourth)
      const support = ['Morgan', 'Josedeodo', 'FBI'].reduce(
        (a, p) => a + (data.counts[p].champs[o.fourth]?.[0] || 0),
        0,
      )
      return { o, safe, order: aim < 0 ? 99 : aim, support }
    })
    .sort(
      (a, b) =>
        a.safe.length - b.safe.length ||
        a.order - b.order ||
        b.support - a.support ||
        keyOrder(a.o.fourth, b.o.fourth),
    )
  choose(
    remaining.map((o) => o.fourth),
    assessed[0].o.fourth,
  )
  return {
    moves,
    bans,
    legal,
    natural,
    assessed,
    guide,
    targets,
    third,
    fourth: moves[5],
    order: s.order(third, moves[5]),
  }
}

// A row is switchable only when the four the coach has already
// prepared stay put. Evaluate the entire policy, not the visible order.
// Store references to eligible cards, never arbitrary URL content.
const replacements = new WeakMap()
function alternatives(study, choice) {
  const { four, repair } = choice
  if (repair.retained !== 4) return []
  if (!replacements.has(choice)) {
    const list = study.s.cards.filter((c) => {
      if (four.filter((p) => p.strong).length + Number(c.strong) < 3) return false
      const result = auditSet(study.s, [...four, c])
      return result && result.failures.length === 0
    })
    // A repeated champion is safe only if each pick order still has
    // three pairwise disjoint replies. Keep the film's original grid intact.
    const used = four.reduce((mask, c) => mask | c.mask, 0)
    const required = !study.proof.valid.some((rows) => rows.every((c) => four.some((p) => p.key === c.key)))
    const extra =
      list.length && required
        ? study.s.cards.filter((c) => {
            if (!(used & c.mask) || four.some((p) => p.key === c.key)) return false
            const result = auditSet(study.s, [...four, c], binds, true)
            return result && !result.failures.length
          })
        : []
    replacements.set(choice, [...list, ...extra])
  }
  return replacements.get(choice)
}

export function replay(data, f) {
  const study = exploreFifth(data, f.bits)
  const { s, proof } = study
  const choice = fifthChoice(study, f.menu)
  const { four, repair, short } = choice
  const opening = study.original[f.menu]
  const archive = f.page === 'limit' ? patchChoice(data, f.inclusive) : null
  const attacked = archive ? archive.selected.map((c) => s.index.get(c.key)) : four
  const sequence = path(data, s, attacked, f, archive)
  const { bans, moves, order, targets, natural } = sequence
  const standard = f.page === 'limit' || f.mode !== 'short' || !short ? repair : short
  const eligible = ['fix', 'echo'].includes(f.page) && standard === repair ? alternatives(study, choice) : []
  const replacement = eligible.find((c) => c.key === f.alternate)
  const plan =
    archive ||
    (replacement
      ? {
          ...repair,
          selected: [...four, replacement],
          audit: auditSet(s, [...four, replacement], binds, true),
        }
      : standard)
  const brief = ['open', 'try', 'file', 'cut'].includes(f.page)
  const shown = f.page === 'open' ? 0 : ['try', 'file'].includes(f.page) ? 5 : 6
  // Always rebind rows to the active board, including its start rule.
  const cards = brief ? four : plan.selected.map((c) => s.index.get(c.key))
  const past = archive?.archive || data.fifth.archive
  const rows = cards.map((c, i) => {
    const stop = moves.slice(0, shown).findIndex((n) => top(c).includes(n))
    const hit = faceOrder(c, order, bans)
    const record = past.pairs[c.key]
    const below = archive && f.high && (record?.prior || 0) <= archive.ceiling.limit
    const ready = !c.unavailable && !below && hit.ok
    const added = !opening.some((p) => p.key === c.key)
    return { c, i, key: c.key, hit, stop, ready, record, added, below }
  })
  const legal = rows.filter((r) => r.ready)
  const choices = legal.filter((r) => r.added)
  const orderSafe = sequence.assessed.filter((r) => r.safe.length)
  const customBan = [2, 4].some((i) => moves[i] !== natural[i])
  const fallback = legal.find((r) => r.key === f.focus) || choices[0] || legal[0] || null
  const last = fallback?.hit.live.includes(f.last)
    ? f.last
    : fallback?.hit.live.includes('Ezreal')
      ? 'Ezreal'
      : fallback?.hit.live[0] || null
  const config = {
    case: 'fifth-' + f.bits,
    opener: 'Annie',
    goal: 'react',
    third: moves[0],
    bans,
    fourth: moves[5],
  }
  const exceptions = data.fifth.singles
  return {
    ...sequence,
    targets,
    study,
    proof,
    f,
    archive,
    brief,
    rows,
    eligible,
    legalRows: legal,
    orderSafe,
    repair,
    short,
    plan,
    four,
    opening,
    shown,
    customBan,
    fallback,
    last,
    config,
    exceptions,
  }
}

// A local stress test. Distinguish the extra pair's contribution from
// a position already covered by one of the four. Keep both picks fixed.
export function firstMove(r) {
  const mask = r.four.reduce((m, c) => m | c.mask, 0)
  const fresh = r.eligible.filter((c) => !(mask & c.mask))
  const reused = r.eligible.filter((c) => mask & c.mask)
  const check = (bans) => (c) => {
    const start = supplied('river', c.start, ['annie'])
    return start.length >= 2 && faceOrder({ ...c, start }, r.order, bans).ok
  }
  const holds = check(r.bans)
  const old = r.four.some(holds)
  const live = r.eligible.filter(holds)
  let edit = null
  if (!old && live.length && !r.customBan) {
    // Removing a ban can reopen an ending or a prepared reply. Re-test all
    // five pairs, with the other bans and the original final pick pool.
    const targets = new Set(live.flatMap(top))
    for (const i of [3, 1]) {
      for (const name of targets) {
        if (r.moves.includes(name) || !r.legal[i].includes(name)) continue
        const bans = [...r.bans]
        bans[i - 1] = name
        if (![...r.order.lasts.keys()].some((n) => !bans.includes(n))) continue
        if (![...r.four, ...r.eligible].some(check(bans))) {
          edit = { i, name, from: r.moves[i] }
          break
        }
      }
      if (edit) break
    }
  }
  // Rejection as a universal fifth need not rule out a pair for this one ending.
  const outside =
    !old && !live.length
      ? r.study.s.cards.filter(holds).sort((a, b) => (b.record?.prior || 0) - (a.record?.prior || 0))
      : []
  return { fresh, reused, old, live, edit, outside }
}

export function normalize(data, f) {
  const r = replay(data, f)
  const custom = edits.map((k, i) => (f.custom[i] === r.moves[i] ? r.moves[i] : null))
  return {
    ...f,
    custom,
    alternate: r.eligible.some((c) => c.key === f.alternate) ? f.alternate : null,
    focus: r.fallback?.key === f.focus ? f.focus : null,
    last: r.fallback?.hit.live.includes(f.last) ? f.last : null,
  }
}

export function adjustFifth(data, prev, what, value) {
  let f = { ...prev, focus: null, last: null }
  if (what === 'scene') {
    const page = pages.includes(value) ? value : 'open'
    const bits = indexOf(page) < 3 ? 0 : indexOf(prev.page) < 3 ? 1 : f.bits
    f = { ...f, page, bits, high: false, guess: '', minute: 15 }
    if (page === 'open' || page === 'limit' || prev.page === 'limit') f.custom = []
    if (page === 'open') f.mode = 'add'
    if (['try', 'file'].includes(page)) f.custom = f.custom.slice(0, 5)
  } else if (what === 'menu') f = { ...startFifth(), menu: +value }
  else if (what === 'bit')
    f = {
      ...f,
      page: indexOf(f.page) < 3 ? 'cut' : f.page === 'echo' ? 'fix' : f.page,
      bits: f.bits ^ +value,
      alternate: null,
      custom: [],
      high: false,
    }
  else if (what === 'swap') f = { ...f, page: 'fix', alternate: value, guess: '', minute: 15 }
  else if (what === 'probe') {
    const r = replay(data, prev)
    const { edit } = firstMove(r)
    const custom = [...r.moves]
    if (edit) custom[edit.i] = edit.name
    f = { ...f, custom }
  } else if (what === 'repair') {
    // Compare before the bans. Replay the default defense from scratch.
    f = {
      ...f,
      page: 'fix',
      mode: value,
      alternate: null,
      custom: [],
      bits: value === 'short' ? f.bits | 16 : f.bits & 15,
      guess: '',
    }
  } else if (what === 'play') {
    const [idx, name] = value.split('|')
    const custom = f.custom.slice(0, +idx)
    custom[+idx] = name || null
    f = {
      ...f,
      custom,
      page: f.page === 'open' ? 'try' : +idx === 5 && f.page === 'try' ? 'cut' : f.page,
      high: false,
    }
  } else if (what === 'reset') f = { ...f, custom: [], high: false }
  else if (what === 'relax') f = { ...f, inclusive: !f.inclusive }
  else if (what === 'raise') f = { ...f, high: !f.high }
  else if (what === 'vote') f = { ...prev, guess: value }
  else if (what === 'time') f = { ...prev, minute: +value }
  else if (what === 'focus') f = { ...f, focus: value }
  else if (what === 'last') f = { ...prev, last: value }
  return normalize(data, f)
}
