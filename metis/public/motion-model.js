// Pure view calculations over the public, retrospective adaptation.
// No live feedback or online scoring. Missing positions can widen a count.
export const roles = ['Top', 'Jungle', 'Mid', 'Bot', 'Support']
export const radii = [2500,3000,3500]
export const clock = n=>Math.floor(Math.round(n)/60)+':'+String(Math.round(n)%60).padStart(2,'0')
export const number = n=>Math.round(n).toLocaleString('en-US')
export function frameAt(r,t,step=2){
  if(t===0)return r.cue
  if(t===60)return r.after
  return r.estimates[t/step-1]||Array(10).fill(null)
}
const distance=(p,c)=>p?Math.hypot(c[0]-p[0],c[1]-p[1]):null
export function at(r,frame,radius){
  return [0,5].map(start=>{
    const d=frame.slice(start,start+5).map(p=>distance(p,r.site))
    const known=d.filter(x=>x!==null).sort((a,b)=>a-b)
    const min=known.filter(x=>x<=radius).length,max=min+5-known.length
    return {min,max,d,fourth:known[3]??null,missing:5-known.length,
      count:min===max?String(min):min+'–'+max,
      ready:min>=4?true:max<4?false:null}
  })
}
export function outcome(sides){
  return sides.some(s=>s.ready===null)?'unknown':sides.every(s=>s.ready)?'both':
    sides[0].ready?'blue':sides[1].ready?'red':'neither'
}
export function names(r){
  return {blue:r.teams[0]+' only',red:r.teams[1]+' only',both:'Both teams',neither:'Neither team',unknown:'Unresolved'}
}

export function signature(r,radius){
  const cue=at(r,r.cue,radius),end=at(r,r.after,radius)
  const full=!end.some(x=>x.missing)
  const tied=cue[0].min===cue[1].min
  const reversed=full&&(end[0].min-end[1].min)*(cue[0].min-cue[1].min)<0
  return {cue,end,tied,full,reversed,label:outcome(end)}
}

export function matches(r,filters){
  if(filters.team&&!r.teams.includes(filters.team))return false
  if(filters.pit&&filters.pit!==r.kind)return false
  if(!filters.group)return true
  const s=signature(r,3000)
  if(filters.group==='tie')return s.tied
  if(filters.group==='split')return s.tied&&s.full&&s.end[0].ready!==s.end[1].ready
  if(filters.group==='flip')return s.reversed
  if(filters.group==='lost')return s.label==='unknown'
  return s.full
}

// Post-hoc contrasts hold the object, blue/red cue counts and radius fixed.
// The difference in readout is part of selection. Never use this for a quiz.
export function contrast(r,records,radius){
  const s=signature(r,radius)
  if(s.label==='unknown')return null
  const sorted=x=>x.slice().sort((a,b)=>a-b)
  const candidates=[]
  for(const [id,c] of records.entries()){
    if(c===r||c.kind!==r.kind)continue
    const t=signature(c,radius)
    if(!t.full||t.label===s.label||t.cue.some((x,i)=>x.min!==s.cue[i].min))continue
    const shape=t.cue.reduce((a,x,i)=>{
      const y=sorted(s.cue[i].d)
      return a+sorted(x.d).reduce((b,z,j)=>b+Math.abs(y[j]-z),0)
    },0)
    candidates.push({id,c,shape,s:t})
  }
  candidates.sort((a,b)=>a.shape-b.shape||a.id-b.id)
  return candidates.length?{...candidates[0],total:candidates.length}:null
}

// A seeded exercise, limited to scorable, previously unseen cues. Never
// condition the draw on who arrived, team identity or model estimates.
export function packet(records,exposed,seed,limit=5){
  let n=seed>>>0
  const next=()=>((n=(Math.imul(n,1664525)+1013904223)>>>0)/4294967296)
  const pool=records.map((_,i)=>i).filter(i=>!exposed.has(i)&&outcome(at(records[i],records[i].after,3000))!=='unknown')
  for(let k=pool.length-1;k>0;k--){
    const i=Math.floor(next()*(k+1))
    ;[pool[i],pool[k]]=[pool[k],pool[i]]
  }
  return pool.slice(0,limit)
}

export function readout(r,radius,second){
  const label=outcome(at(r,r.after,radius))
  const t=r.minute*60
  const frame=frameAt(r,second)
  const source=second===0||second===60?'Minute anchors':'Detector estimates'
  const positions=frame.filter(Boolean).length
  const missing=10-positions
  return {source,label,t,frame,positions,missing,sides:at(r,frame,radius)}
}
