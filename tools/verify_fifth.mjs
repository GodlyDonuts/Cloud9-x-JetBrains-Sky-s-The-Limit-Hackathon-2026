// Read only the released desk (the same JSON the offline application sees).
import { readFileSync } from 'node:fs'
import { exploreFifth, fifthChoice, patchChoice } from '../metis/public/fifth-solver.js'
import { startFifth, adjustFifth, readFifth, writeFifth, replay } from '../metis/public/fifth-play.js'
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
  const { total, remaining, live, valid } = proof
  // Every selectable replacement must survive URL restoration. Export
  // the complete list for comparison with a separate Python enumeration.
  const swaps = view.original.map((first, menu) => {
    const args = { ...startFifth(), bits: i, menu, page: 'fix' }
    const { eligible } = replay(data, args)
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
