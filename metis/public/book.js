import {portrait} from './map.js'
// A row is one exact closing pair with its intended map jobs. Every stop
// is caused by a named draft action. Checks are evaluated at the last pick.
const number=n=>n.toLocaleString('en-US')
const kind=p=>p.mode==='river'?'River collapse':'Side pressure'
const letter=i=>String.fromCharCode(65+i)
const pair=p=>p.pair.join(' + ')
const scope=d=>d.expanded?d.wide:d.base
const winner=d=>d.menu?.find(p=>p.id===d.line?.best)
const answer=(d,p)=>d.line?.answers.find(a=>a.id===p?.id)
const chosen=d=>answer(d,winner(d))
const order=d=>d.bans.concat(d.fourth?[d.fourth]:[])
const eligibility=(d,p)=>order(d).findIndex(c=>p.pair.includes(c))
const countText=(n,s)=>number(n)+' '+s+(n===1?'':'s')
const word=n=>['Zero','One','Two','Three','Four','Five','Six','Seven','Eight'][n]||number(n)
const job=p=>p.mode==='river'?'Group for the river entrance. Layer engage through the choke.':
  p.solo+' pressures side. '+(p.holder?p.holder+' holds mid. ':'No credited wave holder. ')+(p.mover?p.mover+' rotates.':'No credited rotator.')
const fixture=(ctx,d)=>`Cloud9 vs ${ctx.D.scouts.S.team} · Game ${ctx.D.games.length} · ${ctx.D.locked.length} locked`
function historic(ctx,r){
  const last=r.games.at(-1)
  return `${r.player||r.role} · ${r.champion} ${r.role.toLowerCase()} · ${countText(r.starts,'start')}${last?' · '+ctx.date(last.at)+' vs '+last.vs+' G'+last.game:''}`
}

function sequence({button,icon,D,esc},d){
  const moves=order(d),letters=d.menu.map((p,i)=>letter(i))
  const actors=[D.scouts.S.team,'C9',D.scouts.S.team,'C9',D.scouts.S.team]
  const steps=actors.map((team,i)=>{
    const verb=i===4?'Pick':'Ban'
    const title=(i+13)+' · '+team+' '+verb.toLowerCase()
    const name=moves[i]
    return `<button data-do="bkBack" data-val="${i}" class="bkMove ${i%2?'us':'them'} ${i===moves.length?'next':''}" ${i>moves.length?'disabled':''}
      title="${title}" aria-description="${title}${name?'. Change move.':''}">
      <small>${13+i}<span> · ${verb}</span></small><span class="bkPortrait">${name?portrait(name):''}</span><b>${name||'—'}</b>
      <i>${i%2?'C9':'Opp.'}</i></button>`
  }).join('')
  const deck=d.menu.map((p,i)=>`<button class="plain bkSlot ${p.mode}" data-do="bkCard" data-val="${i}" aria-description="Review lineup.">
    <span class="routeId">${letters[i]}</span>
    <span><small>${kind(p)}</small><strong>${p.pair[0]} <em>+</em> ${p.pair[1]}</strong></span></button>`).join('')
  const endpoints=d.menu.map((p,i)=>{
    const a=answer(d,p),cut=eligibility(d,p)
    const status=cut>=0?'Out at '+(13+cut):a?a.score===null?'No last pick':a.score+' of 5 checks':'Available'
    return `<button class="plain bkPoint ${p.mode} ${cut>=0?'cut':a&&!a.meets?'below':''}" data-do="bkCard" data-val="${i}" aria-label="${a?.score!=null?a.score+'/5 · ':''}${letters[i]} · ${status}. Review the line.">
      ${cut>=0?'×':a?.score!=null?`${a.score}<small>/5</small>`:a?'—':icon('arrow',17)}</button>`
  }).join('')
  const paths=d.menu.map((p,i)=>{
    const cut=eligibility(d,p),end=cut>=0?60+120*cut:600
    const style=cut>=0?'cut':answer(d,p)&&!answer(d,p).meets?'below':''
    const alive=Array.from({length:cut>=0?cut:5},(_,j)=>`<i class="bkNode ${j<moves.length?'passed':''}" style="left:${10+j*20}%"></i>`).join('')
    return `<div class="bkSignal ${p.mode} ${style}" aria-hidden="true">
      <svg viewBox="0 0 600 68" preserveAspectRatio="none">
        <path class="bkBase" d="M0 34H600"/>
        <path class="bkFlow" d="M0 34 H${end}" pathLength="1"/>
      </svg>${alive}
      ${cut>=0?`<i class="bkStop" style="left:${10+cut*20}%">${icon('close',18)}</i>`:''}</div>`
  }).join('')
  const survivors=actors.map((_,j)=>`<span>${j<moves.length?d.menu.reduce((count,p)=>count+Number(eligibility(d,p)<0||eligibility(d,p)>j),0):'·'}</span>`).join('')
  return `<div class="bkTrace">
    <div class="bkKey"><div class="eyebrow">From turn 12 <b>/</b> Alternate line</div>${button('bkReset',icon('reset',15)+' Start over','plain')}</div>
    <div class="bkDiagram">
      <div class="bkLabel">C9 finishes</div>
      <div class="bkMoves">${steps}</div><div class="bkLabel bkEnd">Checks</div>
      <div>${deck}</div><div class="bkPaths">${paths}</div><div>${endpoints}</div>
      <div class="bkLabel bkSurvive">Still open</div><div class="bkRemaining">${survivors}</div>
    </div>
    <div class="bkChartNote"><span>${icon('swap',15)} Select a move to rewind or a finish to inspect.</span>${button('bkProof','Why '+d.menu.length+'? '+icon('book',15),'textlink')}</div>
  </div>`
}

function pickButton({button,icon},d,row,selected=false){
  const next=row.modes.length===2?'Both routes':row.modes.length?(row.modes[0]==='river'?'River':'Side'):'Below target'
  return button('bkPick',`<b>${row.name}</b><span>${next}${icon('arrow',14)}</span>`,`bkPick ${row.modes.length===1?row.modes[0]:''} ${selected?'active':''}`,row.name)
}
function livePick(ctx,book){
  const {button,icon,D}=ctx,d=book.data
  if(d.choices){
    const our=d.bans.length%2,idx=13+d.bans.length
    const rows=d.choices.filter(r=>!r.other).slice(0,3)
    return `<div class="eyebrow">Turn ${idx} · ${our?'Cloud9':D.scouts.S.team}</div>
      <h2>${our?'Protect a reply.':'Cut a finish.'}</h2>
      <p>${our?'Ban a threat. “Safe” means you can still meet the target after every modeled reply.':'Choose an opposing ban. The letters show which prepared finishes you remove.'}</p>
      <div class="bkOptions">${rows.map(r=>banButton(ctx,d,r)).join('')}</div>
      ${button('bkMore','All ban choices '+icon('arrow',14),'textlink')}`
  }
  return `<div class="eyebrow">Pick four · ${D.scouts.S.team}</div>
    <h2>Make them commit.</h2><p>Every pick below leaves a role-complete enemy draft. The label shows which route can meet ${d.target}/5 after their last pick.</p>
    <div class="bkOptions">${d.picks.slice(0,3).map(row=>pickButton(ctx,d,row)).join('')}</div>
    ${button('bkMore','All '+d.picks.length+' choices '+icon('arrow',14),'textlink')}`
}

function banButton({button,icon},d,r){
  const ours=d.bans.length%2
  const note=ours?r.safe?'Safe':'Can fail':r.removes.length?'Cuts '+r.removes.map(id=>letter(d.menu.findIndex(p=>p.id===id))).join(' + '):'No direct cut'
  return button('bkMove',`<b>${r.name}</b><span>${note}${icon('arrow',14)}</span>`,'bkPick '+(!r.safe?'risk':''),r.name)
}

export function optionsSheet(ctx,d){
  const {button,choices}=ctx
  const ours=d.bans.length%2
  if(d.choices)return `<p>${ours?'Safe means Cloud9 retains a response to every remaining attack. A risky ban leaves at least one way to break the book.':'A ban can remove more than one finish. A red label means the opponent can force a failure.'} Both teams must leave at least one supported enemy pair. Bans reset after this game.</p>
    <div class="bkList">${d.choices.filter(r=>!r.other).map(row=>banButton(ctx,d,row)).join('')}</div>
    <h4>Other legal bans · ${d.other.length}</h4>
    <p>Each has the same effect here. None appears in a possible route or opposing pair.</p>
    <div class="row"><select id="bkNeutral" aria-label="Other ban">${choices(d.other,d.other[0])}</select>${button('bkOther','Ban champion')}</div>`
  return `<p>Every opponent fourth pick within these role pools. The label shows which tactic still meets the target against every supported final pick.</p>
    <div class="bkList">${d.picks.map(row=>pickButton(ctx,d,row,row.name===d.fourth)).join('')}</div>`
}


function rail(ctx,book){
  const {button,icon,D}=ctx,d=book.data
  if(!d.line)return livePick(ctx,book)
  const c=winner(d),a=chosen(d),caseData=scope(d),other=d.wide
  const call=button('bkMore',countText(d.picks.length,'fourth pick')+' '+icon('arrow',15),'textlink')
  const ref=d.expanded?caseData.entrants?.[0]:null
  const stage=book.stage
  const timing=c?.mode==='river'&&a?.last?button('bkDuties','Test who commits first '+icon('arrow',15),'textlink',d.menu.indexOf(c)+'|'+a.last):''
  if(stage==='review'){
    const held=!!a?.meets
    const detail=d.review?.map(e=>e.champion+' '+e.role.toLowerCase()).join(', ')
    return `<div class="eyebrow ${held?'':'alert'}">Pool challenge · Modeled</div>
      <h2>${held?'This line holds.':'The book breaks.'}</h2>
      <p>${detail?'Allow '+detail+'.':'Original approvals.'} ${c?d.fourth+' leaves '+pair(c)+' at '+a.score+'/5 into '+a.last+'.':'No rehearsed pair can answer '+d.fourth+'.'}</p>
      <p>${d.cost.force?'Cloud9 can protect the book with targeted bans.':'With this book the opponent can force a miss even if Cloud9 adapts both bans.'}</p>
      <div class="bkOptions">${c?button('bkCard','Inspect '+pair(c)+' '+icon('arrow',15),'primary',d.menu.indexOf(c)):''}
      ${button('bkBack','Rewind the first Cloud9 ban','',1)}</div>
      ${button('bkFault','Review approvals '+icon('arrow',15),'textlink',D.id+'|'+book.challenge.selection)}`
  }
  if(stage==='gap'){
    return `<div class="eyebrow alert">Budget cut · ${book.budget} min</div>
      <h2>Missing a reply.</h2>
      <p>${book.short.map(id=>pair(d.menu.find(p=>p.id===id))).join(' and ')} can’t cover ${d.fourth} after these bans.</p>
      <p>The chart shows the full set. Bring back ${pair(c)} for ${a.score}/5 against ${a.last}.</p>
      <div class="bkOptions">${button('bkDrill','Rebalance drills '+icon('arrow',15),'primary')}${button('bkCard','Inspect '+pair(c),'',d.menu.indexOf(c))}</div>`
  }
  if(stage==='attack'){
    const offered=caseData.fixes[0],replacement=caseData.swaps[0]
    return `<div class="eyebrow alert">Counterexample · ${D.scouts.S.team}</div>
      <h2>${d.fourth} breaks it.</h2>
      <p>${c?`${d.fourth} leaves ${pair(c)} at ${a.score}/5 into ${a.last}.`:'No prepared finish has a supported answer.'} ${ref?`${ref.player} had ${countText(ref.starts,'earlier start')} on ${ref.champion} ${ref.role.toLowerCase()}.`:''}</p>
      ${c?button('bkCard','Inspect the last pick '+icon('arrow',15),'textlink',d.menu.indexOf(c)):call}
      <div class="bkOptions">
      ${timing}
      ${offered?button('bkFix',`<span><small>Spend a ban</small><b>Ban ${offered}</b></span>${icon('arrow')}`,'bkRepair',offered):''}
      ${replacement?button('bkSwap',`<span><small>Keep both bans</small><b>Rehearse ${replacement.new}</b></span>${icon('arrow')}`,'bkRepair primary',0):''}</div>
      ${caseData.swaps.length>1?button('bkRepairs','Compare all '+caseData.swaps.length+' substitutions','textlink'):''}`
  }
  const fixed=['ban','swap'].includes(stage)
  if(fixed){
    const sub=caseData.swaps[d.swap]
    return `<div class="eyebrow">${stage==='ban'?'Protection · One ban':'Protection · One substitution'}</div>
      <h2>${stage==='ban'?'Spend one ban.':'Keep both bans.'}</h2>
      <p>${stage==='ban'?`Deny ${book.ban} and keep the original finishes.${c?' '+pair(c)+' now clears '+a.score+'/5 against '+a.last+'.':''}`:
      `${sub.new} replaces ${sub.old}. ${countText(sub.starts,'prior start')} in ${sub.role.toLowerCase()}, ${countText(sub.prior,'earlier game')} with this pair on Cloud9.`}</p>
      ${d.bans[2]!==caseData.attack.bans[2]||d.fourth!==caseData.attack.fourth?'<p>The original attack no longer fits these pools. The chart shows a supported alternative.</p>':''}
      <p>${!d.cost.losses?'The target holds with any two supported Cloud9 bans outside the prepared pairs.':`Spend the ban on turn 14. Waiting until turn 16 can close the window.`}</p>
      <div class="bkOptions">${button('bkDrill','Plan the rehearsal '+icon('arrow'),'primary')}
      ${c?button('bkCard','Check '+pair(c),'',d.menu.indexOf(c)):''}</div>
      ${button('bkAttack',icon('back',15)+' Retry the attack','textlink',d.expanded?'wide':'base')}`
  }

  const single=['river','side'].map(mode=>d.picks.find(p=>p.name===d.fourth&&p.modes.length===1&&p.modes[0]===mode)||
    d.picks.find(p=>p.modes.length===1&&p.modes[0]===mode))
  const fork=single.every(Boolean)&&single.some(p=>p.name===d.fourth)
  const threat=d.cost.losses?caseData:!d.expanded&&other?.attack?other:null
  const oneOff=threat?.entrants?.[0]
  return `<div class="eyebrow">Turn 17 · ${D.scouts.S.team}</div>
    <h2>${fork?'One pick short.':c?kind(c)+'.':'No finish holds.'}</h2>
    <p>${fork?`Take ${d.fourth} and Cloud9 can ${c.mode==='river'?'group at river':'pressure side'} with ${pair(c)}. Change your pick to force the other route.`:
      c?`Cloud9 can lock ${pair(c)}. The hardest supported answer is ${a.last}, leaving ${a.score}/5. ${a.meets?'':'That misses the target.'}`:'Change an earlier ban or review the player pools.'}</p>
    ${fork?`<div class="bkOptions">${single.map(row=>pickButton(ctx,d,row,row.name===d.fourth)).join('')}</div>`:''}
    ${call}
    <div class="bkChallenge">
      ${threat?`<p>${oneOff?`${oneOff.player} has ${countText(oneOff.starts,'start')} on ${oneOff.champion}. What if you include it?`:'A different ban sequence can defeat this rehearsal.'}</p>
        ${button('bkAttack',(oneOff?'Test their one-offs':'Play the counter')+' '+icon('arrow'),'primary',threat===other?'wide':'base')}`:
        button('bkDrill','Plan the rehearsal '+icon('arrow'),'primary')}
    </div>`
}
function proofSummary(ctx,d){
  const {button,icon}=ctx
  const b=d.base, r=b.comparisons
  const prior=Object.entries(b.summary).filter(([k])=>+k<d.menu.length).reduce((t,[_,v])=>t+v.tested,0)
  const head=b.minimum?`${word(b.minimum)} is the minimum.`:`${word(d.menu.length)} finishes cover the draft.`
  const explainer=b.minimum?`${prior?number(prior)+' smaller sets fail. ':''}${b.complete?number(b.count)+' of '+number(b.summary[b.minimum].possible)+' sets of '+b.minimum+' pass.':''}`:`Proven lower bound ${b.lower}. A smaller set could still work.`
  return `<section class="bkFinding">
    <div><div class="eyebrow">Original pools · ${d.target} of 5 checks</div><h3>${head}</h3><p>${explainer}</p></div>
    <div class="bkControls">${[['river','River only'],['side','Side only'],['fixed','Lock early'],['react','Wait for pick']].map(([k,title])=>`<div><small>${title}</small><strong class="${r[k].force?'holds':''}">${r[k].force?'Holds':'Fails'}</strong></div>`).join('')}</div>
    ${button('bkProof','See the proof '+icon('arrow',16))}</section>`
}

function pressureControls(ctx,book){
  const {button,icon}=ctx,d=book.data
  if(!d)return ''
  const weak=d.base.weak?.[0]
  return `<div class="bkStress">
    <div class="eyebrow">Test the assumptions</div>
    <div class="row">
    ${book.veto?button('bkVeto','Restore '+book.veto.champion+' '+book.veto.role.toLowerCase(),'active'):
     weak?button('bkVeto','Veto '+weak.champion+' '+weak.role.toLowerCase()+' · '+countText(weak.starts,'start')):''}
    ${button('bkFront',d.contract==='front'?'Allow a lighter front line':'Require two frontliners',d.contract==='front'?'active':'')}
    ${button('bkTarget',d.target===3?'Raise target to 4/5':'Restore target 3/5',d.target===4?'active':'')}
    ${button('pools','Player pools '+icon('settings',15),'quiet')}
    </div></div>`
}

function failure(ctx,book){
  const {button,icon}=ctx,d=book.data
  const r=d?.base.comparisons.react
  return `<section class="board bkEmpty">
    <div class="eyebrow">${r?'Test failed · '+d.target+' of 5 checks':'Outside live coverage'}</div>
    <h2>${r?'No playbook holds.':'Review the opening.'}</h2>
    <p>${r?`${d.base.details.admitted} finishes meet the required jobs. ${r.plans?'Even with every usable substitution, Cloud9 cannot guarantee the target.':'None can meet the target against a supported response.'}`:ctx.esc(book.error)}</p>
    ${r?.witness?`<div class="bkCounter">${fragility(ctx,r)}</div>`:''}
    <div class="row">${(r?button('bkBase','Restore the original test','primary'):button('reset','Restore example','primary'))+button('pools','Review player pools')+button('lab',icon('back',16)+' Draft lab','textlink')}</div></section>
    ${pressureControls(ctx,book)}`
}

export function bookRoom(ctx,book){
  const {button,icon,D}=ctx,d=book.data
  const title=`<div class="mast bkMast"><div><div class="eyebrow"><span class="dot"></span>${fixture(ctx,d)}</div><h1>Second ban phase</h1></div>
    <div class="actions">${button('lab',icon('back',16)+' Draft lab','quiet')}${button('bkFault','Break the book','quiet','77|')}${button('bkProof','Method '+icon('book',15),'', '')}${d?.menu?button('bkDrill','Rehearse '+icon('arrow',15)):''}</div></div>`
  if(!d&&!book.error)return `<p class="load" role="status">Testing the last four bans…</p>`
  if(!d?.menu)return title.replace(button('bkProof','Method '+icon('book',15),'', ''),'')+failure(ctx,book)
  const seats=d.prefix,th=scope(d).details
  return title+`<div class="board bkBoard">
    <div class="opening"><div class="team"><strong>C9</strong>${[6,9,10].map(i=>`<span class="champ">${portrait(seats[i])}${seats[i]}</span>`).join('')}</div>
    <div class="team"><strong>${D.scouts.S.team}</strong>${[7,8,11].map(i=>`<span class="champ">${portrait(seats[i])}${seats[i]}</span>`).join('')}</div>
    ${button('bkScope',`${d.review?'Selected additions':d.expanded?'Expanded':'Original'} · ${th.theirPairs} opposing pairs ${icon('down',14)}`,'plain')}</div>
    <div class="stage bkStage">
      ${sequence(ctx,d)}
      <aside class="controls bkPanel" aria-live="polite">${rail(ctx,book)}</aside>
    </div>
  </div>
  ${proofSummary(ctx,d)}${pressureControls(ctx,book)}
  <footer><span>MĒTIS　/　What-if draft · ${ctx.date(D.before)} cutoff</span>${button('bkScope','Assumptions and source games ↗','plain')}</footer>`
}


function fragility(ctx,control){
  if(control.force)return 'Survives every modeled attack.'
  if(!control.plans)return 'No finishes qualify.'
  const atk=control.witness
  if(!atk)return `${control.fails[0]} can open a forcing sequence.`
  if(!atk.bans.length&&!atk.steal)return 'Fails even before considering how both sides ban.'
  return `${atk.bans.length?'Ban '+atk.bans.join(' and ')+(atk.steal?', then ':'.'):''}${atk.steal?(atk.bans.length?'take ':'Take ')+atk.steal+' if open. Every remaining finish needs it.':''}`
}
export function proofSheet(ctx,book){
  const d=book.data,b=d.base,m=b.minimum,comp=b.comparisons
  const cost=d.cost
  const any=d.wide
  const weak=b.weak[0]
  const invariant=b.common.filter(([role,c])=>!d.prefix.includes(c)).map(([r,c])=>c+' '+r.toLowerCase())
  const riverCount=Object.keys(b.rivers||{})
  const size=b.details
  return `<div class="bkStudy"><div class="eyebrow">Before the second bans · Original pools</div>
    <h3>${m?word(m)+' finishes required.':'A working set of '+d.menu.length+'.'}</h3>
    <p>Only the first 12 actions and the earlier game locks are fixed. Team two bans first and third. Cloud9 answers each ban, waits for the opposing fourth pick, then takes one prepared pair. Their final pick can be anything the roles still allow.</p>
    <h4>What counts as a finish</h4>
    <p>One exact pair and one way to play the map. River needs area control and two ways to engage${d.contract==='front'?', plus two frontliners':''}. Side needs a solo threat, a wave holder and a rotator${ctx.D.sequential?' who may move after clearing':' on separate champions'}. Require ${d.target} of five checks against every supported last pick. A line with no opposing last pick cannot pass.</p>
    <p>${size.ourPairs} role-complete pairs yield ${size.plans} tactical options. ${size.admitted} meet the required jobs. ${size.usable} can pass somewhere.</p>
    <div class="bkTable"><div><b>Finishes</b><b>Sets tested</b><b>Pass</b></div>
      ${Object.entries(b.summary).map(([k,v])=>`<div><strong>${k}</strong><span>${number(v.tested)} / ${number(v.possible)}</span><b>${number(v.winners)}</b></div>`).join('')}
    </div>
    ${!b.complete?`<p>The last family was not fully enumerated. ${m?'All smaller sets have been excluded.':'The proven lower bound is '+b.lower+'.'}</p>`:`<p>${b.passive} of ${b.count} passing sets leave both bans free outside the prepared pairs. ${riverCount.length===1?'Every minimum set uses '+riverCount[0]+' river and '+(m-Number(riverCount[0]))+' side.':''}</p>`}
    <h4>Allow every substitution</h4>
    ${[['river','Only river'],['side','Only side'],['fixed','Choose a pair after bans, before pick four'],['react','Choose after pick four']].map(([k,l])=>`<div class="bkTrial"><strong>${l}</strong><p>${fragility(ctx,comp[k])}</p></div>`).join('')}
    ${invariant.length?`<h4>Required across all minimum sets</h4><p>${invariant.join(' · ')}. These assignments are necessary somewhere in each set, across all legal role mappings.</p>`:''}
    ${weak?`<p>Least-supported role to check · ${historic(ctx,weak)}</p>`:''}
    <h4>Ban freedom</h4>
    <p>${size.available} possible first bans collapse into ${size.classes} effect classes. Each ban must leave at least one opposing role pair. We keep order for decisions and merge repeated end states for scoring.</p>
    <p>For the current set, ${number(cost.losses)} of ${number(cost.eligible)} distinct end states fail when C9 avoids its prepared picks. Counts are distinct ban effects. They have no frequency weights.</p>
    ${any?.surviving!=null?`<p>${d.review?'Add only '+d.review.map(e=>e.champion+' '+e.role.toLowerCase()).join(', ')+'.':'Widen the opponent pool to one prior team game.'} ${any.surviving} of the original ${b.count} minimum sets still work with adaptive bans. ${any.passive} still leave both bans free.</p>`:''}
    <h4>How the set was picked</h4>
    <p>Among the smallest sets found, prefer those needing no targeted ban, fewer roles with under two starts, more prior pair appearances, then more team experience on the picks. Large searches can stop at the first certified set. No later pick, game outcome or actual player assignment enters the search.</p>
    <p>These are editable tactical checks. They do not establish that a fight, draft or game will be won. The stricter job requirements apply to this rehearsal only. The turn-17 Lab also scores partial job coverage.</p>
    <div class="row">${ctx.button('bkScope','Review the evidence '+ctx.icon('arrow',15),'textlink')}${ctx.button('bkAudit','Check historical coverage','quiet')}</div></div>`
}

export function scopeSheet(ctx,book){
  const d=book.data,{base:b,wide:w}=d,{D,button}=ctx
  return `<div class="bkStudy">
    <div class="eyebrow">${fixture(ctx,d)}</div><h3>Which picks count?</h3>
    <p>Earlier whole series only, before ${ctx.date(D.before)}. ${D.playerMinimum?'Every player needs at least '+countText(D.playerMinimum,'earlier start')+' on that champion and role.':'Use catalog lanes.'} Staff edits take priority.</p>
    <div class="row">${button('bkFault','Test one-off approvals','',D.id+'|')}${button('bkAudit','Check coverage across recorded games '+ctx.icon('arrow',15),'textlink')}</div>
    <div class="bkTrial"><strong>Original · ${countText(b.details.theirPairs,'opposing pair')}</strong>
    <p>At least ${b.details.enemyMinimum} team picks. ${b.details.replies} distinct fourth picks.</p>
    ${button('bkBase','Replay original','textlink')}</div>
    ${w&&!w.reason?`<div class="bkTrial"><strong>${d.review?'Selected additions':'Expanded'} · ${countText(w.details.theirPairs,'opposing pair')}</strong>
    <p>${d.review?'Add only '+d.review.map(e=>e.champion+' '+e.role.toLowerCase()).join(', ')+'.':'Allow a single team pick.'} Keep Cloud9’s preparations unchanged. ${w.details.replies} fourth picks. ${w.force?'Cloud9 can still protect the target.':'Even optimal bans can fail.'}</p>
    ${w.attack?button('bkAttack','Play the counter →','textlink','wide'):button('bkWide','Rehearse expanded pool','textlink')}</div>`:''}
    ${w?.entrants?.length?`<h4>Added roles in the counterexample</h4>
    ${w.entrants.map(r=>`<p>${historic(ctx,r)}</p>`).join('')}<p>The earlier record supports the assignment. The ban sequence and reply are generated.</p>`:''}
    ${w?.reason?`<p>${ctx.esc(w.reason)}</p>`:''}
    <h4>Cloud9 player checks</h4>${b.weak.map(r=>`<p>${historic(ctx,r)}</p>`).join('')||'<p>No assignment has fewer than two prior starts.</p>'}
    <p>Dates, roles and picks from LoL-Draft and ChainCC. Full provenance is available in the local archive. Thresholds describe the replay. They cannot confirm readiness or team intent.</p>
    <div class="row">${button('bkProof','Review proof')}${button('pools','Edit assumptions')}</div>
    </div>`
}

export function repairSheet(ctx,d){
  const {button,icon}=ctx
  return `<p>Replace one champion in one role. Every option below keeps the other rehearsals and restores both free bans. Prior games together count Cloud9 drafts regardless of position.</p>
    ${scope(d).swaps.map((sub,i)=>`<div class="bkTrial"><strong>${sub.role} · ${sub.old} → ${sub.new}</strong>
    <p>${countText(sub.starts,'player start')} · ${countText(sub.prior,'earlier game')} on the pairing.</p>
    ${button('bkSwap','Test '+sub.new+' '+icon('arrow',14),'textlink',i)}</div>`).join('')}`
}


export function lineupSheet(ctx,d,i,last){
  const {button,D,M,icon}=ctx,p=d.menu[i],a=answer(d,p)
  const choice=a?.counters?.find(c=>c.last===last)||a?.counters?.[0]
  const blocked=eligibility(d,p)
  return `<div class="bkStudy"><div class="eyebrow">${letter(i)} · ${kind(p)}</div><h3>${pair(p)}</h3>
    <p>${job(p)}</p>
    <div class="bkTable"><div><b>Cloud9</b><b>Role</b><b>Prior starts</b></div>
    ${M.roles.map(role=>`<div><strong>${D.scouts.F.lineup[role]||role}</strong><span>${p.mapping[role]} · ${role}</span><span>${p.starts[role]}</span></div>`).join('')}</div>
    <p>${countText(p.seen.length,'earlier Cloud9 game')} with this pair in any role. ${p.seen.length?`Latest · ${ctx.date(p.seen.at(-1).at)} vs ${p.seen.at(-1).vs}.`:'Rehearse before approving.'}</p>
    ${blocked>=0?`<h4>Cut on turn ${blocked+13}</h4><p>${order(d)[blocked]} was ${blocked<4?'banned':'taken'}. Rewind to remove the denial.</p>${button('bkBack','Change turn '+(blocked+13),'primary',blocked)}`:
    choice?`<h4>${D.scouts.S.team} · after ${d.fourth}</h4><p>Lowest score ${a.score}/5 into ${a.last}. Select a different final pick to compare.</p>
      <div class="row bkLast">${a.counters.map(c=>button('bkLast',c.last+' · '+c.score,c.last===choice.last?'active':'',i+'|'+c.last)).join('')}</div>
      <p>${M.roles.map(r=>choice.enemy[r]).join(' · ')}</p>
      <h4>Against ${choice.last} · ${choice.score}/5</h4>
      <div class="bkChecks">${M.checks[p.mode].map((text,j)=>`<div><small class="${choice.tests[j]?'yes':''}">${choice.tests[j]?'Pass':'Miss'}</small>${text}</div>`).join('')}</div>
      <p>Five kit checks. The opponent may still execute a successful counter.</p>
      <div class="row">${p.mode==='river'?button('bkDuties','Test who commits first','',i+'|'+choice.last):''}${button('bkApply','Take to Series room '+icon('arrow',15),'primary',i+'|'+choice.last)}${button('bkDrill','Rehearse')}</div>`:
      `<p>${d.fourth?'No opposing last pick remains in this model. This finish earns no credit.':'Play the draft through turn 17 to inspect legal counterpicks.'}</p>`}
    </div>`
}

function rep(ctx,p){
  const names=ctx.D.scouts.F.lineup
  if(p.mode==='river'){
    const starts=ctx.M.roles.filter(r=>ctx.D.tags[p.mapping[r]].includes('start'))
    return `${starts.map(r=>(names[r]||r)+' on '+p.mapping[r]).join(' and ')} call first engage and follow-up. Fail if the second engage is spent before the opponent’s first reset or the choke is lost.`
  }
  return `${job(p)} Fail if the rotator leaves an uncovered wave or the four take contact before the call.${p.holder===p.mover?' Time the clear and departure separately.':''}`
}
const drillFor=(d,budget)=>d.practice?.rows.find(r=>r.slots===Math.floor(budget/15))||d.practice?.rows.at(-1)
const drillPlans=(d,r)=>r.ids.map(id=>d.menu.find(p=>p.id===id))
const drillGap=(d,r)=>{
  const x=r.example
  if(!x)return r.states===d.practice.states?'Every modeled ban state in this test retains an answer.':'The full set can also fail here. Revisit your bans before adding drills.'
  const recovery=x.restore.map(id=>pair(d.menu.find(p=>p.id===id))).join(' or ')
  return `Bans in order · ${x.bans.join(' / ')}. On ${x.fourth} fourth, no selected finish holds. Add ${recovery} to cover this line.`
}
export function bookDrill(ctx,d,budget){
  const {button,icon}=ctx,r=drillFor(d,budget)
  if(!r)return '<p>This set is too large for the live rehearsal allocator. Narrow your role pools and repeat.</p>'
  const practice=d.practice
  const guarantee=r.states===practice.states
  return `<div class="bkStudy">
    <div class="eyebrow">${fixture(ctx,d)}</div>
    <h3>${guarantee?'Cover the opening.':'Choose what to leave open.'}</h3>
    <p>One 15-minute setup per finish. Alternate sides for a second run. Start each lower-river sequence at the same wave state, 45 seconds before the objective. Log first contact and the first missed job.</p>
    <div class="row">${practice.rows.map(o=>button('bkBudget',o.slots*15+' min',o===r?'active':'',o.slots*15)).join('')}</div>
    <h4>${number(r.states)} / ${number(practice.states)} ban states covered</h4>
    <div class="bkMeter"><i style="width:${100*r.states/practice.states}%"></i></div>
    <p>${practice.pin.length?'Keep an answer to '+d.fourth+' on the selected line. ':''}${practice.ban?'Require the '+practice.ban+' ban. ':''}Maximize ban states with an answer to every pick, then total fourth picks covered. These are distinct modeled situations with equal weight. They do not estimate frequency.</p>
    <div class="bkCounter">${drillGap(d,r)}</div>
    ${r.example?button('bkGap','Replay that gap '+icon('arrow',14),'textlink'):''}
    ${drillPlans(d,r).map((p,i)=>`<div class="bkTrial"><div class="eyebrow">${i*15}–${(i+1)*15} min · ${kind(p)}</div><strong>${pair(p)}</strong><p>${rep(ctx,p)}</p></div>`).join('')}
    <div class="row">${button('bkSave','Save drill plan','primary')}${button('bkProof','Check assumptions')}</div></div>`
}

export function gapLine(d,budget){return drillFor(d,budget).example}
export function bookText(ctx,d,budget){
  const r=drillFor(d,budget),a=chosen(d)
  return [
    'MĒTIS    /    SECOND BANS    /    PRACTICE',
    fixture(ctx,d),'Evidence before '+ctx.D.before+' · '+scope(d).details.enemyMinimum+' prior opponent team pick minimum · '+d.target+'/5 checks',
    'Counterfactual exercise. Changes to player availability or timing require a fresh solve.',
    'Opening through 12 · '+d.prefix.join(' / '),
    'Earlier locks · '+(ctx.D.locked.join(' / ')||'None'),
    d.bans.length?'Bans from turn 13 · '+d.bans.join(' / '):'Rehearse both teams’ second bans.',
    d.fourth?'Opponent takes '+d.fourth+' fourth. '+(a?pair(winner(d))+' faces '+a.last+' at '+a.score+'/5.':'No supported answer.'):'',
    '',r.slots*15+' MINUTES    /    '+r.states+' of '+d.practice.states+' distinct ban states covered',
    d.practice.ban?'Protect the '+d.practice.ban+' ban.':'Avoid banning the prepared picks.',
    'One 15-minute setup per finish. Twice from the same wave state at objective −45s. Record first contact and missed jobs.',
    ...drillPlans(d,r).flatMap((p,i)=>['',i*15+'–'+(i+1)*15+' min    '+kind(p)+'    '+pair(p),
      ctx.M.roles.map(role=>(ctx.D.scouts.F.lineup[role]||role)+' · '+p.mapping[role]).join(' / '),rep(ctx,p)]),
    '',drillGap(d,r),
    r.slots>1?'If 15 minutes are cut · '+drillPlans(d,d.practice.rows[r.slots-2]).map(pair).join(' / '):'',
    'The model counts tactical checks. Roles are based on earlier games and declared assumptions.'
  ].join('\n')
}
