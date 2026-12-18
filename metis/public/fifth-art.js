// Frame geometry is registered in tools/diptych.py. Every image is an
// original, unmodified Riot file. These coordinates only set the crop.
import { asset } from './asset.js'
import { face, title, icon, chevron } from './relay-ui.js'

const framing = {
  Ambessa: [50, 14, 1.7],
  Gnar: [74, 57, 1.32],
  Jax: [68, 31, 1.4],
  "K'Sante": [34, 19, 1.58],
  Kennen: [72, 37, 1.25],
  Jayce: [76, 30, 1.44],
  Malphite: [66, 57, 1.1],
  Nidalee: [76, 17, 1.76],
  Skarner: [50, 66, 1.37],
  Lillia: [44, 23, 1.48],
  Wukong: [62, 28, 1.35],
  Vi: [67, 28, 1.72],
  Sejuani: [59, 29, 1.38],
  'Xin Zhao': [51, 20, 1.45],
  Naafiri: [40, 43, 1.28],
  Poppy: [66, 38, 1.26],
  Gwen: [65, 28, 1.32],
  Annie: [78, 32, 1.4],
  Lulu: [56, 29, 1.42],
  Yunara: [57, 29, 1.25],
  Viktor: [62, 30, 1.28],
  Neeko: [58, 36, 1.42],
}
const numerals = ['I', 'II', 'III', 'IV', 'V']
const suffix = ['pick', 'ban', 'ban', 'ban', 'ban', 'pick']
export const sides = ['TL', 'TL', 'C9', 'TL', 'C9', 'TL']
export const turnText = (i) => sides[i] + ' ' + suffix[i]
export const fullTurn = (i) => (sides[i] === 'TL' ? 'Liquid ' + suffix[i] : 'Cloud9 ban')

export function paintPortrait(n, slot, stopped = false, why = '') {
  const [x, y, z] = framing[n] || [57, 34, 1.14]
  const ypos = Math.max(0, Math.min(100 - 100 / z, y - (slot === 0 ? 41 : 40) / z))
  return `<span class="fpWindow fpSlot${slot}${stopped ? ' fpTaken' : ''}" style="--fx:${x}%;--fy:${ypos.toFixed(2)}%;--fz:${(100 * z).toFixed(2)}%">${face(n)}
  ${stopped ? `<span class="fpWhy">${why}</span>` : ''}
  <span class="fpName${n.length > 7 ? ' fpTight' : ''}">${title(n)}</span>
 </span>`
}
function panel(ctx, r, row) {
  const { i, c, stop, below } = row
  const barred = c.unavailable || below
  const killed = stop >= 0 || barred
  const hero = stop >= 0 ? r.moves[stop] : null
  const visible = !killed && r.shown === 6
  const failed = visible && !row.ready
  const first = hero === c.top
  const why = barred
    ? below
      ? 'Below floor'
      : 'Excluded'
    : stop >= 0
      ? turnText(stop)
      : failed
        ? 'Stopped'
        : ''
  const code = barred || failed ? '×' : stop >= 0 ? 12 + stop : numerals[i]
  const marked = visible && r.fallback?.key === c.key
  const classes = [
    'fpPanel',
    'plain',
    killed || failed ? 'is-off' : 'is-live',
    marked ? 'is-current' : '',
    row.added ? 'is-extra' : '',
  ].join(' ')
  const label =
    i +
    1 +
    '. Frog ' +
    c.top +
    ' and Blaber ' +
    c.jungle +
    '. ' +
    (why
      ? why + (hero ? ' ' + hero + ' at ' + (stop + 12) : '')
      : r.shown === 6
        ? 'Covers all ' + row.hit.live.length + ' last picks.'
        : 'Available.') +
    ' Inspect pair'
  return `<button class="${classes}" data-do="rlDuo" data-val="${i}">
  <span class="fpTile">
    ${paintPortrait(c.top, 0, first || barred || failed, why)}
    ${paintPortrait(c.jungle, 1, hero === c.jungle, why)}
    <img class="fpFrame" alt="" draggable="false" src="${asset('diptych.webp')}">
    <span class="fpNumeral">${code}</span>
  </span>
  <span class="srOnly">${ctx.esc(label)}</span>
  ${r.archive ? `<span class="fpEvidence">${row.record?.prior || 0}<small> prior</small></span>` : ''}
 </button>`
}
export function plate(ctx, r) {
  const size = r.rows.length
  const available = r.rows.filter((d) => d.stop < 0 && !d.c.unavailable && !d.below).length
  const count = r.shown === 6 ? r.legalRows.length : available
  const end = r.shown === 0 ? 'Prepared' : r.shown === 5 ? 'Still open' : 'Cover every last'
  return `<section class="fpInstrument${size === 5 ? ' fpFive' : ''}" aria-label="Cloud9 pairs">
   <div class="fpHeader"><span>${ctx.icon('Top', 16)} Frog <b>/ Top</b></span><i></i>
   <button class="plain fpScore" data-do="rlFifthProof">${count} / ${size} ${end} ${chevron}</button></div>
   <div class="fpRack">${r.rows.map((row) => panel(ctx, r, row)).join('')}</div>
   <div class="fpHeader fpBase"><span>${ctx.icon('Jungle', 16)} Blaber <b>/ Jungle</b></span><i></i>
   ${
     r.archive
       ? `<button class="plain fpScore" data-do="rlFifthSources">Prior co-starts ${chevron}</button>`
       : `<button class="plain fpScore" data-do="rlFifthMenu">Set ${String(r.f.menu + 1).padStart(2, '0')} / ${String(r.study.original.length).padStart(2, '0')} ${chevron}</button>`
   }</div>
  </section>`
}

export function strip(ctx, r) {
  const shown = r.shown
  return `<div class="fpActions" aria-label="Draft actions">
 ${r.moves
   .map((n, i) => {
     const pending = i >= shown
     return `<button class="plain fpAction ${sides[i] === 'C9' ? 'own' : 'away'} ${pending ? 'is-next' : ''}" data-do="rlEditTurn" data-val="${i}">
      <span class="fpActIndex"><b>${12 + i}</b> ${turnText(i)}</span>
      <span class="fpActBody">${pending ? '' : icon(n)}<b>${pending ? 'Try a pick' : title(n)}</b>${chevron}</span>
    </button>`
   })
   .join('')}
 </div>`
}
