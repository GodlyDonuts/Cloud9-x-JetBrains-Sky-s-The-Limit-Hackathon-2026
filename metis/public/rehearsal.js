import {portrait} from './map.js'
import {protocol,verdict} from './timing.js'

// Drills are few enough to enumerate. Compare feasible subsets once, including
// the best alternative that contains each candidate. The staff's optional
// additional request takes precedence over points, never over a reserved test.
export function allocate(drills,weights,limit,request=null){
  const empty=()=>({selected:[],score:-1,minutes:0})
  const options=drills.map(empty)
  let best=empty()
  const better=(a,b)=>a.score>b.score || a.score===b.score&&a.minutes<b.minutes
  for(let mask=0;mask<2**drills.length;mask++){
    const selected=drills.filter((_,i)=>mask&(1<<i))
    if(limit>=15&&drills.some(d=>d.pinned&&!selected.includes(d)))continue
    const minutes=selected.reduce((x,y)=>x+y.cost,0)
    if(minutes>limit)continue
    const score=[...new Set(selected.flatMap(d=>d.risks))].reduce((n,r)=>n+weights[r],0)
    const candidate={selected,minutes,score}
    if(better(candidate,best))best=candidate
    for(const [i,d] of drills.entries()){
      if(selected.includes(d)&&better(candidate,options[i]))options[i]=candidate
    }
  }
  const index=request?drills.findIndex(d=>id(d)===request):-1
  const forced=index>=0&&options[index].score>=0
  const chosen=forced?options[index]:best
  return {...chosen,base:best,options,request:forced?request:null,missed:index>=0&&!forced?drills[index]:null,
    total:Object.values(weights).reduce((a,b)=>a+b,0),drills,weights}
}

const records=new Map()
const id=d=>d.risks[0]
const num=n=>String(n).padStart(2,'0')
const list=items=>items.map(x=>x.name).join(' · ')
const verbs=['Approve','Revise','Drop']
const spreads=['river','side']
const title=['Lower river','Side pressure']
let focus=null,request=null,current=null

export const requiredDrill=()=>request
// The Lab hands us a live reply. Reserve the corresponding map drill
// when it fits, and keep the reservation visible and reversible.
export function rehearseReply(view,reply){
  resetPlan()
  if(reply&&spreads[view]&&!reply.details[view].denied)request=focus=spreads[view]
}
export function resetPlan(all=false){
  focus=request=current=null
  if(all)records.clear()
}
const drillKey=(ctx,d)=>JSON.stringify([ctx.D.id,ctx.D.games,ctx.D.patch,ctx.D.side,ctx.D.before,
  ctx.D.scouts.F.lineup,ctx.customRoster,ctx.D.minimum,ctx.D.playerMinimum,ctx.D.opponentMinimum,
  ctx.D.sequential,ctx.D.rejoin,ctx.C?.edits,ctx.C?.traits,ctx.D.scouts.S.team,ctx.D.scouts.S.lineup,ctx.play?.target,ctx.play?.expanded,ctx.play?.review,ctx.play?.contract,ctx.fixedMemo?.spell,ctx.fixedMemo?.available,
  ctx.fixedMemo?[ctx.fixedMemo.row.mapping]:ctx.play?ctx.play.menu.map(p=>p.mapping):ctx.R?.plans?.map(p=>p.mapping),
  d.witness?[d.name,d.setup,d.test,d.fail,d.witness.bans,d.witness.enemy]:d])
export const staffRecord=(ctx,d)=>records.get(drillKey(ctx,d))
// Index the staff sheet by the actual opponent pick for each setup.
// The two drills can belong to mutually exclusive drafts.
export function practiceLineups(ctx,block){
  if(ctx.fixedMemo)return [{p:ctx.fixedMemo.row,label:ctx.fixedMemo.row.mode}]
  const {reply,view,R}=ctx
  const items=R.plans.map((p,i)=>{
    const drill=block.selected.find(d=>d.fourth&&id(d)===p.mode)
    const position=drill?block.selected.indexOf(drill):Infinity
    const primary=Boolean(reply&&i===view&&!reply.details[i].denied)
    const fourth=drill?.fourth||(primary?reply.name:null)
    const label=p.mode+(fourth?' · vs '+fourth:reply?' · alternate':'')
    return {p,label,fourth,position,primary}
  })
  return items.sort((a,b)=>Number(b.primary)-Number(a.primary)||a.position-b.position)
}
export function recordText(ctx,d){
  const note=staffRecord(ctx,d)
  return note?['Staff decision — '+note.status,note.reason].filter(Boolean).join('\n'):'Coach verdict ___________________'
}

function actions(ctx,plan,d,minutes){
  const {icon}=ctx,record=staffRecord(ctx,d),active=d===current.drill
  const forced=d.pinned||plan.request===id(d)
  const matchup=d.fourth?'　 /　 S4 '+d.fourth:''
  return `<button data-do="runPick" data-val="${id(d)}" class="runStep plain ${spreads[d.route]||id(d)}" aria-pressed="${active}" aria-controls="runTest">
    <span class="runTime">${num(minutes)}<small>—${num(minutes+d.cost)}</small></span>
    <span class="runName"><strong>${d.name}</strong><small>${d.cost} min${matchup}${forced?'　 /　Reserved':''}${record?'　 /　'+record.status:''}</small></span>
    ${icon('arrow',19)}</button>`
}
function assignments(ctx,d){
  const fixed=ctx.fixedMemo?.row
  const route=fixed?spreads.indexOf(fixed.mode):d.route??spreads.indexOf(id(d))
  const mapping=d.lineup||fixed?.mapping||ctx.R?.plans?.[route]?.mapping
  if(!mapping)return ''
  return `<div class="runFive" aria-label="Cloud9 assignments">${ctx.M.roles.map((role,i)=>{
    const preferred=ctx.customRoster?.[i]
    const name=preferred&&preferred!==role?preferred:ctx.D.scouts.F.lineup[role]||role
    return `<div>${portrait(mapping[role])}<span><b>${mapping[role]}</b><small>${ctx.esc(name)}<span class="srOnly"> · ${role}</span></small></span></div>`
  }).join('')}</div>`
}

function rehearsal(ctx,plan,drill){
  const {button,esc,icon}=ctx
  if(!drill)return `<div class="runPaper" id="runTest"><h3>No drill fits.</h3><p>Increase the budget or review the player assignments in Draft lab.</p>${button('lab','Check draft','textlink')}</div>`
  const i=plan.selected.indexOf(drill),route=drill.route??spreads.indexOf(id(drill))
  const record=staffRecord(ctx,drill)
  return `<section class="runPaper" id="runTest" aria-live="polite">
    <div class="runHead"><span>${drill.fourth&&ctx.reply&&drill.fourth!==ctx.reply.name?'Alternate draft':'Rehearsal'}　 /　 ${num(i+1)} of ${num(plan.selected.length)}</span>
    <span>${title[route]||'Cloud9'}　·　${drill.cost} min</span></div>
    <h3>${drill.name}</h3>
    ${assignments(ctx,drill)}
    <dl>
     <div><dt>Set up</dt><dd>${drill.setup}</dd></div>
     <div><dt>Run</dt><dd>${drill.test}</dd></div>
     <div class="runStop"><dt>Failure</dt><dd>${drill.fail}</dd></div>
    </dl>
    <div class="runFloor"><p>${drill.reason}${drill.source?` <a href="${esc(drill.source)}" target="_blank" rel="noopener noreferrer">Open clip ↗</a>`:''}</p>
      ${drill.witness?ctx.witnessNote(ctx,drill.witness):''}
      <div class="runSign">${record?`<p><strong>${record.status}</strong> ${esc(record.reason)}</p>`:'<span>Staff decision pending</span>'}
      ${button('runJudge',(record?'Edit decision':'Record decision')+' '+icon('arrow',16),'plain')}</div></div>
  </section>`
}

function settings(ctx,plan){
  const {budget,drillPriority,button,icon,fixedMemo,choices}=ctx
  return `<div class="runControls">
    <label>Minutes<select id="budget">${choices([15,30,45,60,75,90],budget)}</select></label>
    ${fixedMemo?'':`<label>Emphasis<select id="priority">${[['balance','Balanced'],['river','River ×3'],['side','Side ×3']].map(([k,v])=>`<option value="${k}" ${drillPriority===k?'selected':''}>${v}</option>`).join('')}</select></label>`}
    ${button('runSwap','Change drills '+icon('arrow',15),'textlink')}</div>
    <div class="runScale" aria-hidden="true">
     ${plan.selected.map(d=>`<i class="${id(d)} ${d===current.drill?'active':''}" style="flex:${d.cost}"></i>`).join('')}
     ${budget>plan.minutes?`<i class="spare" style="flex:${budget-plan.minutes}"></i>`:''}</div>
    <div class="runCount"><span>${plan.minutes} / ${budget} min${budget>plan.minutes?'　·　'+(budget-plan.minutes)+' free':''}</span><span>${plan.score} / ${plan.total} priority points</span></div>`
}

function alternatives(ctx,plan){
  const {button,budget}=ctx
  return `<div class="runVariants"><div class="eyebrow">${budget} minutes　 /　 Current block · ${plan.score} points</div>
    <p>Reserve one drill and recalculate the rest. ${plan.drills.some(d=>d.pinned)?'The evidence test always goes first. ':''}Each row shows what leaves the current block. Only the priority weights are scored.</p>
    ${request?button('runRelease','Restore automatic selection','textlink'):''}
    ${plan.drills.map((d,j)=>{
      const alt=plan.options[j],included=plan.selected.includes(d)
      const lost=plan.selected.filter(x=>!alt.selected.includes(x)),gain=alt.selected.filter(x=>!plan.selected.includes(x)&&x!==d)
      const text=d.pinned?'Reserved from Evidence':plan.request===id(d)?'Reserved by coach':included?'In this block':'Alternative'
      const delta=alt.score-plan.score
      return `<div class="runOption"><div><small>${text}　/　${d.cost} min　·　${plan.weights[id(d)]} pts</small><h3>${d.name}</h3><p>${d.reason}</p>
        ${alt.score<0?'<p>Too long for the remaining minutes.</p>':`<p><strong>${alt.score} pts (${delta>0?'+':''}${delta})</strong>　${lost.length?'Drop '+list(lost)+'.':'Keep all current drills.'} ${gain.length?'Also add '+list(gain)+'.':''}</p>`}
        </div>${d.pinned||alt.score<0?'':plan.request===id(d)?button('runRelease','Release'):button('runForce','Reserve','',id(d))}</div>`
    }).join('')}</div>`
}

function staffDecision({esc,button},drill,entry){
  return `<div class="runDialog"><h3>${drill.name}</h3><p>${drill.fail}</p>
    <label>Coach’s note <textarea id="runNote" maxlength="320" rows="3" placeholder="What needs to change before the next run?">${esc(entry?.reason||'')}</textarea></label>
    <p>Choose a decision to save this note for this drill in the current tab. Download the brief to keep it. This judgment leaves draft scores unchanged.</p>
    <div class="row">${verbs.map(k=>button('runStamp',k,entry?.status===k?'primary':'',k)).join('')}${entry?button('runForget','Clear decision','textlink'):''}</div></div>`
}

function method(ctx,plan){
  const {fixedMemo:f,R}=ctx
  const legend=f?'Staff approval gets six points, timing four, execution three, a blind role call two and denial one.':
  'Each map drill gets one point plus the checks lost by relying on the other finish. Multiply that by the chosen emphasis. Add three for a live route you selected. Reviewing a flex gets three points. Timing gets two, or five for staggered jobs. Testing denial gets two. A substitute earns two, or four for the current reply. Blind calls get one.'
  return `<details class="runMethod"><summary>What determines priority?</summary>
     ${f?'':`<p>Two finishes for ${R.same.mode==='river'?'river collapse':'side pressure'} protect ${R.same.value}/5 checks. Two routes protect ${R.floor}/5. ${R.certificate.some(c=>c.replacements.length)?'One tactic can match these replies. Check the substitute pairs before rehearsing both routes.':'Each tactic falls short on at least one individual reply. The worst case can still tie.'}</p>
     ${R.certificate.map((c,i)=>c.replacements.length?`<p><strong>${ctx.routes[i]} only</strong> · ${c.replacements.map(p=>p.join(' + ')).join(' / ')}</p>`:'').join('')}`}
     <p>Test all ${2**plan.drills.length} sets of drills. Respect reservations when they fit, then maximize the priority covered. Count each risk once and favor shorter blocks on ties. If time is cut, the evidence test has first claim on 15 minutes. A manual reservation applies again when it fits.</p>
     <p>${legend} These are planning weights. They do not predict the outcome of a scrim.</p>
   </details>`
}

export function runSheet(ctx,plan,shorter){
  const {button,icon,fixedMemo:f,assignment}=ctx
  const drill=plan.selected.find(d=>id(d)===focus)||plan.selected[0]
  const trial=ctx.play?null:protocol(ctx)
  current={ctx,plan,drill}
  let minutes=0
  return `<article class="runBook ${ctx.play?'runFromBook':''}">
   <section class="runAgenda">
    <div class="eyebrow">Practice　 /　 ${ctx.play?'Second bans · Model':f?'Turn 16 · Staff review':'Model · Staff review'}</div>
    <h2>${ctx.play?'Test the <em>finish.</em>':f?'One pair to rehearse.':'One block <em>left.</em>'}</h2>
    ${f?`<p><strong>Ban ${f.row.ban}${f.current===f.row.ban?'':' instead of '+f.current}. Lock ${f.row.pair.join(' + ')}.</strong> At least ${f.row.value} of five checks across ${f.row.opposingPairs} modeled finishes. ${f.visible?'Role assumption · '+f.visible+'. ':''}${f.spell?`${f.spell} · ${f.credit} ${f.available?'available':'unavailable'}.`:''}</p>`:''}
    ${ctx.play?ctx.bookSettings(ctx,plan):settings(ctx,plan)}
    <div class="runRows">${plan.selected.map(d=>{const result=actions(ctx,plan,d,minutes);minutes+=d.cost;return result}).join('')}</div>
    ${assignment&&!f?`<div class="runPin"><span>15 min reserved from Evidence</span>${button('rpClear','Release the slot','textlink')}</div>`:''}
    ${(plan.request||plan.missed)&&!ctx.play?`<div class="runPin">${plan.missed?`<span>${plan.missed.name} no longer fits.</span>`:`<span>Coach’s choice　/　${plan.base.score-plan.score} pts given up</span>`}${button('runRelease','Restore automatic','textlink')}</div>`:''}
    <div class="runCut">
      <div class="eyebrow">If you lose 15 minutes</div><p>${list(shorter.selected)||'No full drill fits. Review the draft offline.'}</p>
      ${shorter.missed?`<small>${shorter.missed.name} would no longer fit.</small>`:''}
    </div>
    <div class="runButtons row">${button('save','Download brief '+icon('arrow',16),'primary')}${button('print','Print / PDF','plain')}</div>
   </section>
   ${rehearsal(ctx,plan,drill)}
   </article>
   ${trial?`<div class="runFoot"><div><div class="eyebrow">Side timing　/　${trial.runner} rotates　·　vs ${trial.fourth} + ${trial.last}</div><p>${verdict(trial)}</p></div>${button('waves','Rotation notebook '+icon('arrow',15),'textlink')}</div>`:''}
   ${f?`<div class="row studyBack">${button('restoreCut',f.visible?'Return to the role test':'Restore original setup')}${button('clearMemo','Prepare the new fork instead')}</div>`:''}
   ${ctx.play?ctx.bookMethod(ctx,plan):method(ctx,plan)}`
}

export function runAction(key,value,{show,dialog,render,focusHeading}){
  if(!current)return
  const {ctx,drill,plan}=current
  if(key==='runSwap')return show('Change the block',alternatives(ctx,plan),true)
  if(key==='runJudge'&&drill)return show('Staff decision',staffDecision(ctx,drill,staffRecord(ctx,drill)))
  if(key==='runPick')focus=value
  if(key==='runForce'){
    request=focus=value
    dialog.close()
  }
  if(key==='runRelease'){
    request=focus=null
    dialog.close()
  }
  if(key==='runStamp'&&drill&&verbs.includes(value)){
    const reason=dialog.querySelector('#runNote').value.trim()
    records.set(drillKey(ctx,drill),{status:value,reason})
    dialog.close()
  }
  if(key==='runForget'&&drill){
    records.delete(drillKey(ctx,drill))
    dialog.close()
  }
  render()
  if(key==='runPick'||key==='runForce'){
    const header=document.querySelector('#runTest h3')
    if(innerWidth<=890)document.querySelector('#runTest')?.scrollIntoView({block:'start'})
    focusHeading(header,true)
  }
}
