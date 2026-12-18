// Stream one Python result at a time, including ordering and error cases.
import { deepStrictEqual } from 'node:assert'
import { createInterface } from 'node:readline'
import { createRelayApi } from './portable-solver.mjs'

const input = createInterface({ input: process.stdin, crlfDelay: Infinity })
let solve,
  payload,
  count = 0
const elapsed = []
for await (const line of input) {
  if (!solve) {
    payload = JSON.parse(line)
    solve = createRelayApi(payload)
    continue
  }
  const [config, expected] = JSON.parse(line)
  let actual
  const start = performance.now()
  try {
    actual = solve(config)
  } catch (error) {
    actual = error.message
  }
  elapsed.push(performance.now() - start)
  try {
    deepStrictEqual(actual, expected)
  } catch (error) {
    console.error('Disagreement in query', count + 1, config)
    console.error(error.message.slice(0, 1250))
    process.exit(1)
  }
  if (++count === 1) {
    // After checking the desk itself, hide the comparison table. Recompute
    // all five guarantees independently for every tested branch.
    payload.desk.cases = {}
  }
  if (count % 500 === 0) console.log(count, 'matched')
}
elapsed.sort((a, b) => a - b)
const quantile = (p) => elapsed[Math.ceil(p * elapsed.length) - 1].toFixed(2)
console.log(
  count,
  'identical API replies · JS ms · p50',
  quantile(0.5),
  'p95',
  quantile(0.95),
  'maximum',
  quantile(1),
)
