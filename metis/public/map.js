// Both survey views use the same world coordinates as the tactical view.
// One unit here is 100 game units. All routes are coaching instructions.
import {asset} from './asset.js'
import {plates} from './riot/index.js'

export function portrait(c){
  const p=plates[c]
  return p?`<span aria-hidden="true" class="portrait" style="background-image:url(${asset(`riot/champion${p[0]}.png`)});background-position:${p[1]/9*100}% ${p[2]*50}%"></span>`:''
}

const lower=[98.60,44.10], middle=[75,75], solo=[43.18,138.75]
const blue=[19.5,19.5],red=[129,129]
const routes={
  blue:{
    start:blue,
    top:[blue,[12,25],[11,38],[11,66],[11,97],[10,121],[15,128],[21,136],[31,137],solo],
    river:[blue,[34,17],[46,23],[59,30],[77,36],[82,54],[91,54],[99,54],[101,51],lower],
    other:[blue,[37,38],[54,56],middle]
  },
  red:{
    start:red,
    top:[red,[122,135],[107,137],[94,137],[80,138],[58,139],solo],
    river:[red,[117,123],[114,111],[112,101],[107,84],[111,73],[108,67],[102,58],[97,56],lower],
    other:[red,[111,111],[94,94],middle]
  }
}

// Orthographic camera shared with tools/atlas_plate.py. Project to the playing
// surface; don't interpret sculpted trees or raised islands as tracking data.
export const reliefPitch=Math.atan2(174,220*Math.SQRT2)
export function project([x,y],layer=0){
  if(layer===1)return [453+(x+1.2)*1034/149.90,68+(149.8-y)*1034/151]
  if(layer===2)return [453+x*1034/150,68+(150-y)*1034/150]
  const unit=1668/222/Math.SQRT2
  return [970+(x-y)*unit,565-(x+y-150)*unit*Math.sin(reliefPitch)]
}

function routePath(points,layer){
  const [p,...more]=points.map(pt=>project(pt,layer))
  let result='M'+p
  for (let i=0;i<more.length;i+=3)result+=' C'+more.slice(i,i+3).join(' ')
  return result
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

export function atlas(active,side,plans,mode=0,interaction='view',plot=null){
  const q=pt=>project(pt,mode)
  const line=routes[side==='blue'?'blue':'red']
  const layer=active===null?'both':active===0?'river':'side'
  const filename=mode===0?'board.webp':mode===1?'riot/map11.png':'survey.webp'
  const place=mode===0?'x="136" y="9" width="1668" height="1112"':'x="453" y="68" width="1034" height="1034"'
  const art=`<image ${place} data-plate="${filename}" href="${asset(filename)}"/>`
  const connector=mode?
    [[`M${q(solo)} H547 L449 294 H55`,'side'],[`M${q(lower)} L1310 851 H1848`,'river']]:
    [[`M${q(solo)} L400 349 H152`,'side'],[`M${q(lower)} L1500 762 H1788`,'river']]
  const subject=['Illustrated terrain model','Riot Data Dragon map','Overhead terrain model'][mode]
  const frame=mode?'0 0 1940 1160':'100 83 1740 960'
  if(plot)return `<svg viewBox="${frame}" class="rift ${mode?'flat':'carved'}" role="img" aria-label="${subject}. ${plot.label}">${art}${plot.draw({q,line,solo,middle,lower,mode,trace,routePath,wire:connector[0][0]})}</svg>`
  return `<svg viewBox="${frame}" class="rift show-${layer} ${mode?'flat':'carved'}" role="img" aria-label="${subject}. Proposed routes. A groups five toward lower river. B sends ${plans[1].solo} to the top lane while four hold mid.">
    ${art}
    ${connector.map(([d,c])=>`<g class="wire ${c}" fill="none"><path d="${d}" stroke="#030d18" stroke-width="7" opacity=".55"/><path d="${d}" stroke="var(--tone)" stroke-width="1.7"/></g>`).join('')}
    <g>
     ${trace(routePath(line.other,mode),'side',1,true)}
     ${trace(routePath(line.river,mode),'river',1)}
     ${trace(routePath(line.top,mode),'side',1)}
     <g class="pin river" data-do="${interaction}" data-val="0"><title>River collapse</title>${beacon(q(lower),'A',1.08)}</g>
     <g class="pin side" data-do="${interaction}" data-val="1"><title>Side pressure</title>${beacon(q(solo),'B',1.08)}</g>
     <g class="pin side" data-do="${interaction}" data-val="1" transform="translate(${q(middle)})"><title>Four hold mid</title><circle r="22" stroke="currentColor" stroke-width="2" fill="#10131a"/><text y="9" text-anchor="middle">4</text></g>
     <g transform="translate(${q(line.start)})"><path d="M-27 0L0-27 27 0 0 27Z" stroke="#fcf3d4" stroke-width="3" fill="#0c1420"/><path fill="#fff9dc" d="M-13 0 0-13 13 0 0 13Z"/></g>
    </g>
  </svg>`
}
