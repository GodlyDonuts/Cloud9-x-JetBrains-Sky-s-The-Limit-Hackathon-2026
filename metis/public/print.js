import {staffRecord,practiceLineups} from './rehearsal.js'
import {protocol, readReps, verdict} from './timing.js'
const marks=(ctx,mapping)=>ctx.M.roles.map((role,i)=>{
  const s=ctx.D.scouts.F,c=mapping[role]
  const staff=ctx.customRoster[i]
  const player=staff&&staff!==role?staff:s.lineup[role]||role
  return `<div><small>${role} / ${ctx.esc(player)}</small><b>${c}</b></div>`
}).join('')
const pair=p=>p.join(' + ')
function finding(ctx,plan){
  const {fixedMemo:f,R,D}=ctx
  if(f){
    const x=f.row
    const call=x.mode==='river'?'Group for lower river.':`${x.solo} pressures top.`
    let evidence
    if(f.visible){
      evidence=`Assumed roles · ${f.visible}. ${x.challenge?'Test '+pair(x.challenge.pair)+' against the fixed plan.':''} Verify the opposing assignments in the draft.`
    }else if(f.spell){
      const {baseline,alternate}=f.test
      const closest=alternate.closest
      evidence=`${f.spell} · ${f.credit} ${f.available?'available':'unavailable'}. Bans that protect one finish change from ${baseline.successes} to ${alternate.successes} of ${alternate.eligible}. ${closest?`Closest earlier five against ${closest.vs} on ${closest.at.slice(0,10)}, G${closest.game}. Same players on ${closest.matched.map(x=>x[1]).join(', ')}.`:''}`
    }else{
      evidence=`${x.weak?'Threats before the ban include '+x.breakers.slice(0,2).map(b=>pair(b.pair)).join(' and ')+'.':'No opposing pair held this finish below target.'} ${x.released?`Leaving ${f.current} open allows ${pair(x.released.pair)}. Review that matchup.`:''}`
    }
    return `<div class="pageDecision"><div><small>Turn 16 / Fixed finish</small><h3>Ban ${x.ban}. Lock ${pair(x.pair)}.</h3>
    <p>${call} At least ${x.value} of five checks across ${x.opposingPairs} opposing pairs. The target is ${f.target}. Individual replies may get worse.</p></div><div><small>What to verify</small><p>${evidence}</p></div></div>
    <div class="sheetFive">${marks(ctx,x.mapping)}</div>`
  }
  const route=ctx.reply
  const call=route?(route.details[ctx.view]?.denied?'The viewed pair is denied.':
    `Test ${pair(R.plans[ctx.view].pair)} against ${(ctx.answer||route.details[ctx.view]).last}.`):
  `${R.responses.length} possible fourth picks. ${R.switches[0]} favor river and ${R.switches[1]} favor side. The rest tie.`
  const simple=R.certificate.find(c=>c.replacements.length)
  return `<div class="pageDecision"><div><small>Turn 17 / After their fourth pick</small><h3>${route?`${D.scouts.S.team} · ${route.name} fourth`:simple?'Check the simpler route.':'Keep both calls live.'}</h3><p>${call}</p></div>
    <div><small>Minimum checks / 5</small><p>Fixed pair ${R.bestFixed.value} · One tactic ${R.same.value} · Two ${R.floor}.</p>
    <p>${simple?'A single tactic can cover the displayed replies. Check its substitutes before booking two scrims.':'Neither single tactic covers every reply point by point.'}</p></div></div>
    ${practiceLineups(ctx,plan).map(({p,fourth})=>`<div class="sheetFive"><div class="sheetRoute"><small>${p.mode}</small><b>${fourth?'vs '+fourth:route?'Alternate':'Cloud9'}</b></div>${marks(ctx,p.mapping)}</div>`).join('')}`
}
function drillRow(ctx,drill,start){
  const stop=start+drill.cost
  const note=staffRecord(ctx,drill),e=drill.witness
  const time=n=>String(n).padStart(2,'0')
  const layout=e?.fourth?`<p class="sheetBans">S13 / C14 / S15 / C16　 ${e.bans.join(' / ')}</p>
    <p><b>${e.fourth} → ${drill.name} → ${e.last}</b>　${e.score}/5</p>
    <p class="sheetRoles">C9　${ctx.M.roles.map(role=>drill.lineup[role]).join('　/　')}</p>
    <p>${drill.test}</p>`:`<p><b>${drill.setup}</b> ${drill.test}</p>`
  return `<section class="sheetDrill">
    <div><small>${time(start)}-${time(stop)} min${drill.fourth&&ctx.reply&&ctx.reply.name!==drill.fourth?' / Alternate draft':''}${drill.mode?' / '+drill.mode:''}</small><h3>${drill.name}</h3>
    ${note?`<small>Staff · ${note.status}</small>`:''}
    ${drill.missing?`<p class="sheetMiss">Test ${drill.missing}.</p>`:''}</div>
    <div>${layout}<p class="sheetFailure">${drill.fail}</p></div></section>`
}
export function sheet(ctx,plan,shorter,customDecision){
  const ours=ctx.D.first==='Cloud9'?[6,9,10]:[7,8,11],enemy=ctx.D.first==='Cloud9'?[7,8,11]:[6,9,10]
  const {D,budget,match}=ctx
  const trial=ctx.play?null:protocol(ctx)
  const notes=trial&&readReps(trial).length?verdict(trial):''
  let counter=0
  return `<article id="coachSheet" class="${(plan.selected.length>=4||!ctx.play&&plan.selected.length>=3)?'compact':''} ${ctx.play?'sheetBook':''}">
    <div class="sheetbrand"><span><img src="mark.svg" alt=""> MĒTIS</span><small>LoL / Practice brief</small><small>Staff review required</small></div>
    <div class="sheethead"><div><small>Game ${D.games.length}　 /　 ${D.side} side　 /　 Patch ${D.patch}　 /　 ${D.locked.length} Fearless locks</small>
    <h2>Cloud9 <em>vs</em> ${D.scouts.S.team}</h2></div><div><b>${plan.minutes}</b><small> ${plan.minutes!==budget?'of '+budget+' ':''}min</small></div></div>
    <div class="sheetOpens"><span><small>C9</small> ${ours.map(i=>match[i]).join(' / ')}</span>
      <span><small>Opponent</small> ${enemy.map(i=>match[i]).join(' / ')}</span></div>
    ${customDecision||finding(ctx,plan)}
    ${ctx.play?`<p class="sheetRepeat"><b>Dragon -45s</b>　Repeat each drill twice. Match side, wave, cooldowns and vision. Log first contact.</p>`:''}
    <div class="sheetkey"><small>Elapsed time</small><small>${ctx.play?'C9 in lane order　 /　 Top · Jungle · Mid · Bot · Support':'Test on the map　 /　 Reject on the stated failure'}</small></div>
    ${plan.selected.map(d=>{const html=drillRow(ctx,d,counter);counter+=d.cost;return html}).join('')}
    ${(plan.selected.length===1||ctx.play&&plan.selected.length===2)?`<div class="sheetNotes"><small>Staff observations　 /　 First contact, missed job and next call</small><div></div><div></div></div>`:''}
    <div class="sheetend">
    <div class="sheetNote"><small>Lose 15 min</small><p>${shorter.selected.map(d=>d.name).join(' / ')||'No complete drill fits. Review offline.'}</p></div>
    ${notes?`<p>Coach timings / ${notes}</p>`:''}
    <div class="sheetSign"><span>Coach decision</span><span>Approve</span><span>Revise</span><span>Drop</span><span>Initials ________</span></div>
    <p>Exercise only. Scores count tactical checks. Outcomes and matchup strength remain untested. Earlier games before ${D.before} UTC. Minimum team picks ${D.minimum} / ${D.opponentMinimum}. ${D.playerMinimum?'At least '+D.playerMinimum+' prior game'+(D.playerMinimum===1?'':'s')+' per player on the assigned champion and role.':'Catalog roles.'} Manual edits override the filters.</p>
    <p>Draft facts from <a href="https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08">LoL-Draft</a> via Leaguepedia (CC BY-SA 4.0). Prior lineups adapted from <a href="https://chaincc.lol/free/data">ChainCC</a> (CC BY 4.0). MĒTIS · Local analysis.</p>
    </div>
  </article>`.replace(/[–—]/g,'-')
}
