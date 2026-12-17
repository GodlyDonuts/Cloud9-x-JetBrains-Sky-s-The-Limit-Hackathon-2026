import {contactBrief,callText,granted} from './contact.js'
import {portrait} from './map.js'

const logs=new Map()
const stamp=n=>n.toFixed(1)+'s'
const signed=n=>(n>0?'+':'')+stamp(n)
const states=['','clear','caught','uncertain']
const descriptions={clear:'Both escaped',caught:'One or both caught',uncertain:'Unclear on review'}
const marks=[['wave','Wave cleared'],['leave','TF departure'],['arrive','TF arrival'],['contact','First contact']]
const call=['confirm','Correct call']
const list=r=>Object.hasOwn(r,'confirm')?[...marks,call]:marks
const ready=r=>Math.max(r.wave,r.arrive,r.confirm||0)
const titles=['Yunara clears','Twisted Fate clears']
const roles=['Top','Jungle','Mid','Bot','Support']

export function measureRun(run,i){
  const timed=Object.hasOwn(run,'confirm')
  if(timed&&run.confirm!==null&&(!Number.isFinite(run.confirm)||run.confirm<0||run.confirm>180))throw Error('Enter the time of the correct call or mark it missed.')
  for(const [key] of marks){
    if(!Number.isFinite(run[key])||run[key]<0||run[key]>180)throw Error('Enter all four times between 0 and 180 seconds.')
  }
  if(list(run).some(([key])=>Math.abs(run[key]*10-Math.round(run[key]*10))>1e-6))throw Error('Record times to the nearest tenth of a second.')
  if(run.arrive<=run.leave)throw Error('Arrival must follow departure.')
  if(i===1&&run.leave<run.wave)throw Error('Twisted Fate must finish the wave before departing in B.')
  if(!states.slice(1).includes(run.exit))throw Error('Record how the four and the top laner got out.')
  const lead=Math.round(100*(run.contact-ready(run)))/100
  return {...run,lead,status:run.confirm===null||lead<0||run.exit==='caught'?'Failed':lead===0||run.exit==='uncertain'?'Review':'Passed'}
}
const detail=(z,i)=>`${titles[i]} · ${z.status}. ${list(z).map(([k,v])=>v+' '+(z[k]===null?'missed':stamp(z[k]))).join(' / ')}. ${z.confirm===null?'No correct call.':'Margin '+signed(z.lead)+'.'} ${descriptions[z.exit]}.`

function form(ctx,number,plan){
  const timed=plan?.kind==='react'
  const first=number%2?1:0
  return `<div class="eyebrow">Coach entry　/　Paired rep ${number+1}</div>
   <h3>Run ${first?'B then A':'A then B'}.</h3>
   <p>Seconds from the same cue, dragon −45. First contact is the first enemy engage on the four. Check that the four disengage and the side laner gets out.</p>
   ${timed?`<p>${contactBrief(plan)} Time the first correct assignment of both defenders.</p>`:''}
   <div class="wvEntry">${[first,1-first].map(i=>`<fieldset><legend>${i?'B':'A'} · ${titles[i]}</legend>
     ${marks.map(([k,name])=>`<label>${name}<input type="number" min="0" max="180" step="0.1" name="${k}${i}" inputmode="decimal" required></label>`).join('')}
     ${timed?`<label>Correct call<input type="number" min="0" max="180" step="0.1" name="confirm${i}" inputmode="decimal"></label><label>Call missed<input type="checkbox" name="missed${i}"></label>`:''}
     <label>Exit<select name="exit${i}"><option value="">Assess both groups</option>${states.slice(1).map(k=>`<option value="${k}">${descriptions[k]}</option>`).join('')}</select></label>
   </fieldset>`).join('')}</div>
   <p id="wvLogError" role="alert"></p>
   <div class="row">${ctx.button('wvLogAdd','Save pair','primary')}${ctx.button('close','Cancel','plain')}</div>
   <p class="mininote">Entries stay in this tab for this lineup until reload. Download the brief to keep a copy.</p>`
}

function report(rows){
  if(!rows.length)return 'No paired reps recorded. Both timings need a live test.'
  const count=i=>rows.filter(r=>r[i].status==='Passed').length
  return `Coach log · A passed ${count(0)}/${rows.length} · B passed ${count(1)}/${rows.length}. Review conditions before changing the draft.`
}
function history(ctx,rows){
  return `<div class="eyebrow">Coach log · this matchup</div><p>${report(rows)}</p>
    ${rows.map((record,j)=>`<article class="wvNote"><strong>Rep ${j+1} · ${j%2?'B first':'A first'}</strong>${record.map((run,i)=>`<p>${detail(run,i)}</p>`).join('')}</article>`).join('')}
    <div class="row">${ctx.button('wvLogNew','Add another pair','primary')}${ctx.button('wvLogUndo','Undo last pair')}</div>`
}
function bars(row){
  const limit=Math.max(1,...row.flatMap(r=>list(r).map(([k])=>r[k])))
  return `<div class="wvBars">${row.map((r,i)=>`<div><span>${i?'B':'A'}</span><div class="wvBar" role="img" aria-label="${detail(r,i)}"><i style="width:${100*ready(r)/limit}%"></i><b style="left:${100*r.contact/limit}%"></b></div><strong>${r.confirm===null?'No call':signed(r.lead)} · ${r.status}</strong></div>`).join('')}<small>${row.some(r=>r.confirm===null)?'A missed call fails even with time to spare. ':'Bar ends at the last timed requirement. '}Gold marks contact.</small></div>`
}

export function notebook(host,caseData){
  const {d,play,alternative,last,fourth,first,second,changed,possible,plan}=caseData
  const timed=plan?.kind==='react'
  const mapping=play.assignments[0].mapping
  const solo=play.assignments[0].solo
  const duel=last.enemy.Top
  const same=a=>a.solo===solo&&roles.every(r=>a.mapping[r]===mapping[r])
  const options=[...play.assignments,...alternative.assignments].filter(same)
  if(!options.some(o=>o.holder==='Yunara'&&o.mover==='Twisted Fate')||
     !options.some(o=>o.holder==='Twisted Fate'&&o.mover==='Twisted Fate'))throw Error('No matched timing test for this finish.')
  const key=JSON.stringify([d.id,d.prefix,first,second,fourth,last.last,mapping,last.enemy,d.cutoff,changed,plan?.bits,plan?.angle])
  if(!logs.has(key))logs.set(key,[])
  const rows=logs.get(key)
  const us=roles.map(r=>d.players.F[r]+' · '+mapping[r])
  const enemy=roles.map(r=>last.enemy[r])
  const sequence=`${d.prefix[12]} → ${d.prefix[13]} → ${first} → ${second}`
  const secret=timed?'Staff only · withhold the entry.':'Staff review'
  const setup=`Liquid takes ${fourth}. Lock ${play.pair.join(' + ')} into ${last.last} last. Start both at dragon −45s with the same positions, wave, vision, cooldowns and enemy cue.`
  const a=`Yunara moves up from bot to clear mid. Time the trip. Twisted Fate uses Destiny to join river.`
  const b=`Twisted Fate clears the same wave before using Destiny. Yunara groups early.`
  const safety=`Reject if contact beats ${timed?'the correct call, ':''}wave clear or arrival, or either group fails to exit. Check ${solo} into ${duel}. ${timed?'A missed call fails. ':''}Review ties on film.`
  const context=`${changed.length?'Count '+changed.join(' and ')+' as engage if left open. ':''}${plan?contactBrief(plan):play.tools.reset.join(' + ')+' must peel '+(last.tools.start.join(' + ')||'the first engage')+'. Check targets and spell availability.'}`
  const prior=`${play.past.length} earlier Cloud9 games with both closers. ${play.pair.map(c=>{
    const role=roles.find(r=>mapping[r]===c)
    return d.players.F[role]+' · '+play.starts[role]+' on '+c+' '+role.toLowerCase()
  }).join(' / ')}.`
  const text=()=>[
   'MĒTIS / Matched scrim · Cloud9 vs '+d.opponent,
   'Hypothetical branch after turn 14 · patch '+d.patch+' · cutoff '+d.cutoff,
   'Bans 13–16 · '+sequence,'Cloud9 · '+us.join(' / '),'Liquid · '+enemy.join(' / '),
   setup,prior,secret,context,...(plan?['Proposed coverage. '+granted(plan)]:[]),'A · '+a,'B · '+b,safety,
   `Measure seconds from cue. Alternate order after each pair. Margin = first contact minus the last of wave clear, arrival${timed?' and the correct call':''}. Any exit failure${timed?' or missed call':''} overrides timing.`,
   report(rows),...rows.map((r,i)=>'Pair '+(i+1)+' · '+(i%2?'B':'A')+' first\n'+r.map(detail).join('\n')),
   'Staff approval required. Rule coverage alone cannot establish execution.'
  ].join('\n\n')

  // Player notes cover both assignments. Only the referee's sheet names
  // the chosen entry and records results from previous rehearsals.
  const playerText=()=>[
    'MĒTIS / Player brief · Dragon −45s', 'Proposed draft vs Team Liquid · patch '+d.patch,
    'Cloud9 · '+us.join(' / '),'Liquid · '+enemy.join(' / '), setup,
    'A · '+a,'B · '+b,
    ...(plan?[granted(plan),callText({...plan,angle:0}),callText({...plan,angle:1})]:[]),
    timed?'Call who covers Wukong and who covers Neeko as soon as you identify the approach. If the call is late or unclear, disengage.':'Keep your assignments on either entry.',
    safety,'These are proposed instructions. Check spells and target access with the staff.'
  ].join('\n\n')
  function sheet(){
    return `<section id="coachSheet" class="wvSheet">
     <div class="sheetbrand"><span><img src="mark.svg" alt=""> MĒTIS</span><small>Paired scrim · 30 min</small><small>${secret}</small></div>
     <h2>Cloud9 <em>vs</em> Team Liquid</h2>
     <small>Patch ${d.patch}　/　Game 3　/　What-if after turn 14</small>
     <div class="wvPrintBrief"><div><small>Second bans in order</small><h3>${sequence}</h3><p>${setup}</p></div>
       <div><small>Player evidence</small><p>${prior}</p><p>${context}</p></div></div>
     <div class="wvPrintTeams">${roles.map((role,i)=>`<div><small>${role}</small><b>${mapping[role]}</b><span>${d.players.F[role]}</span><span>vs ${enemy[i]}</span></div>`).join('')}</div>
     <h3>A · Split the jobs</h3><p>${a}</p><h3>B · Clear, then move</h3><p>${b}</p><h3>Stop the test</h3><p>${safety}</p>
     <div class="wvPrintTiming">
      <small>Seconds from cue · alternate A and B · exit requires both groups to escape</small>
      <table><thead><tr><th>Rep</th><th>Wave</th><th>Depart</th><th>Arrive</th>${timed?'<th>Call</th>':''}<th>Contact</th><th>Exit</th></tr></thead>
      <tbody>${[0,1,2].map(j=>[j%2,1-j%2].map(i=>`<tr><td>${j+1} · ${i?'B':'A'}</td>${['wave','leave','arrive',...(timed?['confirm']:[]),'contact','exit'].map(k=>{
       const item=rows[j]?.[i]
       return `<td>${!item?'':k==='exit'?({clear:'Both out',caught:'Failed',uncertain:'Review'})[item.exit]:item[k]===null?'Missed':stamp(item[k])}</td>`
      }).join('')}</tr>`).join('')).join('')}</tbody></table></div>
     <p>${report(rows)} ${rows.length>3?'First three pairs shown. Download text for the full log.':''}</p>
     <div class="wvSign">Decision　 □ Keep A　　 □ Keep B　　 □ Repeat　　 □ Drop　　　 Staff __________</div>
     <p class="wvSource">Evidence before ${d.cutoff} UTC. Draft facts from LoL-Draft via Leaguepedia (CC BY-SA 4.0). Earlier player records adapted from ChainCC (CC BY 4.0). Analysis by MĒTIS. Execution requires practice.</p>
    </section>`
  }
  function page(ctx){
    const {button,icon}=ctx
    return `<div class="wvNotebook">
      <section class="wvAssignment">
       <div class="eyebrow">Paired scrim　/　30 min · Proposed</div>
       <h2>Who clears <em>mid?</em></h2>
       <p>${setup}</p>
       <div class="wvRoster">${roles.map(r=>`<div>${portrait(mapping[r])}<b>${mapping[r]}</b><span>${d.players.F[r]}</span></div>`).join('')}</div>
       <p class="wvPrior">${prior}</p>
       <div class="wvUnder">
        ${rows.length?bars(rows.at(-1)):''}
        <p>${report(rows)}</p>
        <div class="row">${button('wvLogNew','Record a pair '+icon('arrow',16),'primary')}${rows.length?button('wvLogRead','View log','plain'):''}
        ${possible?button('wvCover',plan?'Change peel call':'Test who peels','textlink'):''}
        ${plan?button('wvUnbind','Timing only','plain'):''}</div>
       </div>
      </section>
      <section class="wvProtocol">
       <div class="eyebrow">Match the wave and vision · swap the order</div>
       <div class="wvRep"><span>A</span><div><h3>Split the jobs.</h3><p>${a}</p></div></div>
       <div class="wvRep"><span>B</span><div><h3>Clear, then move.</h3><p>${b}</p></div></div>
       <div class="wvGate"><b>${timed?secret:'Watch first contact'}</b><p>${context} ${safety}</p></div>
       <div class="row">${button('print','Print / PDF','primary')}${button('wvLogSave',plan?'Staff brief':'Download brief','plain')}${plan?button('wvLogPlayer','Player brief','plain'):''}${button('wvBack','Back to picks','textlink')}</div>
      </section>
    </div>`
  }
  function act(k,v,ctx){
    if(k==='wvLogNew')host.show('Record a pair',form(ctx,rows.length,plan),true)
    if(k==='wvLogRead')host.show('Matched scrims',history(ctx,rows))
    if(k==='wvLogPlayer')host.save('metis-players.txt',playerText())
    if(k==='wvLogSave')host.save('metis-wave.txt',text())
    if(k==='wvLogUndo'){rows.pop();host.close();host.render()}
    if(k==='wvLogAdd'){
      const field=(k,i)=>document.querySelector('#drawer [name="'+k+i+'"]')
      try{
        if(rows.length>=100)throw Error('Save this log before starting a new block. Limit 100 pairs.')
        if(timed&&[0,1].some(i=>field('missed',i).checked&&field('confirm',i).value!==''))
          throw Error('Clear the call time before marking it missed.')
        const pair=[0,1].map(i=>measureRun({
          ...Object.fromEntries(marks.map(([k])=>[k,field(k,i).valueAsNumber])),
          ...(timed?{confirm:field('missed',i).checked?null:field('confirm',i).valueAsNumber}:{}),
          exit:field('exit',i).value},i))
        rows.push(pair)
        host.close();host.render();host.notify('Paired rep added to this lineup.')
      }catch(e){
        document.querySelector('#wvLogError').textContent=e.message
      }
    }
  }
  return {page,act,sheet}
}
