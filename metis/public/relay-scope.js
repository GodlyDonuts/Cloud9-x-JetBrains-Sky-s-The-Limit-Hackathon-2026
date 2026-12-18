// Surveyor's plate. All world → screen changes are in this drawing.
// The HTML controls use the same solved rays and the same angle in tenths.
import { portrait } from './map.js'
import { markAngle, markUnits, aimRoom } from './relay-cross.js'
import { pinDimensions } from './relay-pin.js'
const view = [-235, -900, 2140, 1510]
const rad = Math.PI / 180
const number = (n) => Math.round(n * 100) / 100
const pt = ({ x, y }) => number(x) + ',' + number(-y)
const ray = (r, d) => pt({ x: r * Math.cos(d * rad), y: r * Math.sin(d * rad) })
const sweep = (r, start, end) => `M${ray(r, start)}A${r},${r} 0 0 ${end > start ? 0 : 1} ${ray(r, end)}`
const ticks = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('')
const col = { blue: '#95e8ff', orange: '#ff9274', brass: '#feda98' }
const champ = (n, x, y, c, extra = '') =>
  `<span class="rlLens ${extra}" aria-hidden="true" style="left:${((x - view[0]) / view[2]) * 100}%;top:${((-y - view[1]) / view[3]) * 100}%;--rim:${c}">${portrait(n)}</span>`
const border = `<defs>
 <pattern id="pinSmall" width="50" height="50" patternUnits="userSpaceOnUse"><path d="M50 0H0V50" fill="none" stroke="#4e92ab" stroke-opacity=".23" stroke-width="1.5"/></pattern>
 <pattern id="pinLarge" width="200" height="200" patternUnits="userSpaceOnUse"><rect width="200" height="200" fill="url(#pinSmall)"/><path d="M200 0H0V200" fill="none" stroke="#7adeff" stroke-opacity=".18" stroke-width="2"/><path d="M0 8V0H8M192 0H200V8M0 192V200H8M192 200H200V192" fill="none" stroke="#9bdfff" stroke-opacity=".42" stroke-width="2"/></pattern>
 <pattern id="pinWoven" width="18" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><path d="M2 0V18" stroke="#efbe76" stroke-width="3"/></pattern>
 <radialGradient id="pinLake" cx=".55" cy=".44" r=".72"><stop stop-color="#103046"/><stop offset="1" stop-color="#071220"/></radialGradient>
 <radialGradient id="pinOrbit"><stop stop-color="#432529" stop-opacity=".1"/><stop offset=".98" stop-color="#c9684b" stop-opacity=".4"/><stop offset="1" stop-color="#d96e57" stop-opacity=".68"/></radialGradient>
 <linearGradient id="pinCast" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#f9bb55" stop-opacity=".25"/><stop offset=".5" stop-color="#c58227" stop-opacity=".04"/><stop offset="1" stop-color="#957240" stop-opacity=".2"/></linearGradient>
 <linearGradient id="pinMetal" x1=".2" x2=".85" y1=".05" y2="1"><stop stop-color="#fff2b6"/><stop offset=".25" stop-color="#b26a29"/><stop offset=".45" stop-color="#f8d486"/><stop offset=".72" stop-color="#a25b25"/><stop offset=".88" stop-color="#86532a"/><stop offset="1" stop-color="#eed5a3"/></linearGradient>
 <radialGradient id="pinSignal"><stop stop-color="#fff8cb"/><stop offset=".22" stop-color="#ff9962" stop-opacity=".9"/><stop offset="1" stop-color="#d04a0e" stop-opacity="0"/></radialGradient>
 <pattern id="pinRuler" width="100" height="27" patternUnits="userSpaceOnUse"><path d="M2 0V19M50 0V10" stroke="#f8d089" stroke-opacity=".8" stroke-width="3"/></pattern>
</defs>
<rect x="-235" y="-900" width="2140" height="1510" fill="url(#pinLake)"/>
<rect x="-235" y="-900" width="2140" height="1510" fill="url(#pinLarge)"/>
<g fill="none" stroke="#b9d5e0">
${ticks(8, (i) => `<circle r="${(i + 1) * 200}" stroke-opacity="${i % 2 ? 0.2 : 0.11}" stroke-width="1.6" ${i % 2 ? '' : 'stroke-dasharray="3 9"'}/>`)}
<path d="${ticks(20, (i) => 'M0 0L' + ray(2100, i * 5 - 30))}" stroke-opacity=".09" stroke-width="1.6"/>
<path d="M-235 0H1905M0 -900V610" stroke-opacity=".46" stroke-width="1.7" stroke-dasharray="24 7 4 7"/>
<path d="M0 0L${ray(1560, -14)}M0 0L${ray(1560, 14)}" stroke="#c39d61" stroke-width="2" stroke-dasharray="9 10"/>
</g>
<g fill="none" stroke="url(#pinMetal)">
 <circle r="152" stroke-width="3"/>
 <circle r="134" stroke-width="18"/>
 <circle r="109" stroke-width="3"/>
 <circle r="99" fill="#0a1522" stroke-width="5"/>
 <path d="${ticks(96, (i) => `M${ray(i % 8 === 0 ? 128 : 140, i * 3.75)}L${ray(i % 8 === 0 ? 176 : 151, i * 3.75)}`)}" stroke="#f8d291" stroke-width="2"/>
</g>`
const dial = `<g fill="none">
<path d="${sweep(1590, -15.2, 15.2)}" stroke="#050a11" stroke-width="140"/>
<path d="${sweep(1590, -15.2, 15.2)}" stroke="#122032" stroke-width="120"/>
<path d="${sweep(1530, -15.2, 15.2)}${sweep(1656, -15.2, 15.2)}" stroke="url(#pinMetal)" stroke-width="8"/>
<path d="${sweep(1546, -15, 15)}${sweep(1644, -15, 15)}" stroke="#ffd389" stroke-width="2"/>
<path d="${ticks(57, (i) => `M${ray(i % 4 === 0 ? 1552 : i % 2 === 0 ? 1580 : 1604, i / 2 - 14)}L${ray(1632, i / 2 - 14)}`)}" stroke="#ecc383" stroke-width="3"/>
</g>
<g class="pinDegrees">${[-14, -10, -5, 0, 5, 10, 14].map((d) => `<text x="${Math.cos(d * rad) * 1710}" y="${16 - Math.sin(d * rad) * 1710}">${d > 0 ? '+' : ''}${d + '°'}</text>`).join('')}</g>`

function plate(s) {
  const {
    input: { angle, tolerance },
    safeIntervals,
    holds,
  } = s
  const [good] = safeIntervals
  return `<g transform="rotate(${-angle})">
  <path d="M0 ${-tolerance}H1545V${tolerance}H0Z" fill="url(#pinCast)"/>
  <path d="M0 ${-tolerance}H1545V${tolerance}H0Z" fill="url(#pinWoven)" opacity=".29"/>
  <path d="M0 ${-tolerance}H1545 M0 ${tolerance}H1545" stroke="#f9cc83" stroke-width="2.8"/>
  <path d="M98 0H1560" stroke="#08101c" stroke-width="26"/>
  <path d="M98 0H1560" stroke="url(#pinMetal)" stroke-width="16"/>
  <path d="M98 -4H1560" stroke="#ffe2a2" stroke-width="5"/>
  <rect x="150" y="0" width="1380" height="27" fill="url(#pinRuler)"/>
 </g>${dial}
 <path d="${sweep(1674, angle - aimRoom / 10, angle + aimRoom / 10)}" fill="none" stroke="${holds ? col.blue : col.orange}" stroke-width="10"/>
 ${good && good.max > good.min ? `<path d="${sweep(1511, good.min, good.max)}" fill="none" stroke="${col.blue}" stroke-width="11"/>` : ''}
 <g transform="rotate(${-angle})">
 <path d="M1440 0L1556 -41H1670V41H1556Z" stroke="#020814" fill="url(#pinMetal)" stroke-width="5"/>
 <path d="M1498 0H1670" stroke="#080c12" stroke-width="5"/>
 <circle cx="1609" r="29" stroke="#ffd795" fill="#050d19" stroke-width="3"/>
 <circle cx="1609" r="14" fill="${holds ? col.blue : col.brass}"/>
 </g>`
}
function paths(s) {
  const {
    watch: { directions, witness, contact, initialContact, cushion },
    input: { poppy, radius, angle, tolerance },
    target,
  } = s
  const beam = cushion <= 0 ? col.orange : col.blue
  const source = contact || witness
  const from = source?.poppy
  const end = contact?.to || witness?.fullPush
  const path = directions
    ? `<path d="M0 0L${ray(400, (directions.center - directions.halfWidth) / rad)}A400 400 0 0 0 ${ray(400, (directions.center + directions.halfWidth) / rad)}Z" stroke="${beam}" fill="${beam}" fill-opacity=".12" stroke-opacity=".7" stroke-width="2.5"/>`
    : ''
  const ticks =
    radius > 36
      ? `<circle r="${radius + 10}" fill="none" stroke="#ffc79d" stroke-width="4" stroke-dasharray="2 15"/>`
      : ''
  const gap =
    end && cushion > 0 && witness.worstAt > 0
      ? `<g transform="translate(${pt(end)}) rotate(${-angle})" stroke="#9ae9ff" stroke-width="3"><path d="M0 0V${cushion}" stroke-dasharray="6 5"/><path d="M-12 ${cushion}H12"/></g>`
      : ''
  return `<g transform="translate(${pt(target)})">
  <circle r="${pinDimensions.castRange}" fill="none" stroke="#9cd3e5" stroke-opacity=".52" stroke-width="1.8" stroke-dasharray="10 8"/>
  ${path}</g>
 <g transform="translate(${pt(poppy)})">
  <circle r="${radius}" fill="url(#pinOrbit)" stroke="#ff916f" stroke-width="3.8"/>
  ${ticks}
  <path d="M-25 0H25M0 -25V25" stroke="#ffc6ae" stroke-width="3.8"/>
 </g>
 ${
   source
     ? `<path d="M${pt(from)}L${pt(target)}" stroke="#ffb590" stroke-width="6" stroke-dasharray="18 11"/>
 <path d="M${pt(target)}L${pt(end)}" stroke="#061323" stroke-width="15"/><path d="M${pt(target)}L${pt(end)}" stroke="${beam}" stroke-width="8"/>
 <g transform="translate(${pt(from)})"><circle r="19" stroke="#ffe7cd" fill="#e67559" stroke-width="4"/><circle r="8" fill="#442430"/></g>
 ${gap}
 <g transform="translate(${pt(end)})">${contact ? `<circle r="100" fill="url(#pinSignal)"/><path d="M-66 0H66M0 -66V66" stroke="#ffd1a7" stroke-width="3"/>` : ''}
 <path d="M0 -24L24 0 0 24 -24 0Z" stroke="#fffbec" fill="${beam}" stroke-width="4"/></g>`
     : ''
 }
 ${initialContact && tolerance ? `<circle cx="${target.x}" cy="${-target.y}" r="35" fill="none" stroke="#ff967e" stroke-width="7"/>` : ''}`
}
const heads = [
  [475, 757],
  [900, 757],
  [1305, 757],
]
function players(s) {
  const { targets, poppy } = s.input
  return [targets[0], targets[1], poppy]
    .map(({ x, y, id }, i) => {
      const [x0, y0] = heads[i],
        c = i === 2 ? col.orange : col.blue
      const live = i === s.state.watch
      return `<path d="M${x0} ${-y0}V-637L${x} ${-y}" stroke="${c}" stroke-width="${live ? 3.6 : 2.2}" fill="none" opacity=".85"/>
 <text x="${x0 + 83}" y="-741" class="pinName" fill="${c}">${id || 'Poppy'}</text>
 ${i === 2 ? '' : `<g transform="translate(${x} ${-y})"><circle r="19" stroke="#beeeff" stroke-width="4" fill="#0e344f"/><circle r="10" fill="${c}"/>${live ? `<circle r="31" fill="none" stroke="${c}" stroke-width="2.5"/>` : ''}</g>`}`
    })
    .join('')
}
export function pinPlate(v, mapping) {
  const label = v.watch.initialContact
    ? 'Starts in band'
    : v.watch.contact
      ? 'First contact'
      : v.watch.reachable
        ? 'Full push'
        : 'Out of reach'
  const leg = v.watch.contact?.distance ?? (v.watch.reachable ? 400 : null)
  return `<svg viewBox="${view.join(' ')}" aria-hidden="true">${border}${plate(v)}${paths(v)}${players(v)}
 <text class="pinName" x="0" y="258" text-anchor="middle" fill="${col.brass}">Loki</text>
 <text class="pinMeasure" x="-145" y="-756">◎　${markAngle(v.state.angle)}</text>
 <path d="M-136 492H64 M-136 475V508M-36 482V502M64 475V508" stroke="#e8d8b9" stroke-width="3" fill="none"/>
 <text class="pinScale" x="103" y="506">200 u</text>
 <text class="pinScale" x="670" y="506" fill="${v.watch.cushion <= 0 ? col.orange : col.blue}">◇　${label.toUpperCase()}${leg !== null ? '　' + Math.round(leg) + ' / 400' : ''}</text></svg>
 <span class="rlArmDrag" aria-hidden="true"></span>${champ('Taliyah', 0, 0, col.brass, 'isPivot')}${[mapping.Bot, mapping.Support, 'Poppy'].map((name, i) => champ(name, ...heads[i], i === 2 ? col.orange : col.blue)).join('')}`
}
export function plateAngle({ x, y, width, height }, e) {
  const dx = ((e.clientX - x) / width) * view[2] + view[0]
  const dy = ((e.clientY - y) / height) * view[3] + view[1]
  return Math.max(-140, Math.min(140, Math.round((-10 * Math.atan2(dy, Math.max(1, dx))) / rad)))
}

// A pair of small, ink-friendly plans for the printed rehearsal. Both
// show the same player and wall width at the same scale. Center y=0.
export function inkPlate(v, caption) {
  const {
    input: { targets, angle, tolerance, poppy, radius },
    watch: w,
    target,
    state,
  } = v
  const danger = w.cushion <= 0
  const push = w.contact || w.witness
  const p = push?.poppy,
    end = w.contact?.to || w.witness?.fullPush
  const ink = danger ? '#962c1c' : '#0b5979'
  return `<figure>
 <figcaption><b>${caption} · ${markAngle(state.angle)}</b><span>${w.id}　${markUnits(w.cushion)} u</span></figcaption>
 <svg viewBox="-175 -720 2000 1430" role="img" aria-label="${w.id}, wall angle ${markAngle(state.angle)}, clearance ${markUnits(w.cushion)}">
 <g stroke="#967247" fill="none" transform="rotate(${-angle})">
 <rect fill="#f4ede1" stroke="none" y="${-tolerance}" width="1650" height="${2 * tolerance}"/>
 <path stroke-width="6" d="M0 ${-tolerance}H1650 M0 ${tolerance}H1650"/>
 <path d="M0 0H1650" stroke-dasharray="24 15" stroke-width="7"/></g>
 <circle r="28" fill="#735431"/>
 <text x="-115" y="-125">Loki</text>
 <g transform="translate(${pt(poppy)})" fill="none" stroke="#983f24">
 <circle r="${radius}" stroke-width="7" stroke-dasharray="19 12"/>
 <path d="M-30 0H30 M0 -30V30" stroke-width="10"/></g>
 <text x="1510" y="-396">Poppy</text>
 ${
   p
     ? `<circle cx="${p.x}" cy="${-p.y}" r="26" fill="#983f24"/>
 <path d="M${pt(p)}L${pt(target)}" stroke="#983f24" stroke-width="10" stroke-dasharray="24 16"/>
 <path d="M${pt(target)}L${pt(end)}" stroke="${ink}" stroke-width="14"/>
 <path d="M0 -34L34 0 0 34 -34 0Z" transform="translate(${pt(end)})" fill="${ink}"/>`
     : ''
 }
 ${targets.map((t, i) => `<circle transform="translate(${pt(t)})" r="${i === state.watch ? 35 : 25}" fill="${i === state.watch ? '#102b48' : '#fff'}" stroke="#102b48" stroke-width="9"/>`).join('')}
 <path d="M-85 594H115M-85 570V618M115 570V618" stroke="#35445a" stroke-width="8"/>
 <text x="177" y="623">200 u</text>
 </svg></figure>`
}
