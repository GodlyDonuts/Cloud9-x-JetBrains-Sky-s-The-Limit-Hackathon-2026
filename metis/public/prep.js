import { portrait } from './map.js'
import { label, quantify, lineup, artwork, shortDay, club, playerRoles } from './partners.js'
import { assumptions } from './switch-desk.js'

const basis = () => ({
  variant: 'sequential',
  situation: null,
  mode: 'book',
  menu: null,
  excluded: [],
  removed: null,
  old: null,
})
const metric = (s) => s.d[s.mode]
const book = (s) => s.d.tested || metric(s)
const card = (s, i) => s.d.cards.find((t) => t.id === i)
const cards = (s) => (book(s)?.ids || []).map((i) => card(s, i))
const defeated = (s) => s.d.tested?.obstructions || s.d.impossible
const gap = (s) => defeated(s).reduce((n, a) => n + a.count, 0)
const same = (a, b) => a.length === b.length && a.every((i) => b.includes(i))
const count = (n) => ['No', 'One', 'Two', 'Three', 'Four', 'Five'][n] || n
const banName = (q) => (q.first === 'Other' ? 'Other × ' + q.count : q.first)
const signature = (c) =>
  playerRoles
    .filter((x) => c.roles[x])
    .map((r) => r + ' ' + c.roles[r])
    .join(' / ')
const pairName = (c) => c.pair.join(' + ')
const duty = (c) =>
  c.mode === 'river'
    ? 'Group and force river'
    : c.holder === c.mover
      ? `${c.solo} side · ${c.mover} clears, then rotates`
      : `${c.solo} side · ${c.holder} clears, ${c.mover} rotates`
const prior = (c) => (c.earlier.length ? quantify(c.earlier.length, 'co-start') : 'New pair')
const pace = (c) => (c.mode === 'river' ? 'River' : 'Side')
const viewCost = (b) =>
  b ? `${quantify(b.plans, 'plan')} · ${quantify(b.newPairs, 'new pair')}` : 'No full answer'
const novelty = (s) => [
  ...new Map(
    cards(s)
      .filter((c) => !c.earlier.length)
      .map((c) => [signature(c), c]),
  ).values(),
]
const byName = (s, n) => book(s)?.policy.find((q) => q.first === n)
const bannedRoles = (s, id) =>
  s.d.cards.filter((c) => signature(c) === signature(card(s, id))).map((c) => c.id)
function mappedDrill(s) {
  // Stress the Wukong response against the top who appeared in the
  // recorded match. Require an assigned answer, even on edited menus.
  if (s.situation || !['sequential', 'yunara_clear'].includes(s.variant)) return null
  const one = byName(s, 'Annie')
  const fourth = 'Wukong',
    last = 'Shen'
  const chosen = one?.assignments.find((t) => t.fourths.includes(fourth))
  if (!chosen || !one.second || one.second === 'Other' || one.second === last) return null
  const c = card(s, chosen.id)
  if (c.mode !== 'side' || c.mover !== 'Twisted Fate' || c.pair.includes(last)) return null
  return { variant: s.variant, first: one.first, second: one.second, fourth, last, card: c }
}
function initialNames(s) {
  const special = s.removed !== null && gap(s) ? card(s, s.removed) : novelty(s)[0] || cards(s)[0]
  return special
    ? Object.keys(special.roles).map((role) => [role, special.roles[role]])
    : [
        ['Mid', 'Twisted Fate'],
        ['Support', 'Lulu'],
      ]
}
function headline(s) {
  const b = book(s),
    r = defeated(s),
    n = gap(s)
  if (n) {
    const names = new Intl.ListFormat('en', { type: 'disjunction' }).format(r.map((t) => t.name).slice(0, 3))
    return {
      line: `${count(n)} ${n === 1 ? 'ban' : 'bans'} <em>break${n === 1 ? 's' : ''} it.</em>`,
      body:
        s.removed !== null
          ? `Remove ${pairName(card(s, s.removed))}. Liquid can now break the plan by banning ${names}${r.length > 3 ? ', among others' : ''}.`
          : `Even the best reply to ${r[0].name} leaves a gap. Test the blocking fourth picks.`,
    }
  }
  if (!b) return { line: 'No complete <em>answer.</em>', body: 'Try different pool or map requirements.' }
  const isOne = b.newPairs === 1 && s.d.oneNew.length === 1 && !s.d.excluded.length
  const small = s.mode === 'minimumBook' && !s.d.tested
  const line = small
    ? `${count(b.plans)} <em>plans.</em>`
    : `${count(b.newPairs)} new <em>${b.newPairs === 1 ? 'pair.' : 'pairs.'}</em>`
  let body =
    novelty(s).length === 2
      ? `Prepare ${novelty(s).map(pairName).join(' and ')} alongside the familiar answers.`
      : `${quantify(b.plans, 'assigned plan')} cover all ${s.d.incomingCount} incoming bans with ${quantify(b.newPairs, 'new role pair')}.`
  if (isOne)
    body = `Only ${Object.values(s.d.oneNew[0].roles).join(' + ')} can close every gap left by Cloud9’s previous pairs.`
  return { line, body }
}

const scopeLabel = (q) =>
  'Morgan extra tops · ' +
  (q.allow.map((n) => (n === 'Gwen' && q.gwenLast ? 'Gwen (last only)' : n)).join(', ') || 'none') +
  '　/　Join Wukong · ' +
  (q.joins.join(', ') || 'none')
const scopeBanner = (s) =>
  s.situation ? `<a href="#travel" class="pbTransfer">${scopeLabel(s.situation)}　↗</a>` : ''
function mast(ctx, s) {
  const { button, icon } = ctx
  return `<div class="lpMast pbMast">
   ${s.situation ? `<a href="#travel">${icon('back', 16)} Player history</a>` : `<a href="#switch">${icon('back', 16)} Closing bans</a>`}
   <div class="lpMeta">C9 × TL　/　Before turn 15</div>
   ${button('pbAssume', assumptions[s.variant][0] + icon('down', 14), 'plain')}
   ${button('pbProof', 'How it works', 'plain')}
   ${button('pbReset', icon('reset', 15) + ' Reset', 'plain')}
  </div>`
}
function stage(ctx, s) {
  const { line, body } = headline(s)
  const issue = gap(s),
    d = s.d
  return `<div class="pbStage ${issue ? 'pbTrouble' : ''}">
  ${initialNames(s)
    .map(
      ([role, c], i) => `<div class="pbWing pbW${i}" data-art="${c}">
    ${artwork(c)}
    <span><small>${ctx.icon(role, 15)} ${book(s) || s.removed !== null ? d.players.F[role] + '　/　' + role : 'Cloud9 opening'}</small>${c}</span>
   </div>`,
    )
    .join('')}
  <div class="pbReport">
    <div class="lpMeta">${issue ? 'Model · Gaps' : 'Model · Covered'}　/　${d.incomingCount - issue} of ${d.incomingCount} bans</div>
    <h1>${line}</h1>
    <p>${body}</p>
  </div>
 </div>`
}
function onCard(ctx, s, c) {
  const id = c.id
  const { icon } = ctx
  return `<div class="pbDuo">
  <button class="plain pbDuty" data-do="pbDuty" data-val="${id}">
    <span class="pbSeals">${c.pair.map(portrait).join('')}</span>
    <span><b>${pairName(c)}</b><small>${duty(c)}</small></span>
    <em class="${c.earlier.length ? '' : 'pbUnused'}">${prior(c)}</em>
  </button>
  <button class="plain pbRemove" data-do="pbRemove" data-val="${id}" aria-label="Remove ${pairName(c)} in these roles" title="Remove this role pairing">${icon('close', 18)}</button>
 </div>`
}
function ledger(ctx, s) {
  const d = s.d,
    { button, icon } = ctx
  const b = book(s),
    v = metric(s)
  const choices = cards(s).sort((a, b) => a.earlier.length - b.earlier.length)
  const tied = v?.ties?.length || 0
  return `<section class="pbList">
  <div class="pbRow"><h2>${b ? quantify(b.plans, 'plan') : 'No complete plan'}</h2>
   ${b ? button('pbEdit', 'Edit plans ' + icon('settings', 15), 'plain') : button('pbAssume', 'Change a rule', 'textlink')}
   ${tied > 1 ? button('pbTies', tied + ' tied menus ' + icon('arrow', 14), 'plain') : ''}
  </div>
  ${b ? choices.map((c) => onCard(ctx, s, c)).join('') || '<p>No plan selected. Add an available answer or restore a complete menu.</p>' : `<p>${assumptions[s.variant][1]} A complete closing book is impossible under this rule. Keep other controls fixed and examine the uncovered fourths.</p>`}
  <div class="pbRow pbCompare">
    ${b && !s.d.excluded.length ? ['book', 'minimumBook'].map((mode) => `<button class="plain" data-do="pbMode" data-val="${mode}" aria-pressed="${!s.menu && mode === s.mode}">${mode === 'book' ? 'Fewest new pairs' : 'Fewest plans'} <span>${viewCost(s.d[mode])}</span></button>`).join('') : ''}
    ${s.old ? button('pbUndo', icon('back', 16) + ' Undo change', 'plain') : ''}
  </div>
 </section>`
}
function table(ctx, s) {
  const { button, icon } = ctx
  const b = book(s)
  const h = gap(s),
    d = s.d
  const lost = defeated(s)
  const counter = b?.policy?.find((r) => r.second && r.first === 'Annie') || b?.policy?.find((r) => r.second)
  const target = novelty(s)[0]
  const broken = h && s.menu
  const pins = broken ? s.repair?.[s.mode] : null
  const shorter = broken && metric(s)
  return `<section class="pbGrid">
  <div class="pbRow"><h2>${h ? 'What breaks?' : 'Play their ban'}</h2>${h ? button('pbGaps', 'See the failures ' + icon('arrow', 14), 'textlink') : button('pbAll', 'All responses ' + icon('arrow', 14), 'textlink')}</div>
  ${
    !b
      ? `<div class="pbFailure">${lost.map((l) => button('pbGaps', `${label(l.name)} <span>Blocks the book ${icon('arrow', 14)}</span>`, 'plain')).join('')}</div>`
      : `<div class="pbCells" role="group" aria-label="Liquid final ban by distinct effect">${b.policy
          .map((q) => {
            const works = q.second !== null
            return `<button class="plain pbCell ${works ? '' : 'pbGap'}" data-do="pbBan" data-val="${q.first}" title="${banName(q)} · ${works ? 'See Cloud9 reply' : 'No answer'}">
      ${q.first === 'Other' ? `<span class="pbOther">${q.count}</span>` : portrait(q.first)}
      <span>${q.first}</span>
      <span class="srOnly">${works ? 'See reply' : 'No matching answer'}</span>
     </button>`
          })
          .join('')}</div>`
  }
   ${
     h
       ? `<p>${broken ? (pins ? `Keeping the other plans costs ${quantify(pins.plans - b.plans, 'addition')}. ${viewCost(pins)} in total.` : 'No repair retains these constraints. Try another pairing or rule.') : 'All eligible plans together still leave ' + quantify(h, 'incoming ban') + ' open.'}</p>
    <div class="pbBottom">
     ${pins ? button('pbFix', 'Keep the rest ' + icon('arrow', 15), 'primary') : button('pbAssume', 'Change the rules', 'primary')}
     ${shorter ? button('pbRebuild', 'Rebuild · ' + viewCost(shorter), 'textlink') : button('pbGaps', 'Inspect the gap', 'textlink')}
    </div>`
       : `<p>${d.effectCount} distinct effects. Other groups ${b.policy.find((r) => r.first === 'Other')?.count || 0} legal bans that leave the same options. Choose one to see Cloud9’s answer.</p>
    <div class="pbBottom">
      ${!s.situation && s.variant === 'sequential' && s.mode === 'book' && !s.d.tested && !s.excluded.length ? button('pbTravel', 'Can Liquid take Gwen? ' + icon('arrow', 16), 'primary') : target ? button('pbRemove', 'Remove ' + pairName(target) + ' ' + icon('arrow', 15), 'primary', target.id) : counter ? button('pbBan', 'Test ' + counter.firstExample, 'primary', counter.first) : ''}
      ${mappedDrill(s) ? button('pbTrial', 'Test on the Rift ' + icon('arrow', 14), 'textlink') : button('pbExport', 'Staff sheet ' + icon('arrow', 14), 'textlink')}
    </div>`
   }
 </section>`
}
function view(ctx, s) {
  const { button, icon } = ctx
  return `<article class="pbDesk">
  ${mast(ctx, s)}${scopeBanner(s)}${stage(ctx, s)}
  <div class="pbScreens${book(s)?.plans > 4 ? ' pbLong' : ''}">${ledger(ctx, s)}${table(ctx, s)}</div>
  <div class="ptBottom">
   ${button('pbProof', s.d.proof.baseFrontier + ' minimal menus · Inspect the search ' + icon('arrow', 15), 'plain')}
   ${button('pbExport', 'Export preparation sheet', 'plain')}
   ${s.situation ? `<a href="#travel">Review the player pool ${icon('arrow', 15)}</a>` : button('pbTravel', 'Scout Morgan in Korea ' + icon('arrow', 15), 'plain')}
  </div>
  <footer><span>MĒTIS　/　Preparation · Model</span>${button('about', 'Sources & assumptions　↗', 'plain')}</footer>
 </article>`
}

function readCard(ctx, s, c) {
  const { button, icon } = ctx
  const b = book(s)
  const impacts = b?.deletion.find((r) => r.id === c.id)
  const uses = b?.policy.filter((r) => r.assignments.some((t) => t.id === c.id)) || []
  const breaks = impacts?.defeats || []
  return `<div class="lpNotes pbNotes"><div class="lpMeta">${pace(c)}　/　${prior(c)}</div>
  <h3>${pairName(c)}</h3>
  ${lineup(ctx, c.mapping, s.d.players.F, c.pair)}
  <p>${duty(c)}. ${c.mode === 'river' ? 'First contact from ' + c.tools.start.join(' and ') + '.' : 'Peel from ' + (c.tools.reset.join(' and ') || 'no one') + '.'}</p>
  <h4>Prior pair evidence</h4>
  ${c.earlier.map((g) => `<div class="lpLog"><span>${shortDay(g.at)} · ${club(g.vs)} G${g.game}</span><span>${g.patch}</span><span>Turns ${c.pair.map((n) => g.turns[n]).join(' + ')}</span></div>`).join('') || '<p>The players have shown the individual picks but have no recorded start together in these two roles. Private practice is unknown.</p>'}
  ${breaks.length ? `<h4>Lose this assignment</h4><p>${quantify(impacts.defeatCount, 'incoming ban')} can break the rest. ${breaks.join(' · ')}. ${impacts.repairs.length ? quantify(impacts.repairs.length, 'single-plan substitute') + ' available.' : 'No single new plan can repair the loss.'}</p>` : ''}
  <h4>Where the selected response uses it</h4>
  <div class="lpTeam">${uses.map((q) => button('pbBan', labelBan(q), 'plain', q.first)).join('') || 'Unused under this policy.'}</div>
  <p>These are representative choices. Multiple assignments can cover the same fourth.</p>
  ${mappedDrill(s)?.card.id === c.id ? button('pbTrial', 'Test against Wukong + Shen ' + icon('arrow', 14), 'textlink') : ''}
  ${button('pbRemove', 'Remove the role pair ' + icon('arrow', 15), 'primary', c.id)}
 </div>`
}
const labelBan = (q) => (q.first === 'Other' ? 'Other × ' + q.count : label(q.first))
function failures(ctx, s, filter) {
  const { button, icon } = ctx
  const rows = defeated(s).filter((q) => !filter || q.name === filter)
  const fix = s.repair?.[s.mode]
  const other = metric(s)
  const chosen = book(s)
  const repairName = (b) =>
    b?.ids
      .filter((i) => !chosen.ids.includes(i))
      .map((i) => pairName(card(s, i)))
      .join(', ')
  return `<div class="lpNotes pbNotes">
  <div class="lpMeta">Evidence of failure　/　${gap(s)} of ${s.d.incomingCount} bans</div>
  <h3>Find a counterexample</h3>
  <p>Cloud9 can change its final ban. Even the reply leaving the fewest gaps fails against at least one supported Liquid fourth under the selected plans.</p>
  ${rows
    .map(
      (
        q,
      ) => `<div class="lpRecord"><h4>${label(q.name)} <span>Liquid ban　/　${q.count} ${q.count === 1 ? 'name' : 'names'}</span></h4>
   ${
     q.witness
       ? `<p>Try banning ${q.witness.example}. ${q.witness.gaps.length} of ${q.witness.fourths} fourths stay open.</p>
    <div class="lpTeam">${q.witness.gaps.map(label).join('')}</div>`
       : '<p>No supported fourth pick remains.</p>'
   }</div>`,
    )
    .join('')}
  ${
    fix
      ? `<h4>Keep every remaining assignment</h4>
    <p>Add ${repairName(fix)}. That gives ${viewCost(fix)}.</p>${button('pbFix', 'Keep the rest ' + icon('arrow', 15), 'primary')}`
      : ''
  }
  ${
    s.menu && other
      ? `<h4>Rebuild with the same exclusions</h4>
    <p>${other.ids.map((i) => pairName(card(s, i))).join(' · ')}. ${viewCost(other)}.</p>
    ${button('pbRebuild', 'Rebuild the book', 'textlink')}`
      : ''
  }
  ${button('pbAssume', 'Review the rules', 'textlink')}
 </div>`
}

function policy(ctx, s, n) {
  const { button, icon } = ctx
  const p = byName(s, n)
  if (!p?.second) return failures(ctx, s, n)
  return `<div class="lpNotes pbNotes">
 <div class="lpMeta">C9 response　/　Turn 16</div>
 <h3>${p.firstExample} → ${p.secondExample}</h3>
 <p>After Liquid bans ${p.firstExample}, Cloud9 bans ${p.secondExample}. ${p.secondCount === 1 ? 'It is the only working ban with this menu.' : 'This is one of ' + p.secondCount + ' working bans with this menu.'} ${p.playedSecondChoices.includes(p.second) ? 'Previously played pairs cover every fourth.' : 'An unfamiliar role pair is needed after this ban.'}</p>
 ${p.assignments
   .map((q) => {
     const c = card(s, q.id)
     return `<div class="lpRecord"><h4>${pairName(c)} <span>${q.fourths.length} of ${p.fourths} fourths</span></h4>
    <p>${duty(c)}. ${prior(c)}.</p>
    <div class="lpTeam">${q.fourths.map((x) => button('pbDetail', label(x), 'plain', JSON.stringify([n, x, q.id]))).join('')}</div>
   </div>`
   })
   .join('')}
 <p>Choose a fourth above to inspect the assigned last-pick checks. This table assigns one working plan to each fourth.</p>
 ${p.secondCount > 1 ? `<h4>Working Cloud9 bans</h4><p>${p.secondChoices.join(' · ')}. Other represents all unavailable-to-both pool names that remain legal bans.</p>` : ''}
 ${
   s.situation
     ? scopeBanner(s)
     : `<p>Closing bans can use any eligible plan for this branch, including those left out of your menu.</p>
 ${button('pbBranch', 'Reoptimize this ban pair ' + icon('arrow', 15), 'primary', n)}`
 }
 </div>`
}

function details(ctx, s, d, key) {
  const [first, x, i] = JSON.parse(key),
    c = card(s, i)
  const a = d.line.answers.find((m) => m.assignments.some((t) => t.id === i))
  if (!a?.works || !a.trials.length || a.trials.some((t) => t.reasons.length))
    throw Error('This assignment did not replay. Reset the preparation book.')
  return `<div class="lpNotes pbNotes">
  <div class="lpMeta">${d.row.first}　/　${d.row.second}　/　${x}</div>
  <h3>${pairName(c)}</h3>
  ${lineup(ctx, c.mapping, s.d.players.F, c.pair)}
  <p>${duty(c)}. ${c.mode === 'side' ? `Peel available · ${c.tools.reset.join(' + ') || 'none'}. Need one for each engage.` : `${c.tools.start.length} engage and ${c.tools.reach.length} reach. At least one count must beat its match.`}</p>
  <h4>All ${a.trials.length} supported last picks</h4>
  ${a.trials.map((t) => `<div class="pbLast"><span>${label(t.last)}</span><span>${c.mode === 'side' ? 'Engage · ' + (t.tools.start.join(', ') || 'none') : 'Peel ' + t.tools.reset.length + '　/　Anchors ' + t.tools.anchor.length}</span></div>`).join('')}
  <p>Same assignment, same duties. Tools are staff assumptions. A late rotation or missing ultimate can defeat this plan on the Rift.</p>
  ${mappedDrill(s)?.card.id === c.id && first === 'Annie' && x === 'Wukong' ? ctx.button('pbTrial', 'Test against Wukong + Shen ' + ctx.icon('arrow', 14), 'primary') : ''}
  ${ctx.button('pbBan', 'Compare the fourths', 'textlink', first)}
 </div>`
}
function all(ctx, s) {
  return `<div class="lpNotes pbNotes">
  <div class="lpMeta">Each distinct incoming effect</div>
  <h3>Cloud9’s answers</h3>
  <p>The first name is Liquid’s ban. The second is a working Cloud9 reply, if one exists. Other groups champions outside both teams’ closing pools. The same name cannot be banned twice.</p>
  ${book(s)
    .policy.map((q) =>
      ctx.button(
        'pbBan',
        `<span>${labelBan(q)}</span><span>${q.second ? label(q.secondExample) : 'No response'} ${ctx.icon('arrow', 15)}</span>`,
        'plain ptRow',
        q.first,
      ),
    )
    .join('')}
 </div>`
}
function menus(ctx, s) {
  const optimum = metric(s),
    chosen = book(s)
  const common = optimum.ties[0].filter((i) => optimum.ties.every((row) => row.includes(i)))
  const always = common.map((i) => pairName(card(s, i))).join(', ')
  return `<div class="lpNotes pbNotes">
  <div class="lpMeta">Equal preparation cost　/　${viewCost(optimum)}</div>
  <h3>Which plans can change?</h3>
  <p>${always ? 'Every tied menu uses ' + always + '.' : 'No fixed assignment appears in every tied menu.'} Only the differences are shown below. The same two champions with different duties count as separate plans.</p>
  ${optimum.ties
    .map((row, i) =>
      ctx.button(
        'pbChoose',
        `<span>${row
          .filter((n) => !common.includes(n))
          .map((n) => `<b>${pairName(card(s, n))}</b><small>${duty(card(s, n))}</small>`)
          .join(
            '',
          )}</span><span>${same(row, chosen.ids) ? 'Current' : 'Choose'} ${ctx.icon('arrow', 15)}</span>`,
        'plain ptRow' + (same(row, chosen.ids) ? ' ptSeen' : ''),
        i,
      ),
    )
    .join('')}
 </div>`
}
function edit(ctx, s) {
  const b = book(s)
  return `<div class="lpNotes pbNotes">
  <div class="lpMeta">Manual test　/　${s.d.incomingCount - gap(s)} of ${s.d.incomingCount} bans covered</div>
  <h3>Test a set of plans</h3>
  <p>Toggle a single assignment to test this set. Removing a role pair from the main view rules out all of that pair’s duty assignments until restored.</p>
  ${ctx.button('close', 'Keep this set', 'primary')}
  ${s.d.cards
    .map((c) => {
      const present = b.ids.includes(c.id)
      const excluded = s.excluded.includes(c.id)
      return ctx.button(
        'pbToggle',
        `<span><b>${pairName(c)}</b><small>${signature(c)} · ${prior(c)}</small><small>${duty(c)}</small></span><span>${present ? 'Drop' : excluded ? 'Restore' : 'Add'} ${ctx.icon(present ? 'close' : 'arrow', 16)}</span>`,
        'plain ptRow' + (present ? ' ptSeen' : ''),
        c.id,
      )
    })
    .join('')}
 </div>`
}
function rules(ctx, s) {
  return `<div class="lpNotes pbNotes">
  <p class="lpMeta">Fresh solve　/　Cloud9 before turn 15</p>
  <h3>Which assumption fails?</h3>
  ${s.situation ? `${scopeBanner(s)}<p>Choosing a different rule below returns to Liquid’s own history. Use Player history to adjust Morgan’s extra picks or the engage scenario.</p>` : ''}
  <p>Changing the rule starts a new menu with all plans eligible. The evidence stays fixed. All changes except separate jobs, the lower Cloud9 threshold and Yunara’s clear inherit sequential clearance.</p>
  ${Object.entries(assumptions)
    .map(([k, [name, desc]]) =>
      ctx.button(
        'pbRule',
        `<span><b>${name}</b><small>${desc}</small></span><span>${k === s.variant ? 'Current' : 'Test'} ${ctx.icon('arrow', 15)}</span>`,
        'plain ptRow' + (k === s.variant ? ' ptSeen' : ''),
        k,
      ),
    )
    .join('')}
 </div>`
}
function evidence(ctx, s) {
  const d = s.d,
    h = d.proof
  return `<div class="lpNotes pbNotes">
  <div class="lpMeta">Full search · ${d.incomingCount} legal Liquid bans</div>
  <h3>What is one new pair worth?</h3>
  <p>Freeze game three before the last two bans. For every Liquid ban, Cloud9 can choose a different response. After Liquid’s fourth pick, one prepared five must keep its assigned map duties against every legal modeled fifth.</p>
  <p>Individual player and team start requirements come from the June study. Every assignment asks the two closing players to take specific champions in specific roles. An earlier game together in those roles counts as a co-start, in any draft order.</p>
  <p>We checked ${d.cards.length} assigned plans across ${d.effectCount} incoming ban effects. We discard any complete set that can lose a plan and still cover all possibilities. ${h.baseFrontier} sets survive before staff exclusions, ${h.frontier} after them.</p>
  ${
    d.viable
      ? `<h4>Two objectives</h4>
   <p>Minimize new pairs, then assignments　·　${viewCost(d.book)}.<br>Minimize assignments, then new pairs　·　${viewCost(d.minimumBook)}.</p>
   <h4>Can one new pair cover?</h4>
   ${d.oneNew.length ? d.oneNew.map((v) => `<p>${Object.values(v.roles).join(' + ')}. ${v.mustLeave.length ? 'Keep both open after ' + v.mustLeave.join(', ') + '.' : ''}</p>`).join('') : '<p>No single new pairing completes the existing repertoire.</p>'}`
      : '<p>The staff rule leaves no complete set. Keep the failed branches.</p>'
  }
  <p>This is a retrospective search. The plan counts say how much to prepare within one model. An unseen pair may already have private practice. Nothing here establishes a win rate.</p>
 </div>`
}

export function reportText(s) {
  const d = s.d,
    b = book(s)
  const lines = [
    'MĒTIS    /    Cloud9 vs Team Liquid    /    13 June 2026    /    Game 3',
    'Proposed preparation before action 15. Model only. No staff trials recorded here.',
    'OBSERVED    ' + d.prefix.join(' → '),
    'Earlier series picks locked    ' + d.locked.join(', '),
    'Scouting cutoff    ' + d.cutoff + ' UTC, excluding the series and a six-hour buffer.',
    '',
    'ASSUMPTION    ' + assumptions[s.variant][1],
    s.situation
      ? scopeLabel(s.situation) + '    /    Player history test · 2025 LCK top starts, ChainCC CC BY 4.0.'
      : 'Top pool    Liquid history only.',
    'Order    TL ban 15    C9 ban 16    TL pick 17    C9 pick 18 + 19    TL pick 20',
    'Each assignment must answer a fourth pick against every supported final reply.',
    'A prior pair means a co-start by these players in these roles before the cutoff.',
    'Verify the other three players separately. A prior pair can still require a new five.',
    'Incoming bans answered    ' +
      (d.incomingCount - gap(s)) +
      ' of ' +
      d.incomingCount +
      ' literal, ' +
      (d.effectCount - defeated(s).length) +
      ' of ' +
      d.effectCount +
      ' effects.',
    'Coverage is conditional on the player pools and map checks. No estimate of winning.',
    'PLAN SET    ' + viewCost(b),
  ]
  if (s.excluded.length)
    lines.push(
      'Excluded role pairs    ' + [...new Set(s.excluded.map((i) => signature(card(s, i))))].join(', '),
    )
  const position = (i) => 'Plan ' + (b.ids.indexOf(i) + 1)
  for (const c of cards(s)) {
    lines.push('', position(c.id) + '    ' + pairName(c) + '    /    ' + prior(c))
    lines.push(playerRoles.map((r) => r + '    ' + d.players.F[r] + ' on ' + c.mapping[r]).join('    |    '))
    lines.push(duty(c))
    if (c.earlier.length)
      lines.push(
        'Co-starts    ' + c.earlier.map((g) => g.at.slice(0, 10) + ' vs ' + g.vs + ' G' + g.game).join(', '),
      )
    if (c.mode === 'river')
      lines.push(
        'Engage    ' + c.tools.start.join(', ') + '    /    Reach    ' + (c.tools.reach.join(', ') || 'none'),
      )
    else lines.push('Peel with the four    ' + c.tools.reset.join(', '))
  }
  if (gap(s)) {
    lines.push('', 'UNANSWERED    Best remaining response shown, then the opposing fourths it misses.')
    for (const q of defeated(s))
      lines.push(
        q.name +
          '    ' +
          (q.witness
            ? 'try ' + q.witness.example + '    /    gaps vs ' + q.witness.gaps.join(', ')
            : 'No supported fourth'),
      )
  }
  if (b) {
    lines.push('', 'CONDITIONAL ANSWERS    Liquid ban → C9 ban    /    React after Liquid picks fourth.')
    for (const q of b.policy) {
      if (!q.second) continue
      lines.push(
        '',
        banName(q) + (q.first === 'Other' ? ' (e.g. ' + q.firstExample + ')' : '') + ' → ' + q.secondExample,
      )
      for (const a of q.assignments) lines.push('    ' + position(a.id) + ' against ' + a.fourths.join(', '))
    }
  }
  lines.push(
    '',
    'Verify picks and bans before using. Other represents names outside both closing pools.',
    '',
    'SCRIM PROMPT    Mark an actual call and its first failure. Keep all failed reps.',
    'Liquid ban __________    C9 ban __________    Liquid fourth __________    Plan ____',
    'Last reply __________    Cue __________    Time ______    Result __________________',
    'Who held the wave? __________    Who moved? __________    Which exit failed? ______',
    'Retest under changed assumption ___________________________________________________',
  )
  return lines.join('\n')
}

export function prepDesk({
  api,
  ctx,
  active,
  render,
  show,
  close,
  focus,
  fail,
  save,
  banDesk,
  rehearsal,
  travel,
}) {
  let s = basis(),
    gen = 0,
    loading = false,
    error = ''
  const queryModel = (situation, kind, query) =>
    situation ? api('travel', { kind, query, situation }) : api(kind, query)
  const remember = () => ({
    situation: s.situation,
    variant: s.variant,
    mode: s.mode,
    menu: s.menu,
    excluded: s.excluded,
    removed: s.removed,
  })
  async function solve(query, { keep = false, editOpen = false } = {}) {
    const v = ++gen
    loading = true
    try {
      const opts = { variant: query.variant, exclude: query.excluded }
      const menu = query.menu
      const result = await queryModel(query.situation, 'whole', menu ? { ...opts, menu } : opts)
      if (v !== gen) return
      let repair = null
      if (menu && result.tested.obstructions.length)
        repair = await queryModel(query.situation, 'whole', { ...opts, pin: menu })
      if (v !== gen) return
      const old = keep && s.d ? remember() : null
      s = { ...query, old, d: result, repair }
      error = ''
      if (!active()) return
      render()
      if (editOpen) {
        const drawer = document.querySelector('dialog')
        const pos = drawer.scrollTop
        show('Edit assignments', edit(ctx, s), true)
        drawer.scrollTop = pos
      } else {
        close()
        window.scrollTo(0, 0)
        focus('h1')
      }
    } catch (e) {
      if (v === gen) {
        error = e.message
        fail(e)
        if (active() && !s.d) render()
      }
    } finally {
      if (v === gen) loading = false
    }
  }
  function start(variant = 'sequential', situation = null, menu = null) {
    close()
    s = basis()
    error = ''
    solve({ ...basis(), variant, situation, menu })
    if (!active()) location.hash = 'prep'
  }
  function page() {
    if (!s.d && error) return `<p class="load">${ctx.esc(error)} ${ctx.button('pbReset', 'Retry')}</p>`
    if (!s.d) {
      if (!loading) solve(basis())
      return '<p class="load">Checking every incoming ban…</p>'
    }
    return view(ctx, s)
  }
  const wide = (title, h) => show(title, h, true)
  async function act(k, v) {
    if (k === 'pbReset') return solve({ ...basis(), situation: s.situation })
    if (!s.d || loading) return
    const b = book(s)
    switch (k) {
      case 'pbTravel':
        return travel()
      case 'pbTrial': {
        const token = ++gen
        const drill = mappedDrill(s)
        if (!drill) throw Error('Choose a menu with an assigned answer to Wukong.')
        return rehearsal(drill, () => active() && token === gen)
      }
      case 'pbExport':
        return save('metis-closing-' + s.variant + '.txt', reportText(s))
      case 'pbMode':
        return solve({ ...basis(), variant: s.variant, situation: s.situation, mode: v })
      case 'pbChoose':
        return solve({ ...remember(), menu: metric(s).ties[+v], removed: null }, { keep: true })
      case 'pbTies':
        return wide('Tied menus', menus(ctx, s))
      case 'pbProof':
        return wide('The search', evidence(ctx, s))
      case 'pbAssume':
        return wide('Staff assumptions', rules(ctx, s))
      case 'pbRule':
        return solve({ ...basis(), variant: v })
      case 'pbDuty':
        return wide('Assigned plan', readCard(ctx, s, card(s, +v)))
      case 'pbBan':
        return wide('Reaction to a ban', policy(ctx, s, v))
      case 'pbAll':
        return wide('Incoming bans', all(ctx, s))
      case 'pbEdit':
        return wide('Edit assignments', edit(ctx, s))
      case 'pbToggle': {
        const i = +v
        const menu = b.ids.includes(i) ? b.ids.filter((n) => n !== i) : [...b.ids, i]
        const allowed = bannedRoles(s, i)
        const excluded = s.excluded.filter((n) => !allowed.includes(n))
        return solve({ ...remember(), removed: null, menu, excluded }, { keep: true, editOpen: true })
      }
      case 'pbRemove': {
        const unavailable = bannedRoles(s, +v)
        const excluded = [...new Set([...s.excluded, ...unavailable])]
        return solve(
          { ...remember(), menu: b.ids.filter((i) => !excluded.includes(i)), excluded, removed: +v },
          { keep: true },
        )
      }
      case 'pbUndo':
        return solve(s.old)
      case 'pbGaps':
        return wide('Gaps in the menu', failures(ctx, s))
      case 'pbFix':
        return solve({ ...remember(), menu: s.repair[s.mode].ids, removed: null }, { keep: true })
      case 'pbRebuild':
        return solve({ ...remember(), menu: null, removed: null }, { keep: true })
      case 'pbDetail': {
        const token = ++gen
        const [first, fourth] = JSON.parse(v)
        const q = byName(s, first)
        const d = await queryModel(s.situation, 'hinge', {
          variant: s.variant,
          first: q.firstExample,
          second: q.secondExample,
          fourth,
        })
        if (active() && token === gen && document.querySelector('dialog')?.open)
          wide('Assigned last-pick test', details(ctx, s, d, v))
        break
      }
      case 'pbBranch': {
        const q = byName(s, v)
        return banDesk({
          variant: s.variant,
          first: q.firstExample,
          second: q.secondExample,
          fourth: 'Wukong',
          objective: s.mode === 'book' ? 'familiar' : 'compact',
        })
      }
    }
  }
  return { view: page, start, act }
}
