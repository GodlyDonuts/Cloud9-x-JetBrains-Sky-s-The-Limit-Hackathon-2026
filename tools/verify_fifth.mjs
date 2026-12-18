// Read only the released desk (the same JSON the offline application sees).
import { readFileSync } from 'node:fs'
import { exploreFifth, fifthChoice, patchChoice } from '../metis/public/fifth-solver.js'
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
  out.push({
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
