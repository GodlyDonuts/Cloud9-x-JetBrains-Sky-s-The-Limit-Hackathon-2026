import {clock} from './motion-model.js'
import {terrainLayer,marks} from './motion-map.js'

const zones={lower_river:'Near pit',upper_side:'Upper side',elsewhere:'Away'}
const pit=[.64,.29,.14]
const inside=p=>p.zone==='lower_river'
const series=report=>report.macro.dragon_setup

// Local reports carry labeled points, never paths. Validate the supplied
// labels before displaying them. Exported coordinates have three decimals,
// so the label from the original sample decides points on a zone boundary.
export function validateWindows(report){
  const m=report.macro.measurement
  if(String(m.lower_river_center_radius)!==String(pit)||String(m.seconds_before_capture)!=='30,10'
    ||m.freshness_tolerance_seconds!==5||m.supports_if_lower_river_after_at_least!==3||
    m.supports_if_lower_river_increase_at_least!==2)throw Error()
  for(const group of ['examples','counterexamples']){
    const windows=series(report)[group]
    if(!Array.isArray(windows)||windows.length>5)throw Error()
    for(const w of windows){
      if(!Number.isInteger(w.capture_second)||w.capture_second<300||w.capture_second>900||
        !Array.isArray(w.positions)||w.positions.length!==5)throw Error()
      for(const [field,lead] of [['before',30],['after',10]]){
        const samples=w.positions.map(p=>p[field])
        if(samples.filter(inside).length!==w['lower_river_'+field])throw Error()
        for(const p of samples){
          if(!Number.isInteger(p.second)||p.second>w.capture_second-lead||
            p.second<w.capture_second-lead-5||!Object.hasOwn(zones,p.zone)||
            ![p.x,p.y].every(n=>Number.isFinite(n)&&n>=0&&n<=1))throw Error()
          const margin=Math.hypot(p.x-pit[0],p.y-pit[1])-pit[2]
          if(Math.abs(margin)>.00071&&(margin<=0)!==inside(p))throw Error()
        }
      }
      const gain=w.lower_river_after-w.lower_river_before
      if((w.lower_river_after>=3&&gain>=2)!==w.supports||w.supports!==(group==='examples'))throw Error()
    }
  }
}

function diagram(ctx,w,field,lead,{riot,focus}){
  const players=w.positions
  const samples=players.map(p=>p[field])
  const [x,y,r]=pit
  const center=[x*600,600-y*600]
  const labelled=marks(samples.map(p=>[p.x*15000,p.y*15000]),center,53)
  const count=samples.filter(inside).length
  const target=clock(w.capture_second-lead)
  const tones=id=>focus===null||id===focus?'':'quietDot'
  return `<figure>
    <figcaption><span>−${lead}s　 / 　${target}</span><b>${count} / 5</b></figcaption>
    <svg class="movement" viewBox="0 0 600 600" role="img" aria-label="At ${target}, ${count} near the lower pit. See exact sample times below.">
      ${terrainLayer(riot)}
      <g transform="translate(${center})"><circle fill="#82d5ff19" stroke="#a8e5ff" stroke-width="3" stroke-dasharray="10 6" r="${600*r}"/>
      <path stroke="#a8e5ff" stroke-width="3" d="M-8 0h16M0-8v16"/></g>
      ${labelled.map(({p,label,id,offset})=>offset?`<g class="${tones(id)}">
          <path d="M${p}L${label}" stroke="#051621" stroke-width="6"/><path d="M${p}L${label}" stroke="#fffae6" stroke-width="2"/>
          <circle fill="#fff" stroke="#111c28" stroke-width="3" cx="${p[0]}" cy="${p[1]}" r="6"/>
        </g>`:'').join('')}
      ${labelled.map(({label,id})=>`<g transform="translate(${label})" data-do="samplePick" data-val="${id}" class="sampleDot ${tones(id)}">
          <title>${ctx.esc(players[id].champion_name)} · ${clock(samples[id].second)}</title>
          <circle r="23" stroke="#081627" stroke-width="3" fill="${inside(samples[id])?'#8ee6ff':'#f7efda'}"/>
          <text y="10.5" text-anchor="middle">${id+1}</text></g>`).join('')}
    </svg>
  </figure>`
}

export function openWindow(ctx,report,k,value,s){
  if(k==='window'){s.index=+value;s.focus=null}
  if(k==='samplePick')s.focus=+value===s.focus?null:+value
  if(k==='sampleMap')s.riot=!s.riot
  const {button,show,esc}=ctx
  const data=series(report),w=[...data.examples,...data.counterexamples][s.index]
  if(!w)return
  const counts=[w.lower_river_before,w.lower_river_after]
  const near=point=>`<span class="${inside(point)?'entered':''}">${clock(point.second)}<small>${zones[point.zone]}</small></span>`
  show('First dragon',`<section class="sampleWindow">
    <div class="eyebrow">${report.source==='observed'?'Observed · local report':'Synthetic'}　/　${esc(w.series_id)} · Game ${Number(w.game_number)}</div>
    <div class="sampleHeader"><h3>${counts.join(' → ')} near the pit</h3>
     ${button('sampleMap',s.riot?'Use overhead':'Use Riot map','textlink')}</div>
    <p>${w.supports?'Converged':counts[1]<3?'Fewer than three arrived':'Gained fewer than two'}. First capture at ${clock(w.capture_second)}.</p>
    <div class="samplePair">${diagram(ctx,w,'before',30,s)}${diagram(ctx,w,'after',10,s)}</div>
    <div class="sampleKeys"><span>Isolate a player</span><span>First sample</span><span>Second sample</span></div>
    ${w.positions.map((p,i)=>`<button data-do="samplePick" data-val="${i}" aria-pressed="${s.focus===i}" class="sampleRow plain">
      <span><b>${i+1}</b>${esc(p.champion_name||p.player_id)}</span>${near(p.before)}${near(p.after)}</button>`).join('')}
    <p>Positions use the last reading up to five seconds before each target. A leader line connects a displaced label to its sample. The path between samples is unknown.</p>
    <p>${s.riot?'Riot Data Dragon map 11':'Illustrated relief'} · Coordinates normalized to the report’s own map bounds. The terrain is approximate. The dashed circle is the report’s lower-river window.</p>
  </section>`,true)
}
