// The replay supplies a coaching question. No permissions, player knowledge
// or precise locations are inferred from the broadcast.
import {portrait,project} from './map.js'
import {link,video} from './proof.js'

const defenders=['Lulu','Xin Zhao']
const jobs=['Wukong','river Neeko','jungle Neeko']
const angles=['River','Jungle']
const spellNames=['Wild Growth','Crescent Guard']
const number=x=>String(x).padStart(2,'0')
const time=s=>Math.floor(s/60)+':'+number(s%60)
const clip='SO-B2H9Pko4'
const log='https://gol.gg/game/stats/79297/page-timeline/'
const bit=(i,j)=>1<<(i*3+j)
const permission=(value,i,j)=>Boolean(value&bit(i,j))
const plans=[0,1]
export const split=bit(0,0)|bit(0,1)|bit(1,0)|bit(1,2)

function evaluate(bits){
  const entries=angles.map((side,j)=>({
    side,valid:plans.filter(i=>permission(bits,i,0)&&permission(bits,1-i,j+1))
  }))
  const fixed=plans.filter(i=>entries.every(a=>a.valid.includes(i)))
  const kind=fixed.length?'early':entries.every(a=>a.valid.length)?'react':'stop'
  return {entries,fixed,kind}
}

export function contact(bits){
  if(!Number.isInteger(bits)||bits<0||bits>63)throw Error('Select the six peel permissions.')
  const result=evaluate(bits)
  const missing=plans.map(i=>[bit(i,0),bit(1-i,1),bit(1-i,2)].filter(b=>!(bits&b)))
  const cost=Math.min(...missing.map(row=>row.length))
  const repairs=cost?missing.filter(r=>r.length===cost).map(row=>{
    const next=row.reduce((mask,x)=>mask|x,bits)
    const labels=row.map(b=>{
      const n=Math.log2(b)
      return defenders[Math.floor(n/3)]+' → '+jobs[n%3]
    })
    return {next,labels}
  }):[]
  const calls=result.entries.map(entry=>result.fixed[0]??entry.valid[0]??null)
  return {...result,bits,cost,calls,repairs}
}

export function contactReady(s){
  if(s.proof||!s.data?.line||s.phase<3)return false
  const a=s.data.line.answers.find(p=>p.id===s.index)||s.data.line.answers[0]
  if(!a?.works||a.mode!=='side'||a.assignments[0].mover!=='Twisted Fate')return false
  const o=a.trials.find(t=>t.last===s.last)||a.trials[0]
  return o.tools.start.length===2&&['Neeko','Wukong'].every(c=>o.tools.start.includes(c))&&
    a.tools.reset.length===2&&defenders.every(c=>a.tools.reset.includes(c))
}
export function callText(x){
  const i=x.calls[x.angle]
  if(i===null||x.kind==='stop')return 'Stand down. At least one route defeats both assignments.'
  return `${angles[x.angle]} entry · ${defenders[i]} covers Wukong, ${defenders[1-i]} covers Neeko.`
}
export function contactBrief(x){
  if(!x)return ''
  return callText(x)+(x.kind==='react'?' Confirm the approach and make the call before contact.':' Keep this assignment for both entries.')
}
export function granted(x){
  return defenders.map((d,i)=>d+' can cover '+(jobs.filter((_,j)=>permission(x.bits,i,j)).join(', ')||'none of these threats')).join('. ')+'.'
}

const frames=[
  {game:722,v:1113,label:'Mid wave',heading:'The wave <em>is mid.</em>',
   copy:'APA’s Twisted Fate and Quid’s Viktor are at the minions. The dragon timer reads 46 seconds.',
   prompt:'Which champion can leave first? The next shot does not establish where APA went.',
   wide:true,marks:[['C9　APA',79,79,175,-54],['TL　Quid',71,71,-160,95]]},
  {game:747,v:1138,south:true,label:'Bot lane',heading:'Yunara <em>is bot.</em>',
   copy:'With 20 seconds to spawn, Zven and Vulcan are on the bottom side. CoreJJ’s Neeko is visible at a jungle entrance.',
   prompt:'Giving Yunara the next mid wave would require a different setup. Measure the cost of getting her there.',
   marks:[['C9　Zven + Vulcan',132,34,-202,-45],['TL　CoreJJ',112,30,-212,-113]]},
  {game:767,v:1158,label:'Spawn',heading:'Both junglers <em>arrive.</em>',
   copy:'The timer reaches zero. Blaber on Sejuani and Josedeodo on Naafiri are on opposite sides of the river entrance.',
   prompt:'Can the four withdraw if Liquid fights here? A jungler reaching river only establishes one position.',
   marks:[['C9　Blaber',107,59,180,-74],['TL　Josedeodo',105,54,-237,-35]]},
  {game:777,v:1168,label:'Mid edge',heading:'Viktor <em>at mid.</em>',
   copy:'Quid is visible near the mid wave as Josedeodo presses toward Blaber at the blue jungle entrance.',
   prompt:'Track Quid again ten game seconds later. The camera does not establish his travel time.',
   wide:true,marks:[['TL　Quid',72,72,-161,90],['TL　Josedeodo',105,53,163,106],['C9　Blaber',115,62,164,-89]]},
  {game:787,v:1178,label:'Pit',heading:'Quid joins <em>the pit.</em>',
   copy:'Josedeodo is on the dragon. Quid is now at the pit mouth. Ten seconds separate the two camera observations.',
   prompt:'The mid laner who is visibly helping the take is Liquid’s. Test the timing of Cloud9’s response.',
   marks:[['TL　Josedeodo',98.6,44.1,-185,42],['TL　Quid',101,51,-180,-112]]},
  {game:797,v:1188,label:'Two labels',heading:'Two <em>Yeons.</em>',
   copy:'One nameplate in river. Another inside the jungle. Both read “TLAW Yeon”. Liquid drafted Neeko.',
   prompt:'A spectator sees both labels. Cloud9’s vision is unknown. Could the four assign peel before identifying the threat?',
   marks:[['TLAW Yeon',110,46,-100,-183],['TLAW Yeon',115,56,177,-105],['TL　Josedeodo',98.6,44.1,-175,35],['C9　Vulcan',132,48,-150,84]]},
  {game:800,v:1191,label:'Trade',heading:'Dragon. <em>Top pressure.</em>',
   copy:'Liquid took Ocean Drake at 13:19. At 13:20 the broadcast shows Thanatos on Ambessa at Liquid’s top tower.',
   prompt:'The observed draft ends with Sejuani and Ambessa into Naafiri and Shen. This sequence cannot settle the alternate draft.',
   wide:true,marks:[['C9　Thanatos',43,138,-123,-113],['TL　Ocean Drake',98.6,44.1,146,107]]}
]
const riverImage='<image href="ocean.webp" width="1200" height="800"/>'
const zoom=([x,y])=>[600+(x-108.6)*1200/56,400-(y-49.1)*.8*1200/56]
function frameMap(frame){
  // Keep the observation at its recorded zone on the ground plane. The
  // tighter overview needs slightly smaller dots for the two mid laners.
  const location=(x,y)=>frame.wide?project([x,y]).map((n,i)=>
    (n-(i?9:136))*(1068/1668)+(i?42:66)):zoom([x,y])
  return `<svg class="ocSurvey ${frame.wide?'ocAll':'ocPit'}" role="img" viewBox="0 0 1200 800" aria-label="${time(frame.game)}. Approximate observed zones. ${frame.copy}">
    ${frame.wide?'<image x="66" y="42" width="1068" height="712" href="board.webp"/>':riverImage}
    ${frame.marks.map(([name,x,y,a,b])=>{
      const [u,v]=location(x,y)
      const twins=name==='TLAW Yeon'
      const width=Math.max(name.length*16+54,twins?226:184)
      const h=twins?65:51
      const color=twins?'#ffdc9c':name.startsWith('TL')?'#96def7':'#ffa585'
      const path=`M${u} ${v} L${u+.54*a} ${v+b} H${u+a}`
      return `<g fill="none" stroke="${color}" stroke-width="2">
        <path d="${path}" stroke="#08131d" stroke-width="8"/><path d="${path}"/>
        <circle cx="${u}" cy="${v}" r="${twins?28:frame.wide?12:17}" fill="#05111c"/>
        <circle cx="${u}" cy="${v}" r="${twins?14:frame.wide?6:8}" stroke="none" fill="${color}"/>
        ${twins?`<circle cx="${u}" cy="${v}" r="42" opacity=".72"/>`:''}
        <g transform="translate(${u+a} ${v+b})">
          <rect x="${-width/2}" y="${-h/2}" width="${width}" height="${h}" rx="2" fill="#06121e" stroke-width="1.5"/>
          <text y="${twins?11:8}" text-anchor="middle" font-size="${twins?34:26}" fill="${color}" stroke="none">${name}</text>
        </g>
      </g>`
    }).join('')}
  </svg>`
}
export function playedFilm(ctx,s){
  const f=frames[s.frame]
  const {button,icon}=ctx
  const paired=contactReady(s)
  return `<article class="ocSpread ocWatch">
    <header class="ocHead"><div><div class="eyebrow">Observed　/　13 June 2026　/　Game 3</div>
      <h1>Cloud9 <em>vs</em> Team Liquid</h1></div>
      ${button('wvExitLens',icon('back',15)+' Back to '+(s.phase===4?'practice':'draft'),'plain')}</header>
    <div class="ocBody">
      <section class="ocFilm">
        <div class="ocCrop${f.south?' ocSouth':''}">${frameMap(f)}</div>
        <div class="ocTime"><b>${time(f.game)}</b><span>Game clock<br>Ocean Drake</span></div>
        <div class="ocNote">Approximate zones　/　Observer view</div>
      </section>
      <section class="wvPaper">
        <div class="eyebrow">Broadcast　 /　 ${time(f.v)}</div>
        <h2>${f.heading}</h2>
        <p>${f.copy}</p><div class="wvInset"><p>${f.prompt}</p></div>
        <div class="wvActions">
          ${paired?button('wvCover','Test the peel call '+icon('arrow'),'primary'):button('wvSetLine','Test a Wukong draft '+icon('arrow'),'primary')}
          ${button('wvFootage','Frame sources & limits','textlink')}
        </div>
      </section>
    </div>
    <div class="ocBar" role="group" aria-label="Recorded game observations">
    ${frames.map((t,i)=>`<button class="plain" aria-pressed="${i===s.frame}" data-do="wvFrame" data-val="${i}"><span>${time(t.game)}</span><b>${t.label}</b></button>`).join('')}</div>
    <div class="ocFoot"><span>Played picks　 /　 C9 Sejuani + Ambessa　·　TL Naafiri + Shen</span>
      ${link(video(clip,f.v),'Watch '+time(f.v))}${link(log,'Event log')}</div>
  </article>`
}

export function filmSources(){
  return `<div class="eyebrow">Observed　/　Ocean Drake</div><h3>What the camera shows</h3>
   <p>These are manual observations from the LoL Esports Latinoamérica broadcast. Each marker describes a zone in an individual shot. The map cannot recover exact coordinates, continuous paths or either team’s vision.</p>
   <div class="ocRefs">${frames.map(f=>`<div>${link(video(clip,f.v),time(f.v))}<span>${time(f.game)} · ${f.copy}</span></div>`).join('')}</div>
   <p>${link(log,'Games of Legends')} records the 13:19 Ocean Drake. There is a one-second difference between that event and our final still. The two labels occur before the take.</p>
   <h3>Identity is uncertain</h3>
   <p>${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Neeko.json','Neeko’s passive')} permits ally disguises. Pop Blossom can conceal its preparation under disguise. These frames cannot establish which nameplate a Cloud9 player saw, whether a clone was present, or whether anyone was misled.</p>
   <p>The alternate drill fixes two possible entries for one Neeko and a separate Wukong engage. Liquid played Naafiri in the recorded game. The drill has no observed outcome.</p>`
}

export function callSheet(ctx,s){
  const x=contact(s.bits)
  const {icon,button}=ctx
  const toggles=defenders.map((d,i)=>`<div class="ocCommand">
     <span>${portrait(d)}<span>${d}<small>${spellNames[i]}</small></span></span>
     ${jobs.map((job,j)=>{
       const on=permission(x.bits,i,j)
       return `<button data-do="wvPermit" data-val="${bit(i,j)}" aria-pressed="${on}" aria-label="${on?'Yes':'No'} · ${d} can cover ${job}">${on?'Yes':'No'}</button>`
     }).join('')}
  </div>`).join('')
  const reason=x.entries.filter(r=>!r.valid.length).map(r=>r.side.toLowerCase()).join(' and ')
  const setup=s.data.line.answers.find(p=>p.id===s.index)||s.data.line.answers[0]
  const headline={react:'Who calls <em>Neeko?</em>',early:'One call <em>holds.</em>',stop:'Leave <em>river.</em>'}
  const summary={
    react:'Each approach has an answer. Neither assignment handles both. The four must identify Neeko and swap jobs before contact.',
    early:'The four can agree on one assignment before Neeko shows. Check range, the challenged target and both cooldowns in the scrim.',
    stop:`Even a perfect call leaves ${reason} uncovered. Drop the contest or change the setup.`
  }
  const text=(i,t)=>t.valid.includes(i)?'<span class="ocYes">Holds</span>':
    `<span class="ocNo">${!permission(x.bits,i,0)?'Wukong':'Neeko'} free</span>`
  return `<article class="ocSpread">
    <header class="ocHead"><div>
     <div class="eyebrow">Hypothetical scrim　/　${setup.pair.join(' + ')} vs Wukong</div>
     <h1>Two starts. <em>Two exits?</em></h1></div>
     ${button('wvExitLens',icon('back',15)+' Back to '+(s.phase===4?'practice':'picks'),'plain')}</header>
    <div class="ocBody">
      <section class="ocBoard">
        <div class="wvLedgerHead"><div class="eyebrow">Who can peel each threat?</div>${button('wvCase','What counts? '+icon('arrow',14),'plain')}</div>
        <p>Give each player one job. Tap a permission to change it. Neeko approaches from one side, Wukong from the front.</p>
        <div class="ocCommand ocTitles">
          <span>Can cover</span>
          <span>${portrait('Wukong')} Wukong<small>Front</small></span>
          <span>${portrait('Neeko')} Neeko<small>River</small></span>
          <span>${portrait('Neeko')} Neeko<small>Jungle</small></span>
        </div>
        ${toggles}
        <div class="ocPreset">${button('wvPosture','Split the angles','plain',split)}${button('wvPosture','Allow both sides','plain',63)}${button('wvPosture','Xin challenges Wukong','plain',x.bits&~bit(1,0))}</div>
        <div class="ocGrid ocLegend"><span>Early assignment</span><span>River entry</span><span>Jungle entry</span></div>
        ${plans.map(i=>`<div class="ocGrid">
          <div><b>${defenders[i]} on Wukong</b><small>${defenders[1-i]} on Neeko</small></div>
          ${x.entries.map(t=>text(i,t)).join('')}
        </div>`).join('')}
      </section>
      <section class="wvPaper">
        <div class="eyebrow">${x.kind==='react'?'Call after identification':x.kind==='early'?'Call in advance':'No complete assignment'}</div>
        <h2 aria-live="polite">${headline[x.kind]}</h2>
        <p>${summary[x.kind]}</p>
        ${x.kind==='stop'?`<div class="wvInset"><strong>Minimum repair</strong><p>Change ${x.cost} ${x.cost===1?'permission':'permissions'} to agree in advance. Only grant what the players can execute.</p></div>`:`
          <div class="wvInset"><strong>Scrim entry · Neeko</strong>
            <div class="ocChoices">${angles.map((a,i)=>`<button data-do="wvAngle" data-val="${i}" aria-pressed="${s.angle===i}">${a}</button>`).join('')}</div>
            <p>${callText({...x,angle:s.angle})}</p>
          </div>`}
        <div class="wvActions">
          ${x.kind==='stop'?button('wvCase','Find a repair '+icon('arrow'),'primary'):button('wvBind','Rehearse this call '+icon('arrow'),'primary')}
          ${x.cost&&x.kind!=='stop'?button('wvCase','Find a fixed assignment','textlink'):''}
          ${button('wvOcean','Watch the actual game','textlink')}
        </div>
      </section>
    </div>
    <div class="ocFoot"><span>Illustrative permissions　 /　 Actual Liquid pick was Naafiri</span>${button('wvChecks','Ability sources '+icon('arrow',14),'plain')}</div>
  </article>`
}

export function callNotes(ctx,s){
  const x=contact(s.bits)
  return `<div class="eyebrow">Hypothetical exercise</div>
    <h3>What it takes to call early</h3>
    <p>One player is responsible for Wukong, the other for Neeko. An early assignment covers Neeko from either entrance. A reactive assignment can change after identification, provided the team calls it in time.</p>
    <p>${granted(x)}</p>
    <h3>${x.cost?'Smallest changes':'Already covered'}</h3>
    <p>${x.cost?'Ask the players to test each proposed change before accepting it. Each line supplies all missing permissions for one early assignment.':callText({...x,angle:s.angle})}</p>
    <div class="wvPairs">${x.repairs.map(r=>ctx.button('wvRepair',`<span>${r.labels.join(' · ')}</span><small>Try →</small>`,'plain side',r.next)).join('')}</div>
    <h3>What could break the drill?</h3>
    <p>${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/XinZhao.json','Crescent Guard')} cannot knock away the challenged target. ${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Lulu.json','Wild Growth')} knocks up enemies near its target. These tools cannot be treated as interchangeable in every position.</p>
    <p>Only knockback or knock-up coverage is counted. A single spell might cover both threats, or no spell might be ready. The two-entry drill omits clones, fog, multiple simultaneous flanks and repeated casts. A coach can decline the contest.</p>
    <p>The observed game supplies a question. Every permission here is a proposed constraint, with no information about real sight or a measured chance of success.</p>`
}
