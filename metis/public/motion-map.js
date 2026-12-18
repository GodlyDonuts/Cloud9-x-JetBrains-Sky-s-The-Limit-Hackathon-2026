import {at,clock,frameAt,number,readout,roles} from './motion-model.js'

const pos=([x,y])=>[x/25,600-y/25]
const team=i=>i<5?'cool':'warm'
const pin=(p,id,classes,content)=>`<g transform="translate(${p})" class="${team(id)} ${classes}" data-pid="${id}">${content}</g>`

// At actual coordinates glyphs can overlap in a fight. Keep a precise dot
// and a leader whenever the label moves. Resolve crowded marker groups first.
export function marks(points,pit,spacing=31){
  const live=points.flatMap((p,id)=>p?[{id,p:pos(p)}]:[])
  const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])
  const neighbors=a=>live.filter(b=>distance(a.p,b.p)<spacing+9).length
  live.sort((a,b)=>neighbors(b)-neighbors(a)||a.id-b.id)
  const occupied=[pit]
  return live.map(({p,id})=>{
    let label=null
    // First try a position centered on the observation. Offset only if a
    // neighboring marker, the pit symbol or the map edge requires it.
    for(let r=0;r<=150&&!label;r+=15){
      const steps=r?r/15*8:1
      for(let k=0;k<steps;k++){
        const theta=2*Math.PI*k/steps+Math.atan2(p[1]-300,p[0]-300)
        const q=[p[0]+Math.cos(theta)*r,p[1]+Math.sin(theta)*r]
        const margin=Math.ceil(spacing/2)+1
        if(q.some(v=>v<margin||v>600-margin))continue
        if(occupied.some(pt=>distance(q,pt)<spacing))continue
        if(live.some(other=>other.id!==id&&distance(other.p,q)<margin))continue
        label=q
        break
      }
    }
    label??=p
    occupied.push(label)
    return {id,p,label,offset:distance(label,p)>1}
  })
}

function trail(r,second,focus,step){
  const dots=[]
  for(let t=step;t<=Math.min(60-step,second);t+=step){
    const frame=frameAt(r,t,step)
    for(const [i,p] of frame.entries()){
      if(!p||focus!==null&&i!==focus)continue
      const alpha=(focus===null?.42:.73)*(.66+.34*t/60)
      dots.push(pin(pos(p),i,'sample',`<circle r="${focus===null?2.8:4.1}" opacity="${alpha.toFixed(2)}"/>`))
    }
  }
  return dots.join('')
}

function ring(site,radius,inspect){
  const center=pos(site),r=inspect?120:radius/25
  const cross=Array.from({length:48},(_,i)=>`<path transform="rotate(${7.5*i})" d="M${r+3} 0h${i%6===0?7:2.5}" opacity="${i%6===0?.9:.47}"/>`).join('')
  return `<g transform="translate(${center})" stroke="var(--accent)" fill="none">
    <g class="mtCircle" transform="scale(${inspect?radius/3000:1})">
    <circle r="${r}" stroke="#041220" opacity=".66" stroke-width="5"/><circle r="${r}" fill="var(--accent)" fill-opacity=".09" stroke-width="2.1"/>
    <circle r="${r-5}" stroke-dasharray="1 6" opacity=".45"/>${cross}</g>
    <path d="M-7 0H7M0-7V7" stroke-width="2"/>
    <circle r="13" stroke-dasharray="3 3"/></g>`
}

// The Data Dragon underlay uses the published community bounds
// (-120,-120) to (14870,14980). Position, radius and score use only the
// game coordinates above. Map art can differ from the historical patch.
export function terrainLayer(riot){
  return riot?
    '<image href="riot/map11.png" x="-4.8" y=".8" width="599.6" height="604" opacity=".68" preserveAspectRatio="none"/>':
    '<image width="600" height="600" href="survey.webp" opacity=".76"/>'
}
export function tacticalMap(r,s){
  const {second,focus,radius}=s
  const frame=frameAt(r,second),points=marks(frame,pos(r.site))
  const sides=at(r,frame,radius),anchor=second===0||second===60
  return `<svg viewBox="0 0 600 600" class="motionPlot ${anchor?'observed':'estimate'}" role="img" aria-label="Observer positions at ${clock(60*r.minute+second)}. ${sides[0].count} blue and ${sides[1].count} red inside ${number(radius)} units. Full distances alongside.">
    ${terrainLayer(s.riot)}
    ${ring(r.site,radius,s.inspect)}
    ${s.paths&&second?trail(r,second,focus,s.data.replay.step):''}
    ${points.map(({p,label,id,offset})=>offset?pin(p,id,focus!==null&&focus!==id?'muted':'',`<path stroke="currentColor" stroke-width="1.65" d="M0 0 l${label[0]-p[0]} ${label[1]-p[1]}"/><circle r="3.8" fill="currentColor" stroke="#10181b"/>`):'').join('')}
    ${points.map(({p,label,id})=>{
      const inside=sides[+(id>=5)].d[id%5]<=radius
      const className=(focus!==null&&focus!==id?'muted ':'')+(inside?'inside ':'')+(focus===id?'tracked':'')
      const shape=id<5?'<circle r="13.5"/>':'<rect x="-11.8" y="-11.8" width="23.6" height="23.6" rx="3.8" transform="rotate(45)"/>'
      return pin(label,id,'glyph '+className,`<g ${s.inspect?'':`data-do="mtRole" data-val="${id}"`}><title>${r.teams[+(id>=5)]} · ${roles[id%5]} · ${number(sides[+(id>=5)].d[id%5])}</title>${focus===id?'<circle r="21" class="tracking"/>':''}${shape}<text y="5.2">${roles[id%5][0]}</text></g>`)
    }).join('')}</svg>`
}

export function ranking({esc},r,s){
  const source=readout(r,s.radius,s.second)
  const atAnchor=s.second===0||s.second===60
  return `<div class="mtDistanceTop"><span>Distance to ${r.kind}</span><span>${number(s.radius)}u</span></div>
    ${source.sides.map((side,i)=>{
      const [fill,possible]=[side.min,side.max]
      return `<div class="mtTeam ${team(i*5)}">
      <div class="mtTeamHead"><span>${esc(r.teams[i])}</span><b>${side.count}<small> / 5</small></b></div>
      <div class="mtBars">${side.d.map((d,j)=>{
        const id=i*5+j,known=d!==null,here=known&&d<=s.radius
        const w=known?100*Math.min(1,d/15000):0
        const measure=known?(atAnchor?'':'~')+number(d):'—'
        return `<button class="mtBar ${here?'here':''}" data-do="mtRole" data-val="${id}" aria-label="${esc(r.teams[i])} ${roles[j]} · ${known?measure+' units, '+(here?'inside':'outside'):'position unknown'}" aria-pressed="${id===s.focus}">
         <span>${roles[j]}</span><span class="mtMeter" style="--ring:${s.radius/150}%"><i style="width:${w}%"></i></span>
         <span class="mtValue">${measure}</span></button>`
      }).join('')}</div>
      ${possible>fill?`<small class="mtMissing">${possible-fill} ${possible-fill===1?'slot':'slots'} missing</small>`:''}</div>`
    }).join('')}
  `
}

export function sourceLabel(r,s){
  const {source,positions}=readout(r,s.radius,s.second)
  return `<span>${source}</span><span>${positions} of 10 located</span>`
}
