// Endpoint-only inspection. No interpolation, detector frames or role matching.
import {at,clock,number,radii,roles} from './motion-model.js'
import {tacticalMap} from './motion-map.js'
import {link,video} from './proof.js'

const tone = i=>i?'warm':'cool'
const gameTime=(r,i)=>clock(60*(r.minute+i))
const symbol=i=>i?'◇':'○'

function frame(r,positions) {
  const sides=at(r,positions,0)
  if(sides.some(side=>side.missing))return null
  const rows=sides.map(({d},index)=>d.map((x,i)=>({dist:x,id:index*5+i})).sort((a,b)=>a.dist-b.dist))
  const first=rows.findIndex((team,i)=>team.every((p,j)=>p.dist<rows[1-i][j].dist))
  const fourth=rows.map(row=>Math.ceil(row[3].dist))
  const lo=Math.min(...fourth),hi=Math.max(...fourth)-1
  return {rows,first,band:lo<=hi?{lo,hi,team:fourth.indexOf(lo)}:null}
}

export function cueLeader(r) {
  const f=frame(r,r.cue)
  return f&&f.first>=0?r.teams[f.first]:null
}

export function readOrder(r) {
  const frames=[frame(r,r.cue),frame(r,r.after)]
  if(frames.includes(null))return null
  const [cue,end]=frames,flip=cue.first>=0&&end.first===1-cue.first
  const last=Math.max(3500,...frames.flatMap(f=>f.rows.map(values=>values[4].dist)))
  return {cue,end,frames,flip,max:500*(Math.floor(last/500)+1)}
}

function bandText(r,band) {
  if(!band)return 'Both teams reach four at the same whole-unit radius.'
  const span=band.lo===band.hi?number(band.lo):number(band.lo)+'–'+number(band.hi)
  return 'At '+gameTime(r,1)+', only '+r.teams[band.team]+' has four or more inside for radii of '+span+' units.'
}

export function capture(r) {
  if(r.kill===null)return 'No capture time recorded.'
  const delta=r.kill-60*(r.minute+1)
  const diff=Math.abs(delta)
  const gap=diff===0?'at the readout':(diff<2?diff.toFixed(3):diff.toFixed(1))+'s '+(delta<0?'before':'after')+' the readout'
  const taken=r.owner===null?'Recorded capture':r.teams[r.owner]+' took '+r.kind
  return taken+' at '+clock(r.kill)+', '+gap+'.'
}

function line(r,view) {
  if(view.flip)return 'At '+gameTime(r,0)+' '+r.teams[view.cue.first]+' was closer at every rank, from nearest to farthest. One minute later '+r.teams[view.end.first]+' was closer at all five.'
  if(view.cue.first>=0&&view.end.first===view.cue.first)return r.teams[view.cue.first]+' was nearer at all five ranks at both times. No radius puts '+r.teams[1-view.cue.first]+' ahead on headcount.'
  if(view.end.first>=0)return 'At '+gameTime(r,1)+' '+r.teams[view.end.first]+' was closer at all five ranks. At the cue, neither team led at every rank.'
  if(view.cue.first>=0)return 'At '+gameTime(r,0)+' '+r.teams[view.cue.first]+' was closer at every rank. A minute later neither side led at all five.'
  return 'At both times, neither team was closer at every rank. Change the radius to see whose fourth player enters first.'
}

export function orderText(r) {
  const view=readOrder(r)
  if(!view)return 'At least one position is missing. All five distances cannot be compared.'
  return line(r,view)+' '+bandText(r,view.end.band)
}

function trace(f,radius,top){
  const x=n=>n/top*384
  const y=n=>61-10.6*n
  const steps=f.rows.map((values,i)=>{
    let d='M0 '+y(0)
    values.forEach(({dist},j)=>d+='H'+x(dist)+'V'+y(j+1))
    d+='H384'
    return `<path class="${tone(i)}" d="${d}" fill="none" stroke="currentColor" stroke-width="2.4" ${i?'stroke-dasharray="5 3"':''}/>`
  }).join('')
  return `<svg class="ordSteps" viewBox="-14 0 404 68" aria-hidden="true">
   ${[0,1,2,3,4,5].map(v=>`<path class="ordGuide" d="M0 ${y(v)}H384"/><text x="-13" y="${y(v)+3}">${v}</text>`).join('')}
   ${steps}
   <line class="ordCursor" x1="${x(radius)}" x2="${x(radius)}" y1="1" y2="66"/>
   ${f.rows.map((values,i)=>`<circle class="ordDot ${tone(i)}" cx="${x(radius)}" cy="${y(count(values,radius))}" r="3.8"/>`).join('')}
  </svg>
  <div class="ordAxis"><span>0</span><span>Radius in game units</span><span>${number(top)}</span></div>`
}

const count=(values,radius)=>values.filter(p=>p.dist<=radius).length

function side(ctx,r,s,view,i) {
  const f=view.frames[i],radius=s.order
  return `<section class="ordSide" id="${i?'mtAfter':'mtBefore'}">
    <div class="ordCap">
     <h2>${gameTime(r,i)}</h2>
     ${f.rows.map((vals,k)=>`<div class="${tone(k)}"><span>${symbol(k)} ${ctx.esc(r.teams[k])}</span> <b>${count(vals,radius)}</b></div>`).join('')}
    </div>
    <div class="ordSquare">${tacticalMap(r,{...s,focus:null,inspect:true,second:60*i,radius,paths:false})}</div>
    <div class="ordGraph">${trace(f,radius,view.max)}</div>
  </section>`
}

function rankTable(ctx,r,view,radius) {
  const label=j=>`<div class="ordRankHead ${tone(j)}">${symbol(j)} ${ctx.esc(r.teams[j])}</div>`
  return `<div class="ordRanking" role="group" aria-label="First whole radius containing each player">
    <div class="ordRankTime">${gameTime(r,0)}</div><div class="ordRankTime">${gameTime(r,1)}</div>
    <div aria-hidden="true"></div>${view.frames.map(()=>label(0)+label(1)).join('')}
    ${roles.map((_,j)=>`<div class="ordIndex">${j+1}</div>${view.frames.map((f,i)=>f.rows.map((row,k)=>{
      const p=row[j],role=roles[p.id%5],first=Math.ceil(p.dist)
      return `<button class="ordRank ${tone(k)}${first<=radius?' reached':''}" data-do="mtSweep" data-val="${first}" aria-label="${role} ${number(first)} units, ${ctx.esc(r.teams[k])} at ${gameTime(r,i)}. Set radius"><span>${role}</span> ${number(first)}</button>`
    }).join('')).join('')}`).join('')}
  </div>`
}

function readout(r,view,threshold) {
  return number(threshold)+' units. '+view.frames.map((f,i)=>gameTime(r,i)+', '+f.rows.map((row,j)=>r.teams[j]+' '+count(row,threshold)).join(', ')).join('. ')
}

function controls(ctx,r,s,view) {
  const title=view.flip?'All five ranks <em>reversed.</em>':view.cue.first>=0&&view.end.first===view.cue.first?'A lead that <em>held.</em>':'Who gets <em>closer?</em>'
  const n=s.order
  return `<aside class="ordLeaf mtPanel">
   <div><div class="eyebrow">Minute positions　 /　Post hoc</div>
   <h2>${title}</h2>
   <p>${ctx.esc(line(r,view))}</p></div>
   <div class="ordDial">
    <label for="mtSweep">Test a radius <output id="mtDistance" for="mtSweep">${number(n)}<small> u</small></output></label>
    <input id="mtSweep" type="range" step="1" min="0" max="${view.max}" value="${n}" aria-valuetext="${ctx.esc(readout(r,view,n))}">
    <div class="mtScale">${radii.map(n=>`<button data-do="mtSweep" data-val="${n}" aria-pressed="${n===s.order}">${number(n)}</button>`).join('')}</div>
   </div>
   <p class="ordText">${ctx.esc(bandText(r,view.end.band))}</p>
   <div class="ordCalls">${ctx.button('mtPractice','Build a rehearsal '+ctx.icon('arrow',17),'primary')}
     ${ctx.button('mtOrders','See all '+s.data.replay.ordering['Worlds 2025'].reversals.n+' reversals '+ctx.icon('arrow',15),'textlink')}</div>
  </aside>`
}

export function orderRoom(ctx,r,s) {
  const view=readOrder(r)
  const {button,date,esc}=ctx
  return `<div class="mast motionMast ordMast">
    <div><div class="eyebrow"><span class="dot"></span>Worlds　/　${date(r.date)}　/　Game ${r.game}　/　${r.kind} ${r.ordinal}</div><h1>${r.teams.map(esc).join(' <em>vs</em> ')}</h1></div>
    <div class="row">
      <div class="mtLayer">${['Riot map','Terrain'].map((name,i)=>`<button class="plain" data-do="mtMap" data-val="${i}" aria-pressed="${s.riot===!i}">${name}</button>`).join('')}</div>
      ${button('mtBack','Back to replay')}
    </div></div>
    <section class="ordSpread">${side(ctx,r,s,view,0)}${controls(ctx,r,s,view)}${side(ctx,r,s,view,1)}</section>
    <div class="mtKey ordNote"><p>Filled markers are inside. The lines count players as the circle grows. Blue is solid, red side is dashed.</p>${button('mtSources','Map & sources ↗','plain')}</div>
    <section class="ordData">
     <div><div class="eyebrow">Each team sorted by distance</div>
      <h3>Who was fourth?</h3>
      <p>Read across a row to compare the same rank. Roles can change places. Select a number to set both circles to the first whole unit that includes that player.</p>
      <p>${esc(capture(r))} Check vision, respawns and lanes before inferring a decision.</p>
      <div class="row">${r.vod?link(video(...r.vod),'Watch near '+gameTime(r,0)):''}${button('mtOrders','Event totals & missing data ↗','textlink')}</div>
     </div><div>${rankTable(ctx,r,view,s.order)}<div class="ordRead" id="mtRankRead">${esc(readout(r,view,s.order))}</div></div>
    </section>
    <footer><span>MĒTIS　/　Minutes · Gao et al. · CC BY-SA 4.0</span>${button('mtStudy','Model test ↗','plain')}</footer>`
}

export function sweep(r,s,n) {
  const target=document.getElementById('mtSweep')
  if(!target)return
  const view=readOrder(r)
  s.order=Math.max(0,Math.min(view.max,Math.round(n)))
  const radius=s.order
  target.value=radius
  target.setAttribute('aria-valuetext',readout(r,view,radius))
  document.getElementById('mtDistance').firstChild.nodeValue=number(radius)
  document.getElementById('mtRankRead').textContent=readout(r,view,radius)
  document.querySelectorAll('.ordRank').forEach(el=>el.classList.toggle('reached',+el.dataset.val<=radius))
  document.querySelectorAll('.ordDial button').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.val===radius))
  for(const [i,side] of document.querySelectorAll('.ordSide').entries()){
    const x=384*radius/view.max
    const cursor=side.querySelector('.ordCursor')
    for(const k of ['x1','x2'])cursor.setAttribute(k,x)
    for(const [k,values] of view.frames[i].rows.entries()){
      const v=count(values,radius)
      side.querySelectorAll('.ordCap b')[k].textContent=v
      const dot=side.querySelectorAll('.ordDot')[k]
      dot.setAttribute('cx',x)
      dot.setAttribute('cy',61-10.6*v)
      for(const p of values)side.querySelector(`.glyph[data-pid="${p.id}"]`).classList.toggle('inside',p.dist<=radius)
    }
    const plot=side.querySelector('.motionPlot')
    plot.setAttribute('aria-label',readout(r,view,radius))
    plot.querySelector('.mtCircle').setAttribute('transform','scale('+(radius/3000)+')')
  }
}

function eventTally(event,d) {
  return `<div>
    <strong>${event}</strong>
    <p><b>${d.reversals.n} of ${d.full.n}</b> complete head starts reversed across ${d.reversals.games} games in ${d.reversals.series} series.</p>
    <p>${d.ordered.n} of ${d.cue.n} starts had one side closer at all five ranks. ${d.ordered.n-d.full.n} lacked an ending position. Allowing any missing location gives <strong>${d.low}–${d.high} of ${d.ordered.n}</strong> possible reversals.</p>
    <p>With a later capture, ${d.clock.later.reversals} of ${d.clock.later.full} reversed. Only ${d.clock.later.split} also put the initially farther team alone at four or more inside 3,000.</p>
  </div>`
}

export function orderList(ctx,s,exposed) {
  const {records,ordering}=s.data.replay
  const rows=[]
  const keys=new Set(ordering['Worlds 2025'].examples)
  for(const [id,r] of records.entries()){
    if(!keys.has(r.key))continue
    const view=readOrder(r),after=r.kill!==null&&r.kill>60*(r.minute+1)
    if(!view?.flip)throw Error('Reversal disagrees with the measured distances.')
    const {band,first}=view.end
    if(s.later&&!after)continue
    if(s.split&&(!band||3000<band.lo||3000>band.hi))continue
    exposed.add(id)
    const gap=r.kill===null?'No time':after?'Later':'By readout'
    const tally=view.end.rows.map(vals=>count(vals,3000)).join(' – ')
    rows.push(`<button data-do="mtOrderOpen" data-val="${id}" aria-pressed="${id===s.id}">
      <span>${ctx.date(r.date).slice(0,-5)} · G${r.game}<br>${r.kind} · ${gameTime(r,0)}</span>
      <strong>${r.teams.map(ctx.esc).join(' <em>vs</em> ')}<small>Nearer at end · ${ctx.esc(r.teams[first])}</small></strong>
      <span>${tally}<br>${gap}</span></button>`)
  }
  return `<div class="eyebrow" role="status">Worlds 2025　/　${rows.length} of ${keys.size} reversals</div>
   <div class="mtArchive ordCases">${rows.join('')||'<p>No such reversals in this sample.</p>'}</div>`
}

export function orderLibrary(ctx,s,exposed) {
  const d=s.data.replay.ordering
  return `<h3>A lead at every distance.</h3>
    <p>Compare each team’s nearest player, then their second nearest and so on. If all five comparisons favor one side, no circle around the objective can put the other team ahead. A reversal requires the opposite side to be strictly closer at all five ranks a minute later.</p>
    <div class="ordEvents">${['Worlds 2025','MSI 2025'].map(key=>eventTally(key,d[key])).join('')}</div>
    <p>The Worlds pattern prompted this retrospective check at MSI. Setups can share a game. Bounds allow missing players to be anywhere on the map, even if dead. The range reflects missing coordinates alone.</p>
    <h4>Review Worlds</h4>
    <p>Final headcounts are in blue and red order at 3,000 units. Capture timing is relative to the last snapshot. Listed outcomes are excluded from blind sets.</p>
    <div class="ordChecks"><label><input type="checkbox" id="mtLater"> Captured after the readout</label><label><input type="checkbox" id="mtSplit"> Only one team reached four</label></div>
    <div id="mtOrderRows">${orderList(ctx,s,exposed)}</div>`
}
