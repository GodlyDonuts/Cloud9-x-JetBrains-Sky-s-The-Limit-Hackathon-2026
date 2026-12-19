// Read only the released desk (the same JSON the offline application sees).
import { readFileSync } from 'node:fs'
import { exploreFifth, fifthChoice, patchChoice } from '../metis/public/fifth-solver.js'
import {
  startFifth,
  firstMove,
  adjustFifth,
  readFifth,
  writeFifth,
  replay,
} from '../metis/public/fifth-play.js'
import { entryDrill } from '../metis/public/relay-rift.js'
import { supplied } from '../metis/public/relay-budget.js'
import assert from 'node:assert/strict'
const data = JSON.parse(readFileSync(0, 'utf8'))
const book = (rows) => rows.map((r) => [r.top, r.jungle])
const out = []
const patch = [false, true].map((mode) => {
  const plan = patchChoice(data, mode)
  return {
    book: book(plan.selected),
    limit: plan.ceiling.limit,
    patch: plan.patchLimit.limit,
    exact: plan.coreLimit.limit,
  }
})
for (let i = 0; i < 32; i++) {
  const t = performance.now()
  const view = exploreFifth(data, i)
  const { s, proof } = view
  const { repair } = fifthChoice(view)
  // Test the pair identified in the solver against the practice script.
  for (const c of s.cards)
    for (const tests of [[], ['annie'], ['leap'], ['annie', 'leap']]) {
      const start = supplied('river', c.start, tests)
      const drill = entryDrill({
        river: true,
        last: 'Ezreal',
        lost: [],
        d: { case: 'fifth-' + i, opener: 'Annie' },
        t: { tools: { start: c.start }, lasts: ['Ezreal'] },
        a: { mapping: { Top: c.top, Jungle: c.jungle } },
        tested: { start, eligible: true },
      })
      assert.equal(drill.diagnostic, start.length < 2)
      assert.equal(new Set(drill.starters).size, 2)
      assert.ok(drill.starters.every((n) => (drill.diagnostic ? c.start : start).includes(n)))
      if (i === 1 && c.key === 'Kennen|Wukong' && tests.includes('annie')) {
        assert.deepEqual(drill.starters, ['Kennen', 'Wukong'])
        assert.match(drill.turns[1][2], /^Kennen goes first/)
      }
      if (i === 1 && c.key === "K'Sante|Nidalee") assert.ok(!drill.starters.includes('Nidalee'))
    }
  const { total, remaining, live, valid } = proof
  // Every selectable replacement must survive URL restoration. Export
  // the complete list for comparison with a separate Python enumeration.
  const swaps = view.original.map((first, menu) => {
    const args = { ...startFifth(), bits: i, menu, page: 'fix' }
    const original = replay(data, args)
    const { eligible } = original
    if (i === 1) {
      const { fresh, reused, live, old, edit } = firstMove(original)
      assert.equal(fresh.length, 40)
      assert.equal(reused.length, 5)
      assert.deepEqual(live, reused)
      assert.equal(old, false)
      assert.ok(edit)
      const played = replay(data, adjustFifth(data, args, 'probe'))
      assert.equal(played.moves.filter((n, j) => n !== original.moves[j]).length, 1)
      assert.equal(played.moves[edit.i], edit.name)
      assert.deepEqual(firstMove(played).live, [])
      assert.equal(firstMove(played).old, false)
      if (menu === 0) {
        assert.equal(firstMove(played).outside.length, 13)
        assert.equal(firstMove(played).outside[0].key, "K'Sante|Wukong")
      }
      assert.deepEqual(replay(data, adjustFifth(data, played.f, 'reset')).moves, original.moves)
    }
    for (const c of eligible) {
      const f = adjustFifth(data, args, 'swap', c.key)
      const q = new URLSearchParams()
      writeFifth(q, f)
      const back = readFifth(q, data)
      const played = replay(data, back)
      assert.equal(back.alternate, c.key)
      assert.equal(played.plan.selected.at(-1).key, c.key)
      assert.equal(played.plan.audit.failures.length, 0)
      assert.ok(played.legalRows.length > 0)
    }
    return [book(first), book(eligible)]
  })
  out.push({
    swaps,
    cards: s.cards.length,
    orders: s.orders.length,
    total,
    remaining,
    live,
    valid: valid.map(book),
    count: repair.count,
    added: book(repair.selected),
    patch,
    ms: performance.now() - t,
  })
}
console.log(JSON.stringify(out))
