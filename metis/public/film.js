import {link,video} from './proof.js'

// The notes are observations at discrete frames. Pins encode named zones only.
// The observer camera can see both teams and never recovers player vision.
const pins={
  pit:[270,205,66,114],lip:[295,226,55,317],river:[338,214,567,154],mid:[380,244,567,325],
  mouth:[250,241,77,274],upper:[311,177,531,80],
  topWest:[165,167,48,101],topEast:[190,150,460,104],
  middleWest:[305,239,70,295],middleEast:[347,202,535,128],
  lowerWest:[371,208,81,150],dragon:[455,228,492,340],lowerEast:[456,207,558,125]
}
const clock=n=>Math.floor(n/60)+':'+String(n%60).padStart(2,'0')
const lead=f=>f.g[0]-f.g[1]
const gold=n=>(n>0?'+':n<0?'−':'')+(Math.abs(n)/1000).toFixed(1)+'k'
const events=(s,f)=>s.events.filter(e=>e[0]<=f.time)
const lookup=m=>Object.fromEntries(Object.values(m.lineup).flat())
const filmLink=(m,f)=>link(video(m.video,f.video),'Watch '+clock(f.video))
function mapAt(m,f){
  const pinsText=f.groups.map(([key,side,...names])=>{
    const [x,y,u,v]=pins[key]
    const end= u<x?u+125:u
    return `<g class="mapNote ${side}">
      <path d="M${x} ${y} L${(x+end)/2} ${v} H${end}" stroke-width="1.5"/>
      <circle cx="${x}" cy="${y}" r="18" opacity=".18" fill="currentColor"/>
      <circle cx="${x}" cy="${y}" r="7" fill="currentColor" stroke="#131b1c" stroke-width="2.2"/>
      <text class="teamName" x="${u}" y="${v-6}">${side}</text>
      ${names.map((name,i)=>`<text x="${u}" y="${v+22+25*i}">${name}</text>`).join('')}
    </g>`
  }).join('')
  return `<svg class="riverStill" viewBox="0 0 730 430" role="img" aria-label="Observed groups. ${f.groups.map(([zone,t,...players])=>t+' '+players.join(' and ')).join('. ')}. Schematic, partial view.">
    <image x="35" href="terrain.webp" width="660" height="440" opacity=".84"/>
    <g transform="translate(35)">
    <path d="M32 221L330 33 627 221 330 407Z M330 377L77 220 330 63 583 220Z M330 377V63" fill="none" stroke="#a2b8b6" stroke-width="1.5" opacity=".65"/>
    <path d="M45 220 Q151 244 209 213 T328 220 455 221 613 220" fill="none" stroke="#92c7c8" stroke-width="1.5" opacity=".7"/>
    <circle cx="235" cy="204" r="14" stroke="#b3d6e2" fill="none" stroke-dasharray="3 4"/>
    <circle cx="420" cy="229" r="14" stroke="#b3d6e2" fill="none" stroke-dasharray="3 4"/>
    </g>
    ${pinsText}
  </svg>`
}

function eventsTable(m,items,start){
  const names=lookup(m),home=m.lineup.Cloud9.map(x=>x[0])
  return `<ol class="filmEvents">${items.map(([time,who,target,kind])=>`<li class="${home.includes(who)?'c9Event':''}">
    <time>${clock(time)}</time><span>+${time-start}s</span>
    <div><strong>${names[who]}</strong> <small>${who}</small></div>
    <span>${kind?'takes':'kills'}</span>
    <div>${kind?target:`<strong>${names[target]}</strong> <small>${target}</small>`}</div>
  </li>`).join('')}</ol>`
}
function outcome(s,items){
  const kills=items.filter(e=>!e[3])
  const take=items.find(e=>e[3])
  if(take)return `${take[0]-kills[0][0]} seconds later, Cloud9 take dragon.`
  if(kills.length===1)return `${kills[0][2]} falls ${kills[0][0]-s.frames[0].time}s after the cue.`
  return `${kills.length} losses in ${kills.at(-1)[0]-kills[0][0]} seconds.`
}
function tape(m,s,i,open,button){
  const f=s.frames[i],items=events(s,f),init=s.frames[0],last=s.frames.at(-1)
  const showEvents=items.length>0&&(!f.groups.length||i===s.frames.length-1)
  return `<section class="still">
   <div class="stillHead"><span>${clock(f.time)}<small>Game clock</small></span>
   <div>${f.g?`<b>C9 ${gold(lead(f))}</b><small>Gold difference</small>`:'<b>Event log</b><small>Game time</small>'}</div>
   <div>${f.k?`<b>${f.k[0]} — ${f.k[1]}</b><small>C9 / TL kills</small>`:filmLink(m,f)}</div></div>
   <div class="stillPlot">
    ${showEvents?`<div class="stillEvents"><div class="eyebrow">Observed · after the cue</div><h2>${outcome(s,items)}</h2>
        ${eventsTable(m,items,init.time)}
        ${f.g?`<p>Cloud9 gold difference · ${gold(lead(init))} → ${gold(lead(f))}. Includes all income.</p>`:''}</div>`:mapAt(m,f)}
   </div>
   <div class="filmScale ${open?'':'sealed'}">
     <div class="cursorTrack" aria-hidden="true"><div style="width:${(f.time-init.time)*100/(last.time-init.time)}%"></div>${items.map(e=>`<i class="eventPin" style="left:${(e[0]-init.time)*100/(last.time-init.time)}%"></i>`).join('')}</div>
     ${open?`<div class="stopList">${s.frames.map((step,j)=>button('filmFrame',`<span>${clock(step.time)}</span><small>${step.label}</small>`,'plain '+(i===j?'here':''),j)).join('')}</div>`:
      `<div class="sealedText"><span>${clock(f.time)}　 /　 Paused</span><span>Make the call to see the next ${last.time-init.time}s</span></div>`}
   </div>
  </section>`
}

function callPanel(m,s,i,choice,button,icon){
  const f=s.frames[i],call=s.calls[choice],done=i===s.frames.length-1
  if(!call)return `<div class="filmAct">
    <div class="eyebrow">You call for Cloud9</div><h2>${s.question}</h2>
    <p>${s.cue}</p><div class="filmCalls">${s.calls.map((c,j)=>button('filmCall',
    `<span><b>${c.title}</b><small>${c.intent}</small></span>${icon('arrow',16)}`,'',j)).join('')}</div>
    <div class="filmFoot">${filmLink(m,f)} ${button('filmSources','Check sources','textlink')}</div>
  </div>`
  return `<div class="filmAct"><div class="eyebrow">Observed · ${clock(f.time)} game time</div>
    <h2>${f.label}</h2><p>${f.caption}</p>
    <div class="filmChoice"><small>Your call　/　Practice hypothesis</small><h3>${call.title}</h3><p>${call.intent}</p></div>
    <p class="fine">The replay shows the recorded game. It cannot tell us whether your call would work.</p>
    <div class="row">
      ${done?'':button('filmFrame','Next moment '+icon('arrow',16),'primary',i+1)}
      ${button('filmDrill','Build the drill '+icon('arrow',16),done?'primary':'')}
      ${button('filmReset','Change call','textlink')}
    </div>
    <div class="filmFoot">${filmLink(m,f)}${button('filmSources','Check sources','textlink')}</div>
  </div>`
}

export function filmRoom({button,icon,D},room){
  if(!room.data)return '<p class="load">Opening the broadcast notes…</p>'
  const {scene,frame,choice}=room, {scenes,match:m}=room.data, s=scenes[scene]
  const chosen=choice!==null
  return `<div class="mast filmMast">
    <div><div class="eyebrow"><span class="dot"></span>Film room　/　27 Sep 2026　/　Game ${m.game}</div><h1>Cloud9 <em>vs</em> Team Liquid</h1></div>
    <div class="tabs filmTabs">${scenes.map((clip,j)=>button('filmScene',clip.objective,scene===j?'active':'',j)).join('')}</div>
   </div>
   <div class="board filmBoard">
    <div class="filmOpen">${Object.entries(m.lineup).map(([name,players])=>`<div><strong>${name==='Cloud9'?'C9':'TL'}</strong>${players.map(([who,c],i)=>`<span title="${who} · ${m.seats[i]}">${c}</span>`).join('')}</div>`).join('')}</div>
    <div class="filmStage">${tape(m,s,frame,chosen,button)}${callPanel(m,s,frame,choice,button,icon)}</div>
   </div>
   <div class="filmCaveat"><p>Observer view · Selected after the scouting test. Pins show approximate groups in view. Player vision, comms and intent are unknown. The forecast covered only the player, role and champion.</p>
   <div class="row">${D.id===room.replay.id&&D.historical?button('lab','Back to your draft'):button('filmReplay','Reopen turn 17')}${button('resources','Check Jax’s farm','','film')}${button('motion','Worlds setups')}${button('forecast','Scout report →','textlink')}</div></div>`
}

export function filmSources(room){
  const {match:m,scenes}=room.data
  const s=scenes[room.scene]
  return `<div class="eyebrow">Manual review · LCS playoffs · 27 Sep</div><h3>Two clocks, one game.</h3>
    <p>The broadcast clock includes the draft. The event clock begins in game. Each link opens an individually checked moment on LoL Esports Latinoamérica. All in-app notes are available offline.</p>
    ${s.frames.map(f=>`<div class="clipSource"><b>${clock(f.time)}</b>${filmLink(m,f)}<span>${f.label}</span></div>`).join('')}
    <h4>Draft order</h4>
    ${m.draft.map(([time,caption])=>`<p>${link(video(m.video,time),clock(time))}　${caption}</p>`).join('')}
    <p>${link('https://gol.gg/game/stats/'+m.log+'/page-timeline/','Game timeline')}　${link('https://gol.gg/game/stats/'+m.log+'/page-fullstats/','Lineups')}　${link('https://maisesports.com.br/en/teams/liquid/stats?aba=draft&serie=league-of-legends-lcs-summer-2026','Draft log')}</p>
    <p>Scoreboard gold is rounded. Kills and dragon credit use the public event log. Differences of a second can occur between the HUD, a banner and the log. We never infer unseen positions between frames.</p>
    <p>This series was selected after evaluating the whole scouting queue. The two situations show how to design a scrim. Neither estimates a team tendency.</p>`
}

const session=(room)=>room.data.scenes[room.scene]
const keyFor=room=>session(room).id+'-'+room.choice
export function recordTrial(room,n,call,objective){
  if(!Number.isInteger(n)||n<0||n>5||!['held','failed'].includes(call)||!['ours','theirs','open'].includes(objective))
    throw Error('Enter losses, call result and objective owner for the same repetition.')
  const key=keyFor(room)
  const rows=room.trials[key]||[]
  if(rows.length>=100)throw Error('Save the block before starting a new session.')
  room.trials[key]=[...rows,{n,call,objective}]
}
export function undoTrial(room){room.trials[keyFor(room)]=(room.trials[keyFor(room)]||[]).slice(0,-1)}
function grade(rows){
  if(!rows.length)return 'No coach observations yet.'
  const fails=rows.filter(r=>r.call==='failed').length
  const costs=rows.reduce((a,r)=>a+r.n,0)
  const won=rows.filter(r=>r.objective==='ours').length
  return `${rows.length} reps · ${fails} failed the call · ${costs} deaths · ${won} objectives taken.`
}
const owners={ours:'Cloud9',theirs:'Opponent',open:'Unresolved'}
const lines=({data,scene,choice,trials})=>{
  const s=data.scenes[scene],c=s.calls[choice],m=data.match
  const h=s.frames[0]
  return [
    'MĒTIS · 15-minute review / '+s.objective+' / '+c.title,
    'Cloud9 vs '+m.enemy+' · '+m.at.slice(0,10)+' · Game '+m.game+' · '+m.patch,
    ...Object.entries(m.lineup).map(([team,people])=>team+'  '+people.map(([name,champ])=>name+' on '+champ).join(' / ')),
    '', 'Rehearsal hypothesis · '+c.intent,
    'Set the cue · '+s.control,'Run · '+c.test, 'Reject · '+c.fail,
    'Mark · '+s.measure,
    '3 min briefing / 2 × 5 min run and review / 2 min decision. Reset champions, HP, vision and levels.',
    '', 'Coach observations · This tab only',
    ...s.calls.flatMap((q,i)=>{
      const rows=trials[s.id+'-'+i]||[]
      return [q.title+' · '+grade(rows),...rows.map((r,j)=>`  ${j+1}. ${r.call} · ${r.n} deaths · objective ${owners[r.objective]}`)]
    }),
    '', 'Reference only · Selected after evaluation, with no claim about player vision or the effect of your call.',
    'Game '+clock(h.time)+' / VOD '+clock(h.video)+' · '+video(m.video,h.video).replace('&amp;','&'),
    'https://gol.gg/game/stats/'+m.log+'/page-timeline/'
  ]
}
export const filmText=room=>lines(room).join('\n')
export function filmDrill({button},room,issue=''){
  const s=session(room),c=s.calls[room.choice],rows=room.trials[keyFor(room)]||[]
  return `<div class="eyebrow">Coach hypothesis　 /　 ${s.objective}　 /　 15 min</div>
   <h3>${c.title}</h3><p>${s.control}</p>
   <div class="block"><strong>3 min · Set the cue</strong><p>Read the call aloud. ${c.intent}</p>
   <strong>2 × 5 min · Run and review</strong><p>${c.test} Reset levels, health and vision for the second run.</p>
   <strong>2 min · Decide</strong><p class="failCue">${c.fail}</p></div>
   <div class="eyebrow">Your repetitions · This tab only</div><p>Measure ${s.measure.startsWith('Jax')?s.measure:s.measure[0].toLowerCase()+s.measure.slice(1)}</p>
   <div class="filmInputs">
    <label>Call<select id="clipResult"><option value="">Choose</option><option value="held">Held</option><option value="failed">Failed</option></select></label>
    <label>C9 deaths<input type="number" min="0" max="5" step="1" required id="clipLosses" placeholder="0–5"></label>
    <label>Objective<select id="clipOwner"><option value="">Choose</option>${Object.entries(owners).map(([v,l])=>`<option value="${v}">${l}</option>`).join('')}</select></label>
   </div>
   ${issue?`<p role="alert" class="failCue">${issue}</p>`:''}
   <div class="row">${button('filmLog','Add rep','primary')}${rows.length?button('filmUndo','Undo last'):''} ${button('filmSave','Save drill & log ↓')}</div>
   <p role="status">${grade(rows)}</p>
   ${rows.length?`<ol class="trialLog">${rows.map(r=>`<li>${r.call} · ${r.n} deaths · objective ${owners[r.objective]}</li>`).join('')}</ol>`:''}
   <details><summary>Compare calls in this session</summary>${s.calls.map((q,i)=>`<p><b>${q.title}</b><br>${grade(room.trials[s.id+'-'+i]||[])}</p>`).join('')}</details>
   <p class="note">Record the same interval in each run. Grade the stated failure separately from the objective owner. A contested objective can be lost after a sound exit call. Save before reloading.</p>`
}
