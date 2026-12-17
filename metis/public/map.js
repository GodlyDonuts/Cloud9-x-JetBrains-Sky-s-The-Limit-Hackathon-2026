// Projection coordinates are shared with tools/terrain.py. All paths are authored
// scrim instructions. No position sample is inferred from a draft.
const pt = (x,y) => [330+(x-y)*294,220+(1-x-y)*183]
function dot(x,y,r=2.2) {
  const [a,b]=pt(x,y)
  return `<circle cx="${a}" cy="${b}" r="${r}" />`
}
function trace(d,mode,end,extra='') {
  return `<g class="trace ${mode} ${extra}">
    <path class="halo" d="${d}"/><path class="path" d="${d}" marker-end="url(#${mode})"/>
    <g transform="translate(${end})"><circle r="23" opacity=".38"/><circle r="15"/><circle class="core" r="5"/></g></g>`
}
export function atlas(active,side,plans) {
  const blue=side==='blue'
  const starts = blue ? '330 377' : '330 63'
  const level = active===null ? 'both' : active===0?'river':'side'
  const river=blue?'M330 377 Q315 331 333 295 C345 266 379 268 407 232':'M330 63 Q357 92 361 137 C365 172 407 168 416 201'
  const split=blue?'M330 377 L101 235 Q78 220 103 205 L204 143':'M330 63 L104 204 Q78 220 102 235 L202 297'
  const end=blue?'222 132':'220 308'
  const safe=blue?'M330 377 Q385 338 428 307 L483 271':'M330 63 Q396 96 437 126 L482 165'
  const laneY=blue?105:335
  const pitY=blue?138:298
  const grid=Array.from({length:11},(_,n)=>`<path d="M${pt(n/10,0)} L${pt(n/10,1)} M${pt(0,n/10)} L${pt(1,n/10)}"/>`).join('')
  const towers = [.19,.31,.46,.54,.69,.81].map(t=>dot(t,.07)+dot(.07,t)+dot(.93,t)+dot(t,.93)+dot(t,t)).join('')
  return `<svg class="atlas show-${level}" viewBox="-70 0 800 440" role="img" aria-label="Schematic map. A groups at the lower river. B sends one top while four hold the lower approach.">
    <defs>${['river','side'].map(m=>`<marker id="${m}" markerWidth="6" markerHeight="6" refX="4.6" refY="3" orient="auto"><path d="M0 0L6 3 0 6 1.6 3Z" fill="var(--${m})"/></marker>`).join('')}</defs>
    <g fill="none" stroke="#718480">
      <path d="M28 220 330 31 632 220 330 409Z" opacity=".55"/>
      <path d="M36 221v8l294 183 294-183v-8L330 404Z" fill="#233034" stroke-width=".7"/>
      <path d="M15 220 330 23 645 220 330 417Z" stroke-dasharray="1 6"/>
    </g>
    <image href="terrain.webp" width="660" height="440"/>
    <g stroke="#c8dfd9" opacity=".11" fill="none" stroke-width=".8">${grid}</g>
    <g fill="none" stroke="#879891" stroke-width="1.25">
      <path d="M330 377 77 220 330 63 583 220Z M330 377V63" />
      <path d="M45 220 Q151 244 209 213 T328 220 455 221 613 220" stroke="#6eacbb" stroke-width="1.3" opacity=".8"/>
      <g fill="#4a5b5d" stroke="#b7b9a9">${towers}</g>
      <g transform="translate(235 204)"><circle r="13" stroke-dasharray="3 3"/><path d="m-6 3 6-9 6 9Z"/></g>
    </g>
    ${trace(river,'river','416 217')}${trace(split,'side',end)}
    <g class="trace side four"><path class="path" d="${safe}" stroke-dasharray="6 5" marker-end="url(#side)"/><text x="489" y="${blue?273:168}">4</text></g>
    <g class="labels side" fill="none">
      <path stroke="var(--side)" opacity=".8" d="M${end} L145 ${laneY} H-38"/>
      <text x="-38" y="${laneY-12}" fill="var(--side)">B · TOP LANE</text>
      <text class="place" x="-38" y="${laneY+30}">${plans[1].solo}</text>
    </g>
    <g class="labels river" fill="none">
      <path stroke="var(--river)" opacity=".8" d="M416 217 L526 ${pitY} H710"/>
      <text x="559" y="${pitY-12}" fill="var(--river)">A · RIVER</text>
      <text class="place" x="559" y="${pitY+30}">Group five</text>
    </g>
    <g transform="translate(${starts})"><path d="M0 -10 14 0 0 10 -14 0Z" fill="#e3ebe3"/><path d="M0 -5 7 0 0 5 -7 0Z" fill="#243334"/></g>
    <text x="330" y="${blue?405:41}" text-anchor="middle" fill="#e6ebe0">C9</text>
    <path transform="translate(330 ${blue?63:377})" d="M0 -9 13 0 0 9 -13 0Z" fill="#182225" stroke="#c9c4b7"/>
  </svg>`
}
