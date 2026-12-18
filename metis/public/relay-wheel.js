import { asset } from './asset.js'
// Every bright arc is a complete opposing pair. Removing either endpoint
// cuts the arc. The full alternating game is consulted after a coach acts.
import {
  K,
  X,
  A,
  P,
  G,
  M,
  Z,
  caps,
  cta,
  face,
  icon,
  lead,
  plain,
  title,
  rule,
  pair,
  roleCaption,
  scenes,
  back,
  next,
  chevron,
  num,
  count,
} from './relay-ui.js'

export const seats = [P, G, M, K, X]
const layout = {
  [P]: [326, 322, 84, 74, 13, 334],
  [G]: [178, 154, 51, 58, 17, 407],
  [M]: [474, 154, 51, 67, 40, 401],
  [K]: [474, 490, 51, 31, 6, 384],
  [X]: [178, 490, 51, 55, 7, 412],
}
const equivalent = (e, f) => e.every((n) => f.includes(n))
function path(a, b) {
  const [x, y] = layout[a],
    [xx, yy] = layout[b]
  const u = (x + xx) / 2,
    v = (y + yy) / 2
  const spoke = a === P || b === P
  const bend = spoke ? 0 : 0.39
  return `M${x} ${y}Q${u + (u - 326) * bend} ${v + (v - 322) * bend} ${xx} ${yy}`
}
function scale(choices, spent) {
  // One graduation for each literal name legal at turn 14.
  const r = 288
  const marks = choices.map((name, i) => {
    const length = spent.includes(name) ? 14 : seats.includes(name) ? 11 : i % 5 === 0 ? 6 : 3
    return `<path d="M0 -${r}v-${length}" transform="rotate(${(360 * i) / choices.length})" stroke="${spent.includes(name) ? '#fff5cf' : seats.includes(name) ? '#efbd7b' : 'currentColor'}" stroke-width="${length > 10 ? 2.4 : 1}"/>`
  })
  return `<g class="rlTickset" transform="translate(326 322)">${marks.join('')}</g>`
}
function bounds() {
  return `<g fill="none" class="rlRing">
 <path d="M326 50V594M55 322H597" opacity=".4"/>
 <circle cx="326" cy="322" r="225" stroke-dasharray="1.4 5"/>
 <circle cx="326" cy="322" r="117"/>
 <circle cx="326" cy="322" r="125" stroke-dasharray="1 6"/>
 </g>`
}
function roleName(n, kind) {
  if (n !== P) return roleCaption(n)
  return { jungle: 'Jungle', top: 'Top', zyra: 'No role' }[kind] || 'Top & jungle'
}
function orbitNode(ctx, n, s, alive, spent, board) {
  const [x, y, r, fx, fy, zoom] = layout[n]
  const gone = spent.includes(n)
  const early = board.prefix[4] === n
  const possible = board.bans.includes(n)
  const count = alive.filter((e) => e.includes(n)).length
  const held = s.moves.length === 2
  const pop = n === P
  const cap = early ? 'Turn 05' : gone ? 'Turn ' + (s.moves[0] === n ? 14 : 16) : roleName(n, s.scene)
  const tip =
    gone || early
      ? 'Banned ' + title(n)
      : held
        ? 'Inspect ' + title(n)
        : 'Ban ' + title(n) + ', ' + count + (count === 1 ? ' link' : ' links')
  const styles = `--x:${(100 * x) / 652}%;--y:${(100 * y) / 644}%;--d:${(200 * r) / 652}%;--crop:${zoom}%;--fx:${fx}%;--fy:${fy}%`
  const content = `<span class="rlMatte">
  <span class="rlCoin" style="background-image:url(${asset('riot/' + s.gallery[n])})"></span>
  <span class="rlIncision"></span>
  </span>
  <span class="rlLegend"><b>${title(n)}</b><small>${cap}</small></span>`
  return `<button data-do="${gone ? 'rlUndo' : held || !possible ? 'rlInspect' : 'rlBan'}" data-val="${n}" class="plain rlPoint ${pop ? 'rlAxis' : ''} ${gone || early ? 'rlCut' : ''} ${count ? '' : 'rlNoArc'}" style="${styles}">${content}<span class="srOnly"> · ${gone ? 'Undo ' + title(n) + ' ban' : tip}</span></button>`
}
function orbit(ctx, s) {
  const board = s.data.graphs[s.scene]
  const spent = s.moves
  const all = s.data.graphs.flex.edges
  const live = board.edges.filter((e) => e.every((n) => !spent.includes(n)))
  const signal = s.line && s.moves.length > 0 && s.line.bans[2] !== 'Kennen'
  if (signal) return diversion(ctx, s)
  const wire = (e) => {
    const active = live.some((v) => equivalent(e, v))
    const severed = !active && board.edges.some((v) => equivalent(e, v))
    const line = path(...e)
    return `<g class="rlLink ${active ? 'rlAlive' : severed ? 'rlGone' : 'rlAbsent'}" data-from="${e[0]}" data-to="${e[1]}">
    <path class="rlLight" d="${line}"/><path class="rlCore" d="${line}"/>
   </g>`
  }
  const seen = s.moves.length ? live.length : board.edges.length
  return `<div class="rlOrbit" role="group" aria-label="Liquid champion pairs. Choose a portrait to ban that champion. ${count(seen, 'link')} left.">
  <div class="rlLunar"></div><img alt="" class="rlBrass" src="${asset('astrolabe.webp')}" draggable="false">
  <svg class="rlChart" viewBox="0 0 652 644" fill="none" aria-hidden="true">
   <defs><filter id="rlBloom" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="5"/></filter></defs>
   ${bounds()}${scale(board.bans, spent)}${all.map(wire).join('')}
  </svg>
  ${seats.map((n) => orbitNode(ctx, n, s, live, spent, board)).join('')}
  <button class="plain rlLinkCount" data-do="rlEdges" aria-label="${num(seen)} links · Inspect Liquid pairs"><span>${num(seen)}</span> links ${chevron}</button>
  <div class="rlPole"><span>${s.moves.length === 2 ? 'Result' : s.moves.length === 1 ? 'Final ban' : 'First ban'}</span><b></b></div>
 </div>`
}
function diversion(ctx, s) {
  const d = s.line
  const sample = d.fourths[d.fourth]
  return `<div class="rlDetour">
 <div>${face(d.bans[2])}</div>
 ${caps('Liquid　 /　 Turn 15')}
 <b>${title(d.bans[2])}</b>
 <p>${s.moves[0] === P && s.scene === 'early' && d.bans[2] === Z ? 'Banning Xin Zhao now costs you an exit. Keep him and Kennen. The other ' + d.path[3].holds.length + ' bans preserve both calls.' : 'The diagram covered the Kennen threat. This attack tests ' + Object.keys(d.fourths).length + ' available fourth picks after Cloud9’s reply.'}</p>
 ${sample ? plain(ctx, 'rlWitness', title(d.fourth) + ' fourth ' + next) : ''}
 </div>`
}
function narrative(ctx, s) {
  const repaired = s.scene.startsWith('early')
  const b = s.data.graphs[s.scene],
    chosen = s.moves,
    left = b.edges.filter((e) => e.every((c) => !chosen.includes(c)))
  const clue = plain(ctx, 'rlBoard', 'See the draft ' + chevron)
  if (!chosen.length) {
    if (repaired)
      return `${rule('Rewind　 /　 Turn 05')}
    ${lead('One ban<br><em>earlier.</em>')}
    <p>Replace Akali with <b>${title(b.prefix[4])}</b>. Keep the picks through Ezreal. Liquid bans Ambessa again.</p>
    <p>${b.first.length === 1 ? 'One first ban now keeps both plans alive.' : 'Two first bans now keep both plans alive.'} Can you find ${b.first.length === 1 ? 'it' : 'one'}?</p>
    <div class="rlActions">${cta(ctx, 'rlBan', 'Ban Poppy', P)}${plain(ctx, 'rlCost', 'What changes? ' + chevron)}</div>`
    const base = s.scene === 'flex',
      first = base ? P : b.first[0] || P
    return `${rule('Cloud9　 /　 Game 03　 /　 Fearless')}
    ${lead(base ? 'Two bans.<br><em>Eight threats.</em>' : 'Two bans.<br><em>' + b.edges.length + ' threats.</em>')}
    <p>Liquid bans Ambessa. If Kennen goes next, every linked pair can stop Cloud9’s river fight.</p>
    <p class="rlPrompt">Break every link. <span>Choose a portrait to ban.</span></p>
    <div class="rlActions">${cta(ctx, 'rlBan', 'Ban ' + title(first), first)}${clue}</div>`
  }
  if (chosen.length === 1) {
    const line = s.line
    const best = line?.path[3]?.holds || []
    const possible = b.first.includes(chosen[0])
    const hint = left.length + ' ' + (left.length === 1 ? 'link remains.' : 'links remain.')
    const expected = line?.bans[2] === 'Kennen'
    const text =
      s.scene === 'early' && chosen[0] === P && expected
        ? 'Both links run through Xin Zhao. He’s the only ban that saves both plans.'
        : expected
          ? `${hint} Your last ban must cover every remaining pair.${!possible && best.length ? ' Liquid could have banned something else.' : ''}`
          : `Liquid switched to ${title(line.bans[2])}. ${best.length ? 'Keep an exit for the four.' : 'The attack has changed. Try to protect at least one plan.'}`
    const counter = chosen[0] === P && repaired
    return `${rule('Turn 15　 /　 Liquid’s ban')}
    ${lead(title(line.bans[2]) + '<br><em>is out.</em>')}
    <p>You banned ${title(chosen[0])}. ${text}</p>
    ${counter ? `<div class="rlChoice">Liquid bans ${['Kennen', Z].map((c) => `<button class="plain" data-do="rlThreat" data-val="${c}" aria-pressed="${line.bans[2] === c}">${icon(c)}${c}</button>`).join('')}</div>` : ''}
    <div class="rlActions">${cta(ctx, 'rlBan', 'Ban ' + title(line.bans[3]), line.bans[3])}${plain(ctx, 'rlAll', 'All ' + line.path[3].available + ' bans ' + chevron)}</div>`
  }
  const line = s.line
  const keep = line.path[3].keeps
  const correct = line.path[1].keeps
  const alt = line.bans[2] === 'Zyra'
  const price = alt && repaired && chosen[0] === P
  if (keep) {
    const threat = Object.keys(line.fourths).length
    return `${rule(correct ? 'Turn 16　 /　 Both calls available' : 'Turn 16　 /　 Conditional answer')}
   ${lead('River <em>and</em><br>side.')}
   <p>${price ? 'With Zyra gone, keep Xin Zhao and Kennen. ' : ''}Cloud9 can choose the fight or push side after any of Liquid’s <b>${threat} supported fourth picks</b>.${correct ? '' : ' A different Liquid ban could have stopped this.'}</p>
   <div class="rlActions">${cta(ctx, 'rlWitness', 'Show the plans')}${repaired && chosen[0] === P ? plain(ctx, 'rlThreat', 'Try ' + (alt ? 'Kennen' : Z) + ' instead ' + next, alt ? 'Kennen' : Z) : plain(ctx, 'rlRoles', 'Change roles ' + chevron)}</div>`
  }
  const witness = left.find((e) => e.includes(line.fourth)) || left[0]
  const sample = line.fourths[line.fourth]
  const river = sample && !sample.river
  const still = sample?.either
  const echo = repaired && chosen[0] === P
  const detail =
    left.length && line.bans[2] === 'Kennen'
      ? `${pair(witness)} still shuts down every river answer. ${still ? 'Cloud9 can play for side pressure.' : ''}`
      : !sample
        ? 'The roles leave no supported Liquid finish. No guarantee is possible.'
        : `Liquid can pick ${title(line.fourth)} fourth. ${still ? 'Only ' + (river ? 'side pressure' : 'river') + ' survives this test.' : 'Neither plan is protected.'}`
  return `${rule('Turn 16　 /　 Liquid’s reply')}
   ${lead(!sample ? 'No legal<br><em>read.</em>' : river ? 'River<br><em>closed.</em>' : 'Side lane<br><em>exposed.</em>')}
   <p>${detail}</p>
   <div class="rlActions">${!repaired ? cta(ctx, 'rlRewind', 'Rewind to turn 5') : cta(ctx, 'rlUndo', echo ? 'Retry the last ban' : 'Change the first ban', echo ? chosen[1] : chosen[0])}${plain(ctx, 'rlWitness', 'See why ' + next)}</div>`
}
function scorebar(ctx, s) {
  const board = s.data.graphs[s.scene],
    line = s.line,
    stage = s.moves.length,
    seen = line?.bans
  const seats = ['Liquid', 'Cloud9', 'Liquid', 'Cloud9']
  const entries = [A, s.moves[0], stage ? seen?.[2] : 'Kennen', s.moves[1]]
  const slot = (n, i) => {
    const later = i === 2 && !stage
    const yours = i % 2 === 1
    const content = `<span class="rlSlotAvatar">${n ? icon(n) : '<span>+</span>'}</span><span><small>${seats[i]} ${later ? '· threat' : yours && n ? '· banned' : n ? '· banned' : '· ban'}</small><b>${n ? title(n) : 'Your move'}</b></span><span class="rlTurnNo">${13 + i}</span>`
    const cls =
      'rlSlot ' +
      (yours ? 'rlOur' : 'rlTheir') +
      (later ? ' rlLater' : '') +
      (!n ? ' rlVacant' : '') +
      (i === stage * 2 + 1 ? ' rlNow' : '')
    if (yours && (!!n || i === stage * 2 + 1))
      return ctx.button(n ? 'rlUndo' : 'rlAll', content, 'plain ' + cls, n)
    return `<div class="${cls}">${content}</div>`
  }
  return `<div class="rlRail">
  <button class="plain rlFirstBan" data-do="rlCost"><span>${icon(board.prefix[4])}</span><span><small>05　 Cloud9</small>${title(board.prefix[4])} ${chevron}</span></button>
  <div class="rlBanOrder">${entries.map(slot).join('')}</div>
  <button class="plain rlNext" data-do="rlTree">Draft tree ${next}</button>
 </div>`
}
export function wheel(ctx, s) {
  const key = s.scene,
    late = key.startsWith('early')
  const plan = late ? 'Ban at 05' : 'Liquid Poppy'
  const graph = s.data.graphs[key]
  const remaining = graph.bans.length - (s.moves.length ? 2 : 0)
  const small =
    s.moves.length === 0
      ? plain(ctx, 'rlAll', 'All ' + remaining + ' bans ' + chevron)
      : plain(ctx, 'rlUndo', back + 'Undo ban', s.moves.at(-1))
  return `<section class="rlCanvas">
  <div class="rlHorizon">
    <div class="rlCopy">
     ${narrative(ctx, s)}
     <div class="rlTuning"><button class="plain" data-do="${late ? 'rlCost' : 'rlRoles'}">${plan} <b>${scenes[key]} ${chevron}</b></button>${small}${plain(ctx, 'rlOpenClock', 'Decision clock ' + next)}</div>
    </div>
    <div class="rlInstrument">${orbit(ctx, s)}</div>
  </div>
  ${scorebar(ctx, s)}
  </section>`
}

// Highlight exactly the links that would disappear. A coach who uses
// the keyboard sees the same preview as a coach pointing at a portrait.
export function previewOrbit(active) {
  function update() {
    if (!active()) return
    const wheel = document.querySelector('.rlOrbit')
    if (!wheel) return
    const preview =
      wheel.querySelector('.rlPoint[data-do="rlBan"]:hover') ||
      wheel.querySelector('.rlPoint[data-do="rlBan"]:focus-visible')
    const name = preview?.dataset.val
    const edges = [...wheel.querySelectorAll('.rlAlive')]
    let remove = 0
    for (const edge of edges) {
      const touches = !!name && [edge.dataset.from, edge.dataset.to].includes(name)
      edge.classList.toggle('rlTouched', touches)
      if (touches) remove++
    }
    wheel.classList.toggle('rlPreview', !!name)
    wheel.querySelector('.rlPole b').textContent = name
      ? remove
        ? 'Cuts ' + count(remove, 'link')
        : 'Cuts no links'
      : ''
  }
  const test = (ev) => {
    if (active() && ev.target.closest?.('.rlPoint')) requestAnimationFrame(update)
  }
  for (const key of ['pointerover', 'pointerout', 'focusin', 'focusout']) document.addEventListener(key, test)
}
