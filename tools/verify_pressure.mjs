// Compare the browser computation with the independent role-level checker.
// Read one variant at a time so CI does not have to retain every model.
import { deepStrictEqual as same, strictEqual as equal } from 'node:assert'
import { readFileSync } from 'node:fs'
import { compilePressure } from '../metis/public/relay-pressure.js'

const { line, roles, cells, counts, used } = JSON.parse(readFileSync(0, 'utf8'))
const start = performance.now()
const p = compilePressure(line, roles)
const cost = performance.now() - start
same(p.used, used)
equal(cells.length, p.classes)
equal(counts.length, p.distribution.size)
equal(
  p.total,
  counts.reduce((n, [, , k]) => n + k, 0),
)
for (const [early, late, count] of counts) equal(p.distribution.get(early + '|' + late), count)
const code = new Map(used.map((name, i) => [name, 1n << BigInt(i)]))
const blank = 1n << BigInt(used.length)
const deadlines = ['early', 'late']
for (const [bans, ...expect] of cells) {
  for (const [i, when] of deadlines.entries()) {
    const valid = p.unweighted(bans, when)
    const got = valid.reduce((o, n) => o | (code.get(n) || blank), 0n)
    equal(got, BigInt(expect[i]), [line.case, bans, when].join(' '))
    equal(valid.filter((n) => bans.includes(n)).length, 0)
    equal(
      valid.filter((n) => !code.has(n)).length,
      got & blank ? p.extra.length - bans.filter((n) => !code.has(n)).length : 0,
    )
  }
}
// Confirm that the next step displayed actually implements each objective.
for (const n of [...p.used, ...p.extra.slice(0, 2)])
  for (const intent of ['reserve', 'deny', 'open']) {
    const aim = p.forTarget(n, intent)
    for (const when of deadlines) {
      const live = aim.firsts(when)
      for (const first of [...used, ...p.extra.slice(0, 2)]) {
        if (!aim.eligible.includes(first)) continue
        const replies = aim.seconds(first, when)
        equal(live.includes(first), !!replies.length)
      }
    }
  }
if (['pin', 'pin-top'].includes(line.case)) {
  const policy = p.policy('Poppy', 'Gragas', 'late')
  equal(policy.plans.length, 1)
  equal(policy.check, 'Taliyah')
  same(policy.no, ['Gragas', 'Maokai'])
  same(policy.yes, ['Maokai', 'Gragas'])
  equal(p.policy('Poppy', 'Gragas', 'early'), null)
  let total = 0
  const misses = [0, 0]
  for (const first of p.available) {
    const second = policy.first(first)
    for (const third of p.available) {
      if (third === first || third === second) continue
      const bans = [first, second, third]
      const permitted = p.unweighted(bans, 'late')
      const last = policy.last(bans)
      equal(bans.includes('Poppy'), true)
      if (last) equal(permitted.includes(last), true)
      else equal(permitted.length, p.available.length - 3)
      for (const [i, list] of [policy.no, policy.yes].entries()) {
        const n = list.find((n) => !bans.includes(n))
        if (n && !permitted.includes(n)) misses[i]++
      }
      total++
    }
  }
  same(misses, [2, 4])
  equal(total, 19320)
}
console.log(
  '  browser: ' + cells.length + ' matching sets on both deadlines · ' + cost.toFixed(1) + ' ms to solve',
)
