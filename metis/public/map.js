// Two schematic views of the draft. The overhead map is the literal static
// Data Dragon asset. The relief is a separately drawn artistic interpretation.
// Both route overlays are coaching instructions. Neither measures a path.
import {plates} from './riot/index.js'

export function portrait(c){
  const p=plates[c]
  return p?`<span aria-hidden="true" class="portrait" style="background-image:url(riot/champion${p[0]}.png);background-position:${p[1]/9*100}% ${p[2]*50}%"></span>`:''
}

const projected={
  blue:{
    start:[772,879],
    river:'M772 879 C778 833 747 745 792 689 S860 612 918 606 Q982 600 1010 553',
    top:'M772 879 C641 837 543 797 447 717 S282 614 211 554 Q79 465 226 391 L382 269',
    other:'M772 879 C794 740 726 531 765 474',
    solo:[382,269]
  },
  red:{
    start:[772,113],
    river:'M772 113 C729 215 816 260 872 291 Q925 323 946 383 C964 437 943 485 1010 553',
    top:'M772 113 C686 125 581 152 506 193 Q421 239 382 269',
    other:'M772 113 C828 225 717 377 765 474',
    solo:[382,269]
  },
  pit:[1010,553],mid:[765,474]
}
const overhead={
 blue:{
   start:[25,486],
   river:'M25 486 C116 441 129 414 182 400 Q190 440 225 426 C256 415 262 340 288 345 Q328 326 344 359',
   top:'M25 486 Q44 459 44 365 V126 Q44 42 130 42 H165',
   other:'M25 486 L253 257',solo:[165,42]
 },
 red:{
   start:[488,23],
   river:'M488 23 C451 85 403 122 335 199 Q319 225 346 258 C387 286 381 345 344 359',
   top:'M488 23 L403 42 H165',other:'M488 23 L253 257',solo:[165,42]
 },
 pit:[344,359],mid:[253,257]
}

function beacon(pt,letter,scale){
  return `<g transform="translate(${pt}) scale(${scale})">
    <circle opacity=".22" fill="currentColor" r="41"/>
    <circle r="40" fill="none" stroke="currentColor" stroke-width="1.6"/>
    <circle r="26.5" fill="#081423" stroke="currentColor" stroke-width="4"/>
    <text y="10.2" text-anchor="middle">${letter}</text>
    <path d="M0-50v18m0 64v18m-50-50h18m64 0h18" stroke="currentColor" stroke-width="2"/>
  </g>`
}

function trace(line,role,scale,dash=false){
  const spec=`d="${line}" pathLength="100"`
  return `<g class="intent ${role} ${dash?'supporting':''}" fill="none" stroke-linecap="round" stroke-linejoin="round">
   <path ${spec} stroke="#000b13" opacity=".72" stroke-width="${scale*(dash?9:15)}"/>
   <path ${spec} class="stroke" stroke="currentColor" stroke-width="${scale*(dash?4:7)}"/>
   <path ${spec} class="signal" stroke="#fffbe9" stroke-width="${scale*5}"/>
   </g>`
}

function ring(){
  // Faint orbital scale around the relief. Twenty engraved indices correspond
  // to the twenty turns, with the decision at turn seventeen.
  const cx=970,cy=588,rx=886,ry=470
  const engrave=(k,n,a,dr)=>{
    const u=(2*k/n-.5)*Math.PI,p=Math.cos(u),q=Math.sin(u)
    return `<path d="M${(cx+rx*p).toFixed(1)} ${(cy+ry*q).toFixed(1)} l${(dr*p).toFixed(2)} ${(dr*q).toFixed(2)}" stroke-opacity="${a}"/>`
  }
  return `<g fill="none" stroke="#b4a584" stroke-width="1.4">
      <ellipse cx="970" cy="588" rx="886" ry="470" opacity=".32"/>
      <ellipse cx="970" cy="588" rx="916" ry="490" opacity=".17"/>
      ${Array.from({length:200},(_,i)=>engrave(i,200,i%10?.4:.75,i%10?7:24)).join('')}
    </g>`
}

export function atlas(active,side,plans,flat=false){
  const p=flat?overhead:projected
  const line=p[side==='blue'?'blue':'red']
  const scale=flat?.5:1
  const layer=active===null?'both':active===0?'river':'side'
  const art=flat?`<image x="453" y="68" width="1034" height="1034" href="riot/map11.png"/>`:
    `${ring()}<image x="202" y="66" width="1536" height="1024" href="relief.png" mask="url(#trim)"/>`
  const stroke=flat?'translate(453 68) scale(2.01953125)':'translate(202 66)'
  const connector=flat?
    [['M786 153 H553 L454 294 H55','side'],['M1148 794 L1290 851 H1848','river']]:
    [['M584 335 H456 L397 294 H52','side'],['M1212 619 L1478 851 H1864','river']]
  return `<svg viewBox="0 0 1940 1160" class="rift show-${layer} ${flat?'flat':'carved'}" role="img" aria-label="${flat?'Riot Data Dragon map':'Illustrative relief'}. Proposed routes. A groups five toward lower river. B sends ${plans[1].solo} to the top lane while four hold mid.">
    <defs>
     <filter id="feather" x="-15%" y="-15%" width="130%" height="130%"><feGaussianBlur stdDeviation="22"/></filter>
     <mask id="trim" maskUnits="userSpaceOnUse" x="200" y="60" width="1540" height="1036">
       <path d="M970 -22 1844 541 970 1194 83 540Z" fill="white" filter="url(#feather)"/>
     </mask>
    </defs>
    ${art}
    ${connector.map(([d,c])=>`<g class="wire ${c}" fill="none"><path d="${d}" stroke="#030d18" stroke-width="7" opacity=".55"/><path d="${d}" stroke="var(--tone)" stroke-width="1.7"/></g>`).join('')}
    <g transform="${stroke}">
     ${trace(line.other,'side',scale,true)}
     ${trace(line.river,'river',scale)}
     ${trace(line.top,'side',scale)}
     <g class="pin river">${beacon(p.pit,'A',scale)}</g>
     <g class="pin side">${beacon(line.solo,'B',scale)}</g>
     <g class="pin side" transform="translate(${p.mid}) scale(${scale})"><circle r="22" stroke="currentColor" stroke-width="2" fill="#10131a"/><text y="9" text-anchor="middle">4</text></g>
     <g transform="translate(${line.start}) scale(${scale})"><path d="M-27 0L0-27 27 0 0 27Z" stroke="#fcf3d4" stroke-width="3" fill="#0c1420"/><path fill="#fff9dc" d="M-13 0 0-13 13 0 0 13Z"/></g>
    </g>
  </svg>`
}
