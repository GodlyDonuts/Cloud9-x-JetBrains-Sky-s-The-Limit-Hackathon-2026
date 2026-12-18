// The opponent must choose the script before either of Cloud9's closing
// picks. Every mark in the ring is one role-complete pair in this branch.
import { portrait } from './map.js'
import { gallery } from './riot/gallery.js'
import { topSwitches } from './wave-challenge.js'

const label = (ban) => (ban === 'Other' ? 'Other ban' : ban)
const status = (row) =>
  row.stolen
    ? 'Stolen'
    : row.passes
      ? 'Holds'
      : !row.qualified
        ? 'No plan'
        : row.mode === 'side'
          ? 'Short on peel'
          : 'No opening'
const pairOrder = (a, b) =>
  Number(b.passes) - Number(a.passes) ||
  Number(b.stolen) - Number(a.stolen) ||
  Number(b.qualified) - Number(a.qualified) ||
  a.pair.join().localeCompare(b.pair.join())
export const art = (c) => `<img class="prArt" src="riot/${gallery[c]}" data-name="${c}" alt="">`

export async function precommit(api, variant, second) {
  const args = { variant }
  const [table, test] = await Promise.all([
    api('wave-scripts', args),
    api('wave-scripts', { ...args, second }),
  ])
  if (!test.fixed || !table.rows.find((r) => r.ban === second)?.order)
    throw Error('This proposed Liquid response cannot be committed before the Cloud9 pair.')
  return { table, test }
}

function ring(ctx, test) {
  const ticks = test.rows
    .slice()
    .sort(pairOrder)
    .map((row, i) => {
      const starts = row.qualified && !row.stolen
      const colour = row.passes || row.stolen ? 'var(--river)' : starts ? 'var(--side)' : '#647282'
      return `<path transform="rotate(${(360 * i) / test.rows.length})" stroke="${colour}" d="M0 -113 V${starts ? -94 : -102}"/>`
    })
    .join('')
  return `<button class="prRing" data-do="wvLedgerPairs">
    <svg viewBox="-120 -120 240 240" aria-hidden="true">
      <circle r="117" fill="#06111d" stroke="#ae975f" stroke-width=".8"/>
      <circle r="89" stroke="#665944" stroke-width=".7" fill="none"/>
      <g fill="none" stroke-width="4">${ticks}</g>
    </svg>
    <span class="prCore">
      <small>Cloud9</small>
      <strong>${test.passes}<i> / ${test.roles}</i></strong>
      <span>pairs hold</span>
      <b>Inspect ${ctx.icon('arrow', 13)}</b>
    </span>
  </button>`
}

export function proofFigure(ctx, s) {
  const { test: t, table: d } = s.proof
  return `<div class="prFigure">
    <div class="prHead"><span>Liquid can name both picks now</span>
      ${ctx.button('wvScriptBook', 'Change Cloud9’s ban ' + ctx.icon('down', 16), 'plain')}</div>
    <div class="prImage">
      ${[
        [17, t.fourth],
        [20, t.last],
      ]
        .map(
          ([turn, c]) => `<div class="prPick">${art(c)}
        <span><small>${turn}　/　${turn === 17 ? 'Fourth' : 'Last'}</small><strong>${c}</strong></span>
      </div>`,
        )
        .join('')}
      ${ring(ctx, t)}
    </div>
    <div class="prCounts">
      <span><i></i>${t.roles - t.qualified} miss the setup</span>
      <span><i></i>${t.qualified} fall short on peel</span>
      <span>${t.stolen} can take ${t.last}</span>
    </div>
    <div class="prPrior">Together in <strong>${t.prior.length} of ${d.games}</strong> earlier Liquid games. ${t.prior.length ? 'Either pick order counts.' : 'Their willingness to play it is unknown.'}</div>
  </div>`
}

export function proofDecision(ctx, s) {
  const { button, icon } = ctx
  const { test: t, table: d } = s.proof
  const source = s.second === t.ban
  const pressure = t.tools.start
  const best = Math.max(0, ...t.rows.filter((r) => r.qualified).map((r) => r.tools.reset?.length || 0))
  const tests = t.rows.filter((r) => r.qualified)
  const peel = tests.length && tests.every((r) => r.failures.includes('exit'))
  return `<div class="eyebrow">Cloud9 banned ${label(t.ban)}</div>
    <h2>${source ? 'Drop <em>this line.</em>' : `${t.last} <em>still works.</em>`}</h2>
    <p>${peel ? `${pressure.join(', ')} can all start a fight. Cloud9’s four have at most ${best} ways out.` : 'No Cloud9 pair covers this last pick under the current rules.'} Cloud9 can’t deny ${t.last} in this pool.</p>
    ${source ? topSwitches(ctx, s) : `<div class="prLocked">${s.ruling.changed.join(' and ')} counted as engage before bans. ${ctx.button('wvTryBan', 'Return to the ' + s.second + ' ban', 'textlink', s.second)}</div>`}
    <div class="wvActions">
      ${button('wvReserve', 'Test Gragas jungle ' + icon('arrow'), 'primary')}
      ${button('wvScriptBook', d.book.length + ' Liquid responses cover ' + d.covered.bans + ' bans ' + icon('arrow', 15), 'textlink')}
      ${button('wvCredit', source ? 'Reset the engage test' : 'Reset to the original line', 'textlink', 'reset')}
    </div>`
}

export function ledgerPairs(ctx, s) {
  const { test: t } = s.proof
  const show = (r) => `<tr>
    <th scope="row"><span class="prPair">${r.pair.map(portrait).join('')} <span>${r.pair.join(' + ')}
       <small>${r.pair.map((c) => Object.keys(r.roles).find((k) => r.roles[k] === c)).join(' + ')}</small></span></span></th>
    <td>${r.qualified ? r.tools.reset?.join(' + ') || 'None' : '—'}</td>
    <td>${status(r)}</td></tr>`
  return `<div class="eyebrow">Modeled · ${label(t.ban)} ban · ${t.fourth} fourth · ${t.last} last</div>
    <h3>Can Cloud9 take ${t.last} first?</h3>
    <p>${t.stolen} of ${t.roles} pairs can deny the last pick. ${t.possible ? 'Check joint role availability.' : `${t.last} is outside Cloud9’s supported pool.`} ${t.qualified} pairs have an initial map plan. Check those against ${t.tools.start.join(', ')}.</p>
    <p>Each row counts one pair in either order. We test all role assignments and show the strongest available peel among the four. A pair with no setup fails the job check before we count peel.</p>
    <div class="tablewrap"><table class="prAudit"><thead><tr><th scope="col">Pair and roles</th><th scope="col">Peel</th><th scope="col">Check</th></tr></thead>
     <tbody>${t.rows.slice().sort(pairOrder).map(show).join('')}</tbody>
    </table></div>`
}

export function scriptBook(ctx, s) {
  const { table: d, test: t } = s.proof
  const orders = d.book
    .map((p) => {
      const entries = d.rows.filter((a) => a.order?.fourth === p.fourth && a.order.last === p.last)
      const n = entries.reduce((sum, r) => sum + r.size, 0)
      const exemplar =
        entries.find((r) => r.ban === t.ban) || entries.find((r) => r.ban !== 'Other') || entries[0]
      const names = n === 1 ? label(exemplar.ban) + ' banned' : n + ' other bans'
      return {
        n,
        row: `<tr><td>${names}</td><td>${portrait(p.fourth)} ${p.fourth}</td>
    <td>${portrait(p.last)} ${p.last}</td><td>${p.prior.length} / ${d.games}</td></tr>`,
      }
    })
    .sort((a, b) => a.n - b.n)
    .map((r) => r.row)
  return `<div class="eyebrow">After Liquid bans ${d.first}　/　Model</div>
    <h3>${d.book.length} orders cover ${d.covered.bans} bans.</h3>
    <p>Liquid sees Cloud9’s final ban, then commits both remaining names. Cloud9 can’t steal the last pick or pass either map test. The last column counts earlier Liquid games with both picks in either order.</p>
    <div class="tablewrap"><table class="prAudit prOrders"><thead><tr><th>Cloud9</th><th>17 · Fourth</th><th>20 · Last</th><th>Together</th></tr></thead><tbody>${orders.join('')}</tbody></table></div>
    <p>${d.solutions} shortest menus. Each needs at least ${d.fewestNames} champions and ${d.fewestNew} pairs absent from the earlier team games. This example favors familiar pairs, then fewer champions, then alphabetical order.</p>
    <h3>Only use pairs Liquid has played?</h3>
    <p>That leaves ${d.familiar.bans} of ${d.bans} bans covered, even counting either pick order. ${d.rows
      .filter((r) => r.options.some((o) => o.prior.length))
      .map((r) => `${label(r.ban)} ban only.`)
      .join(' ')}</p>
    <div class="eyebrow">Change Cloud9’s ban · ${d.effects} distinct effects</div>
    <p>${d.rows.find((r) => r.ban === 'Other').size} bans leave both pools untouched. They share the Other entry. Each choice below runs a concrete draft through turn 20.</p>
    <div class="prBans">${d.rows
      .map(
        (
          r,
        ) => `<button class="plain" data-do="wvTryBan" data-val="${r.ban}" aria-pressed="${r.ban === t.ban}">
      <span>${label(r.ban)}</span><small>${r.order.fourth} → ${r.order.last}</small>${ctx.icon('arrow', 15)}</button>`,
      )
      .join('')}</div>`
}
