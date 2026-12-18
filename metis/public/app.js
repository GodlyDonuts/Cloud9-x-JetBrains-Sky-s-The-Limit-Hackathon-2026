import {openOpportunity} from './opportunity.js'
import {readDesk} from './closing.js'
import {seatReview} from './seating.js'
import {matchStudy} from './wave.js'
import {roleStudy} from './visible-view.js'
import {motionDesk} from './motion.js'
import {returnDesk} from './returns.js'
import {mayDesk} from './may.js'
import {relayDesk} from './relay.js'
import {decisiveDesk} from './decisive.js'
import {travelDesk} from './travel.js'
import {prepDesk} from './prep.js'
import {switchDesk} from './switch-desk.js'
import {partnerDesk} from './partners.js'
import {lastDesk} from './last.js'
import {infernalDesk} from './infernal.js'
import {playbook} from './book-controls.js'
import {filmRoom,filmSources,filmDrill,filmText,recordTrial,undoTrial} from './film.js'
const film={data:null,scene:0,frame:0,choice:null,trials:{},loading:false}
async function openFilm(){
  if(film.loading||film.data)return
  film.loading=true
  try{
    const data=await (await fetch('clips.json')).json()
    const replay=M.playoffs.find(g=>g.at===data.match.at&&g.game===data.match.game&&g.opponent===data.match.enemy)
    if(!replay)throw Error('The broadcast does not match a replay.')
    film.data=data
    film.replay=replay
    if(page()==='film')render()
  }finally{film.loading=false}
}
import {videoLink} from './proof.js'
let tactics=null
import {resourceView} from './resource-view.js'
let resources=null, resourceCard='',resourceMode='reference',resourceDate='',resourceOrigin=''
async function resourceReport(origin) {
  if (origin) {
    resourceOrigin=origin
    resourceDate=origin==='film'?'2026-09-01':D.before
    resourceCard=['film','roster'].includes(origin)?'':origin
    resourceMode=resourceCard==='wukong-pantheon'?'playerTeam':'reference'
  }
  if(!resources){
    show('Resource evidence','<p>Opening the frozen profiles…</p>',true)
    resources=await (await fetch('resources.json')).json()
    if(!dialog.open||$('#dialogTitle').textContent!=='Resource evidence')return
  }
  const back=resourceOrigin==='roster'?button('roster',icon('back',16)+' Role evidence','textlink'):''
  show('Resource evidence',resourceView({esc,button},resources,resourceDate,resourceCard,resourceMode)+back,true)
}
function resourceLink(){
  if (D.before<'2026-06-13'||D.before>='2026-09-01'||C.patchOnly||D.scouts.F.lineup.Jungle!=='Blaber')return ''
  const names=R.plans.map(p=>p.mapping.Jungle)
  if(!['Wukong','Pantheon'].every(c=>names.includes(c)))return ''
  return `<div class="hinge resources"><div>${icon('Jungle',19)}<span>Jungle budget</span></div><p>Can Blaber play Wukong and Pantheon on the same early farm?</p>${button('resources','Compare six measures '+icon('arrow',15),'textlink','wukong-pantheon')}</div>`
}
import {forecastRoom,reserveSources,reserveMethods,reserveComparison,scoutGames,approvalBanner} from './forecast.js'
const study={slate:null,team:null,index:0,results:null,control:null}
let watch=null,studyLoading=false
async function startStudy(){
  if(study.slate||studyLoading)return
  studyLoading=true
  try{
    study.slate=await api('forecast')
    study.team=D.scouts.S.team
    if(page()==='forecast')render()
  }finally{studyLoading=false}
}
import {carryRoom,carryText,carryProof} from './carry.js'
let carryState=null, carryStart='S', carryIndex=0, carried=null, carryRequest=0
import {defenseRoom, defensePractice, defenseText, defensePair, defenseSheet, defenseStudy} from './defense.js'
let supported=null, supportedOnly=false, caseSeat='F', defenseAudit=null, defenseDetail=null, defenseLast=null, replySort='worst'
import {cutSheet,abilitySheet} from './cuts.js'
let ability,cutReport,cutWide=false,cutBan='',fixedMemo=null
import {wavePanel,protocol,exportLog,importLog,addRep,removeRep} from './timing.js'
import {beliefPanel,beliefPlot,rosterReport,observations,roleLabel,escapeRoute,escapePanel,scoutPanel,rankReport} from './scout.js'
import {atlas,portrait} from './map.js'
import {openWindow,validateWindows} from './feed-view.js'
const sample={index:0,focus:null,riot:false}
import {bookPractice,bookBrief} from './book-rehearsal.js'
let bookMemo=null
import {runAction,resetPlan,rehearseReply} from './rehearsal.js'
import {assignmentDesk} from './repertoire.js'
let mapLayer=0
import {unavailable,championQuery,seriesRoom, evidenceRoom, practiceRoom, practiceText, coachSheet} from './rooms.js'

const $ = s=>document.querySelector(s)
const main=$('#main'), dialog=$('#drawer'), status=$('#status')
const page=()=>!location.hash||/^#relay(?:\/(?:tree|rift|practice))?(?:\?.*)?$/.test(location.hash)?'relay':location.hash==='#wave/flex'?'wave':/^#read(?:\/(?:(?:call\/)?[ctr]\d+|test|retest))?$/.test(location.hash)?'read':/^#returns(?:\/\d+)?$/.test(location.hash)?'returns':['wave','series','practice','evidence','forecast','film','book','motion','infernal','last','partners','switch','prep','travel','may','qiyana'].includes(location.hash.slice(1))?location.hash.slice(1):'lab'
const esc = value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const date = d=>new Date(d.slice(0,10)+'T12:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const routes=['River collapse','Side pressure']
const roles={Top:'M4 18V4H18L14 8H8V14Z M11 11H20V20H11Z',Jungle:'M12 21Q4 17 3 7L9 13 7 3 12 10 17 3 15 13 21 7Q20 17 12 21Z',Mid:'M4 15 15 4H20V9L9 20H4Z M4 9V4H9 M15 20H20V15',Bot:'M6 20H20V6L16 10V16H10Z M4 4H13V13H4Z',Support:'M2 6L12 10 22 6 18 12 14 13 12 21 10 13 6 12Z M12 3L14 5 12 7 10 5Z'}
const icons={...roles,arrow:'M4 12H20M14 6 20 12 14 18',down:'M5 9 12 16 19 9',close:'M5 5 19 19 M19 5 5 19',reset:'M3 11a9 9 0 1 1 2 7M3 4V11H10',settings:'M3 7H12 M16 7H21 M3 17H7 M11 17H21 M12 4V10H16V4Z M7 14V20H11V14Z',target:'M12 2V7 M12 17V22 M2 12H7 M17 12H22 M20 12A8 8 0 1 1 4 12 8 8 0 1 1 20 12Z',book:'M4 4H20V20H4Z M8 4V20 M11 9H17 M11 13H16',swap:'M3 7H20L16 3 M21 17H4L8 21',back:'M20 12H4L10 6M4 12L10 18'}
const icon=(name,size=18)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.6"><path d="${icons[name]}"/></svg>`
const button=(action,label,cls='',value='')=>`<button class="${cls}" data-do="${action}" data-val="${esc(value)}">${label}</button>`
const pick=(c,seat)=>`<span class="champ">${icon(M.lanes[c].length===1?M.lanes[c][0]:'swap',17)}${c}</span>`
const choices=(values,selected)=>values.map(x=>`<option ${x===selected?'selected':''}>${esc(x)}</option>`).join('')
const signs=['A','B']
let seatHistory=[],blind=false, answer=null, M,D,audit,C={},R,reply=null,view=null,busy=false,revision=0,report,transfer,tipTimer
let tab='archive',budget=60,drillPriority='balance',draftQuery='',horizon=1,customRoster=['Top','Jungle','Mid','Bot','Support']
let poolSeat='F',poolRole='Top',poolFilter='',traitName='',pending,privateReport=false
function notify(message='') {
  clearTimeout(tipTimer); status.textContent=message
  if(message)tipTimer=setTimeout(()=>status.textContent='',4200)
}
async function api(route,body={}) {
  const response=await fetch('/api/'+route,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  const result=await response.json()
  if (!response.ok) throw Error(result.error||'Analysis unavailable.')
  return result
}
function showFrame(){
  render()
  focusHeading($('.filmAct h2'),true)
  if(innerWidth<=900)$('.stillHead')?.scrollIntoView({block:'start'})
}
function focusHeading(target,scroll=false){
  if(!target)return
  target.tabIndex=-1
  target.focus({preventScroll:true})
  const box=target.getBoundingClientRect()
  if(scroll&&(box.top<0||box.bottom>innerHeight))target.scrollIntoView({block:'center'})
}
function restoreFocus(root){
  const active=document.activeElement
  if(!root.contains(active))return ()=>{}
  const id=active.id,trigger=active.dataset.do,value=active.dataset.val
  return ()=>{
    const match=id?root.querySelector('#'+CSS.escape(id)):trigger?
      [...root.querySelectorAll('[data-do]')].find(b=>b.dataset.do===trigger&&b.dataset.val===value&&!b.disabled):null
    if(match)match.focus({preventScroll:true})
    else if(active.matches('button,input,select'))focusHeading(root.querySelector('h2,h1'))
  }
}
function show(title,html,large=false){
  const restore=restoreFocus(dialog)
  const old=$('#dialogTitle')?.textContent
  dialog.className=large?'wide':''
  dialog.innerHTML=`<div class="dialoghead"><h2 id="dialogTitle">${title}</h2><button class="plain" data-do="close" aria-label="Close">${icon('close',24)}</button></div><div class="dialogbody">${html}</div>`
  if (!dialog.open) dialog.showModal()
  else if(old===title)restore()
  else focusHeading($('#dialogTitle'))
  dialog.scrollTop=0
}
async function update(config,go=null,keep=false,challenge=null){
  const token=++revision
  busy=true; document.body.classList.add('busy')
  try {
    const data=await api('solve',config)
    if(token!==revision)return
    D=data; C=config; R=D.result;bookDesk.reset(challenge);roleDesk.reset();comparison.reset();resetPlan();bookMemo=null
    if(D.historical){
      seatHistory=D.priorSeats.slice()
      delete C.copiedFrom
      delete C.orderTest
    }else if(D.games.length===1&&!D.games[0].length){
      delete C.copiedFrom
      delete C.orderTest
    }
    defenseDetail=null;defenseLast=null;replySort='worst'; fixedMemo=null; if(R?.plans)R.hinge=hinge(); blind=false;answer=null;reply=null;view=null;draftQuery=''
    horizon=Math.max(1,Math.min(horizon,5-D.games.length))
    if(!keep) dialog.close()
    if(go && go!==page()) location.hash=go
    else render()
  } finally {
    if(token===revision){busy=false;document.body.classList.remove('busy')}
  }
}
const allCases=()=>M.cases.concat(M.defenseCases,M.playoffs)
const selected=()=>allCases().find(g=>g.id===D.id)
const match=()=>D.games.at(-1)
const actor=seat=>seat==='F'?D.first:(D.first==='Cloud9'?D.scouts.S.team:'Cloud9')
const firstSix=seat=>match().slice(0,12).filter((_,i)=>M.picks.includes(i)&&actor(M.seats[i])===D.scouts[seat].team)
function mast() {
  const windowLabel=D.prospective&&D.before===M.lastCutoff?'through '+date(M.lastStart):'before '+date(D.before)+' UTC'
  const evidence=D.prospective?windowLabel:date(selected().at)+(D.before!==D.maximum||D.holdout?' · evidence '+windowLabel:'')
  const siblings=allCases().filter(g=>g.series===selected().series).sort((a,b)=>a.game-b.game)
  const forecast=(D.games.length<5&&[16,20].includes(match().length))?button('carry','Test G'+(D.games.length+1),'future'):''
  const games=D.historical&&siblings.length>1?`<div class="toggles" aria-label="Recorded games in this series">${siblings.map(g=>button('case','G'+g.game,g.id===D.id?'here':'',g.id)).join('')}</div>`:''
  if(document.body.classList.contains('atRift')){
    const origin=D.prospective?'Practice':D.historical?D.holdout?'Holdout':'LCS':'What-if'
    const team=(seat,name)=>`<div class="inkSide">
      <button class="plain inkName ${name.length>12?'longTeam':''}" data-do="cases" aria-label="Change matchup, ${name}">${name}${seat==='S'?icon('down',19):''}</button>
      <div class="inkPicks">${firstSix(seat).map(c=>`<span>${portrait(c)}${c}</span>`).join('')}</div>
      </div>`
    return `<div class="folio">
      <div class="inkMeta"><div class="inkDate">${origin}<i></i>${evidence}<i></i>${D.prospective?'Ref. patch':'Patch'} ${D.patch}</div>
        <div class="inkControls">${games||`<span>Game ${D.games.length}</span>`}${button('history',D.locked.length+' locked','plain')}${forecast}${button('pools',icon('settings',16)+' Edit pools','plain')}${button('cases',icon('swap',16)+' Match','plain')}</div>
      </div>
      <h1 class="srOnly">Cloud9 vs ${D.scouts.S.team}</h1>
      <div class="inkFixture">${team('F','Cloud9')}<em>vs</em>${team('S',D.scouts.S.team)}</div>
    </div>`
  }
  return `<div class="mast"><div><div class="eyebrow"><span class="dot"></span>${D.prospective?'Practice · '+evidence:`${D.historical?D.holdout?'Holdout replay':'LCS replay':'What-if draft'} <b>/</b> ${evidence}`} <b>/</b> ${D.prospective?'Ref. patch':'Patch'} ${D.patch}${D.first==='Cloud9'?'':' <b>/</b> C9 second'}</div>
    <h1>${button('cases',`Cloud9 <em>vs</em> ${D.scouts.S.team} ${icon('down',24)}`,'match plain')}</h1></div>
    <div class="actions">${games}${button('history',`${games?'':'Game '+D.games.length+' · '}${D.locked.length} locked`,'quiet')}${forecast}${button('pools',icon('settings')+' Edit pools')}${button('cases',icon('swap')+' Match','matchbtn')}</div></div>`
}
const scoutContext=()=>({M,D,R,button,icon,esc,routes,view,reply,answer,fixedMemo})
const matchDesk=matchStudy({api,show,close:()=>dialog.close(),render,save:downloadText,focusHeading,notify,active:()=>page()==='wave',context:()=>({...scoutContext(),date}),fail,
  partners:query=>partners.start('wave','Match study',query),
  open:async id=>{watch=null;seatHistory=[];await update({id},'lab')}})
const roleDesk=roleStudy({api,show,close:()=>dialog.close(),render,update,action,context:()=>({...scoutContext(),C,date,game:selected()})})
const comparison=assignmentDesk({api,show,close:()=>dialog.close(),render,context:()=>({...scoutContext(),C,date}),
  open:()=>{dialog.close();tab='archive';if(page()==='evidence')render();else location.hash='evidence'},
  practice:()=>{bookMemo=null;resetPlan();fixedMemo=null;location.hash='practice'},
  present:title=>dialog.open&&$('#dialogTitle')?.textContent===title,
  inspect:async id=>{
    watch=null;seatHistory=[];tab='archive'
    await update({id},'evidence')
    return D?.id===id&&R?.plans
  }
})
const reader=readDesk({api,active:()=>page()==='read',render,show,close:()=>dialog.close(),fail,save:downloadText,
  focus:selector=>focusHeading(main.querySelector(selector)),ctx:{button,icon,esc,date},working:()=>({config:C,data:D,history:seatHistory})})
const relay=relayDesk({api,active:()=>page()==='relay',render,show,close:()=>dialog.close(),save:downloadText,notify,ctx:{button,icon,esc,date,choices},focus:selector=>focusHeading(main.querySelector(selector))})
const decisive=decisiveDesk({api,active:()=>page()==='qiyana',render,show,close:()=>dialog.close(),save:downloadText,ctx:{button,icon,esc,date,choices},
  focus:selector=>focusHeading(main.querySelector(selector)),ocean:async()=>{await matchDesk.start();if(page()==='qiyana'){location.hash='wave';await matchDesk.act('wvOcean')}}})
const may=mayDesk({api,active:()=>page()==='may',render,show,close:()=>dialog.close(),save:downloadText,ctx:{button,icon,esc,date,choices}})
const traveller=travelDesk({api,active:()=>page()==='travel',render,show,close:()=>dialog.close(),fail,save:downloadText,
  focus:selector=>focusHeading(main.querySelector(selector)),ctx:{button,icon,esc,date},book:(situation,menu)=>prepared.start('sequential',situation,menu)})
const prepared=prepDesk({travel:()=>traveller.start(),api,active:()=>page()==='prep',render,show,close:()=>dialog.close(),fail,save:downloadText,
  rehearsal:(...args)=>matchDesk.rehearse(...args),banDesk:choice=>pivots.start(choice),focus:selector=>focusHeading(main.querySelector(selector)),ctx:{button,icon,esc,date,choices}})
const pivots=switchDesk({api,active:()=>page()==='switch',render,show,close:()=>dialog.close(),fail,
  partners:query=>partners.start('switch','Closing bans',query),practice:variant=>prepared.start(variant),
  focus:selector=>focusHeading(main.querySelector(selector)),ctx:{button,icon,esc,date,choices}})
const partners=partnerDesk({api,active:()=>page()==='partners',render,show,close:()=>dialog.close(),fail,
  focus:selector=>focusHeading(main.querySelector(selector)),ctx:{button,icon,esc,date,choices}})
const last=lastDesk({api,partners:query=>partners.start('last','Last pick',query),active:()=>page()==='last',render,show,close:()=>dialog.close(),fail,
  focus:selector=>focusHeading(main.querySelector(selector)),ctx:{button,icon,esc,date,choices}})
const pit=infernalDesk({api,active:()=>page()==='infernal',render,save:downloadText,show,close:()=>dialog.close(),
  focus:(selector,scroll)=>focusHeading(main.querySelector(selector),scroll),ctx:{button,icon,esc}})
const banReplay=returnDesk({api,show,close:()=>dialog.close(),render,save:downloadText,active:()=>page()==='returns',
  focus:(selector,scroll)=>focusHeading(main.querySelector(selector),scroll),ctx:{button,icon,esc,date}})
const movement=motionDesk({show,close:()=>dialog.close(),render,save:downloadText,active:()=>page()==='motion',
  focus:()=>focusHeading(main.querySelector('h1'),true),context:()=>({button,icon,esc,date})})
const bookDesk=playbook({api,active:()=>page()==='book',context:()=>({...scoutContext(),C,date,choices,customRoster}),render,show,
  close:()=>dialog.close(),commit:update,save:downloadText,focus:()=>focusHeading($('.bkPanel h2,.bkEmpty h2'),true)})
function rosterButton(){
  return button(D.defense?'pools':'roster',roleLabel(D)+(Object.keys(C.edits||{}).length?' · edited':''),'plain')
}
function opening(){
  return `<div class="opening"><div class="team"><strong>C9</strong>${firstSix('F').map(c=>pick(c,'F')).join('')}</div>
  <div class="team"><strong>${D.scouts.S.team}</strong>${firstSix('S').map(c=>pick(c,'S')).join('')}</div>
  ${rosterButton()} ${button('history','View bans '+icon('down',14),'plain')}</div>`
}
function planCaption(p,i){
  const d=view===i&&answer?answer:reply?.details[i],denied=d?.denied
  return `<button class="plan ${i?'side':'river'} ${denied?'denied':''} ${view===i?'chosen':''}" data-do="view" data-val="${i}" aria-pressed="${view===i}">
  <span class="planTitre"><span class="routeId">${signs[i]}</span>${i?'Top lane':'Lower river'}${d?`<span class="grade">${denied?'Denied':d.score+' / 5'}</span>`:''}</span>
    <span class="planname">${routes[i]}</span><span class="duo">${p.pair.join(' + ')}</span></button>`
}

function featured() {
  // Prioritize discriminating replies the opponent has actually used.
  const result=[]
  const ranked=R.scouting.rows.map(r=>R.responses.find(x=>x.name===r.champion))
  const add=r=>{if(r && !result.includes(r) && result.length<3)result.push(r)}
  for (const i of [0,1]) {
    const gaps = new Set(R.certificate[i].gaps.map(x=>x.name))
    const favors=ranked.filter(r=>r.details[i].score<r.details[1-i].score)
    add(favors.find(r=>r.count&&gaps.has(r.name))||favors.find(r=>r.count)||favors[0])
  }
  add(escapeRoute(R)?.r)
  add(ranked.find(x=>x.details[0].score===x.details[1].score))
  ranked.forEach(add)
  return result
}
function priorS4(r) {
  return r.available?`${r.count} / ${r.available} earlier S4 when open`:'No prior S4 opportunities'
}
function control(){
  const team=D.scouts.S.team
  if(reply){
    const worst=reply.details[view],d=answer||worst,p=R.plans[view]
    const tied=reply.details[0].score===reply.details[1].score
    return `<div class="eyebrow">${team} locked ${reply.name} · S4</div>
      <h2>${d.denied?'Line denied':tied&&!answer?'Both lines hold':routes[view]}</h2>
      <p>${d.denied?`${reply.name} was needed for this finish. ${reply.floor?'Choose the other route.':'Change the opening.'}`:
        `Lock <strong>${p.pair.join(' + ')}</strong>. ${answer?'Your last pick':'Worst-case last pick'} · ${button('answers',d.last+' '+icon('down',14),'textlink')} (${worst.answers} options).`}</p>
      ${button('scout',priorS4(reply)+' ↗','textlink prior',reply.name)}
      ${d.denied?'':`<div class="checks">${M.checks[p.mode].map((c,i)=>`<div class="${d.tests[i]?'yes':'no'}"><span>${d.tests[i]?'✓':'×'}</span>${c}</div>`).join('')}</div>`}
      ${escapeRoute(R,reply)?button('escape','One flex saves the tactic '+icon('arrow',15),'escapeBtn',reply.name):''}
      <div class="row">${button('retry',icon('reset',16)+' Try again')}${d.denied?button('attack','Break plan','primary'):button('practice','Plan scrim '+icon('arrow',16),'primary')}</div>
      ${!d.denied?button('lock','Play this draft in Series room '+icon('arrow',15),'textlink'):''}`
  }
  return `<div class="eyebrow"><span class="dot"></span> Turn 17 / 20 　·　 ${team}</div>
    <h2>What would<br> you <em>deny?</em></h2>
    <p>Take ${team}’s fourth pick. Cloud9 picks twice, then you get the last word.</p>
    <div class="replylist">${featured().map(r=>{
      const roles=M.roles.filter(role=>D.pools.S[role].includes(r.name))
      return button('choose',`${portrait(r.name)}<span class="replyname">${r.name}<small>${r.available?'Prior S4 · '+r.count+' / '+r.available:'No prior S4 window'}</small></span><span class="cue">${roles.length>1?'Flex':roles[0]}</span>${icon('arrow')}`,'reply',r.name)
    }).join('')}</div>
    <div class="row replylinks">${button('all',`All ${R.responses.length} modeled picks ${icon('arrow',15)}`,'textlink')}${button('blind','Blind test','blindBtn')}</div>`
}
function hinge(){
  if(!R?.plans || D.playerMinimum)return null
  const preferred=R.switches[0]>=R.switches[1]?0:1
  const pivot=R.responses.filter(r=>r.details[preferred].score<r.details[1-preferred].score)
  if(!pivot.length)return null
  return R.dependencies.filter(d=>firstSix('S').includes(d.champion)&&
    pivot.every(r=>d.replies.includes(r.name))&&d.replies.length<R.responses.length)
    .sort((a,b)=>(a.counts.forced||0)-(b.counts.forced||0)||a.replies.length-b.replies.length)[0]
}
function hingePopup(){
  const d=hinge(),force=d.counts.forced||0, possible=d.counts.possible||0
  const primary=R.switches[0]>=R.switches[1]?0:1
  const pivot=R.responses.filter(r=>r.details[primary].score<r.details[1-primary].score)
  const reference=D.scouts.S.team==='Team Liquid'&&d.champion==='Ryze'&&d.role==='Top'&&D.before==='2026-06-13'&&!C.patchOnly
  show('Challenge the flex',`<div class="eyebrow">Role assumption · ${D.scouts.S.team}</div>
    <h3>Would they play ${d.champion} ${d.role.toLowerCase()}?</h3>
    <p>The only replies that strictly favor route ${signs[1-primary]} are ${pivot.map(r=>r.name).join(', ')}. Every legal finish after ${pivot.length===1?'that pick':'those picks'} within these pools puts <strong>${d.champion} in ${d.role}</strong>. Removing that assignment eliminates ${d.replies.length} of ${R.responses.length} replies.</p>
    <p>${pivot.map(r=>r.name+' was S4 in '+r.count+' of '+r.available+' earlier games when open.').join(' ')}</p>
    <div class="facts"><div><strong>Earlier ${d.champion} games</strong><b>${d.records.length}</b><p>Of these, ${force} require ${d.role} and ${possible} allow it among multiple roles under our default lane assumptions. ${d.counts.unmapped||0} lack a complete assignment.</p></div></div>
    ${reference?`<p><strong>Independent check.</strong> The only ambiguous lineup was on 11 April. <a href="https://gol.gg/game/stats/76142/page-fullstats/" target="_blank" rel="noreferrer">The game record</a> puts Jayce top and Ryze mid. <a href="https://gol.gg/players/player-matchlist/4246/season-ALL/split-ALL/tournament-ALL/" target="_blank" rel="noreferrer">Quid’s match log</a> lists Ryze on all nine dates in this sample. No evidence here establishes a top-lane flex.</p>`:''}
    ${button('challenge','Remove '+d.champion+' '+d.role+' and re-solve','primary')}
    <p>${button('why','Test solo return timing','textlink')}</p>
    <h4>Earlier lineups · possible roles inferred</h4>
    ${d.records.map(x=>`<p>${x.at.slice(0,10)} · G${x.game} vs ${x.vs}<br><strong>${x.lanes.join(' / ')||'Unmapped'}</strong></p>`).join('')}
    <p>Role inference uses all injective assignments for each earlier five. A missing role is a reason to review tape. It does not rule out a new flex.</p>`)
}
function proofTitle(){
  const [a,b]=R.certificate, gaps=[a,b].filter(x=>x.gaps.length)
  const rare=[a,b].sort((x,y)=>x.gaps.length-y.gaps.length)[0].gaps
  if(gaps.length===2&&rare.length)return rare.reduce((x,y)=>x.target-x.best>=y.target-y.best?x:y).name+' changes the plan.'
  if(gaps.length===2)return 'One tactic leaves a gap.'
  const simpler=[a,b].find(x=>x.replacements.length===1)
  return simpler?'One finish covers every reply.':R.floor<R.same.value?'Prefer one map plan.':'One map plan can match this.'
}
function substitution(){
  const both=R.certificate.every(x=>x.gaps.length)
  show('Can one tactic do both jobs?',`<div class="eyebrow">Exact within the declared pools</div><h3>${proofTitle()}</h3>
  <p>With a single tactic and two pairs, ${R.same.pairs.map(p=>p.join(' + ')).join(' or ')} protect ${R.same.value} / 5 on ${R.same.mode==='river'?'river collapse':'side pressure'}. Preparing both tactics protects ${R.floor} / 5.</p>
  <p>${both?'Each single tactic drops at least one reply below the two-route score, even with unlimited champion swaps.':'A single tactic can match or exceed every displayed reply score if you rehearse the replacements below.'} The worst-case floor alone can hide these differences.</p>
  ${R.certificate.map((cert,i)=>`<div class="block"><h4>${routes[i]} only</h4>${cert.gaps.length?`
    <p>Even the best ${routes[i].toLowerCase()} finish falls short on ${cert.gaps.length} of ${R.responses.length} fourth picks. The columns show the best single-tactic score and the fork score.</p>
    <div class="caseList">${cert.gaps.map(g=>button('choose',`<strong>${g.name}</strong><span>${g.best} → ${g.target} / 5</span><span>Test →</span>`,'',g.name)).join('')}</div>`:
    `<p>Smallest matching set · ${cert.replacements.length} finish${cert.replacements.length===1?'':'es'}</p>${cert.replacements.map(p=>`<p><strong>${p.join(' + ')}</strong></p>`).join('')}`}</div>`).join('')}
  ${escapeRoute(R)?button('escape','Why '+escapeRoute(R).r.name+' has a substitute →','primary',escapeRoute(R).r.name):''}
  <h4>What the proof covers</h4><p>Each score includes the worst legal final answer after seeing Cloud9’s pair. We give the challenger all modeled substitutions. Equal numbers count different tactical checks. They cannot establish equal match strength or execution cost.</p>
  <div class="row">${button('why','All baselines')}${button('sensitivity','Check pool depth')}${button('stress','Test kit tags')}</div>`)
}
function jobsLine(p){
  const pieces=[p.solo+' top']
  if(p.holder&&p.holder===p.mover)pieces.push(p.holder+' clears then rotates')
  else {pieces.push(p.holder?p.holder+' clears':'No clear credit');pieces.push(p.mover?p.mover+' rotates':'No fast rotation')}
  return pieces.join(' · ')
}
function timingStudy(){
  const p=R.plans[1]
  return `<div class="hinge"><div>${icon('swap',19)}<span>Who holds the wave?</span></div><p>${jobsLine(p)}. ${D.sequential?'Jobs can be staggered.':'Jobs overlap.'}</p>
  ${button('sequence', D.sequential?'Require separate players':'Test clear, then rotate '+icon('arrow',15),'textlink')}</div>`
}
function ribbon(){
  const counts=[R.switches[0],R.responses.length-R.switches[0]-R.switches[1],R.switches[1]]
  const sideOf=r=>Math.sign(r.details[1].score-r.details[0].score)+1
  const rows=[...R.responses].sort((x,y)=>sideOf(x)-sideOf(y))
  return `<section class="ribbon"><div class="eyebrow">All fourth picks</div><div class="strip">${rows.map(r=>`<button data-do="choose" data-val="${esc(r.name)}" class="tick t${sideOf(r)} ${reply?.name===r.name?'current':''}" aria-label="${esc(r.name)} · A ${r.details[0].score}, B ${r.details[1].score}"><span>${r.name}　${r.details[0].score} / ${r.details[1].score}</span></button>`).join('')}</div>
    <div class="stripeKey"><span>A · ${counts[0]}</span><span>Tie · ${counts[1]}</span><span>B · ${counts[2]}</span></div>
    ${button('substitution','Test substitutes '+icon('arrow',14),'textlink')}</section>`
}
function lastBanRead(){
  const result=D.lastBan
  if(!result)return 'Can the last Cloud9 ban protect a fixed pair?'
  const {bans,required:[weak]}=result
  if(!bans.length)return `No single last ban secures a fixed pair at ${R.floor}/5 in the tested pool.`
  const choice=bans.length<=2?bans.join(' or '):bans.length+' bans'
  const text=weak?` Each needs ${weak.player||'the starter'} on ${weak.champion} ${weak.role.toLowerCase()} (${weak.count} prior ${weak.count===1?'start':'starts'}).`:''
  return `${choice} ${bans.length>2?'allow':'allows'} a fixed pair at ${R.floor}/5.${text}`
}
function firstRead(){
  return `<button type="button" class="plain firstRead" data-do="why">
    <span>Minimum checks</span>
    <span>Fixed <b>${R.bestFixed.value}/5</b></span><span>One tactic <b>${R.same.value}/5</b></span>
    <span>Two tactics <b>${R.floor}/5</b></span>${icon('arrow',13)}</button>`
}
function verdict() {
  const distinct=R.certificate.every(c=>c.gaps.length)
  const equal=R.floor===R.same.value
  const headline=equal&&distinct?'Two tactics tie one at '+R.floor+'/5.':proofTitle()
  return `<section class="verdict"><div><div class="eyebrow">Model · worst case</div>
    <h3>${headline}</h3>
    <p>${R.search.pairs.toLocaleString('en-US')} route pairs tested · ${R.search.replies} replies · scores count tactical checks.${D.opponentMinimum!==D.minimum?' Pick minimum '+D.minimum+' / '+D.opponentMinimum+'.':''}</p></div>
    <div class="scores">${[['Best fixed<br>finish',R.bestFixed.value],['One tactic<br>two pairs',R.same.value],['Two tactics<br>two pairs',R.floor]].map(([label,n])=>`<div><span>${label}</span><b>${n}<small>/5</small></b></div>`).join('')}</div>
    <div class="row">${button('substitution','See proof')}${button('attack',icon('target')+' Break plan')}${button('book','Second ban phase '+icon('back',15),'primary')}</div></section>`
}
function lab(ctx) {
  if(D.defense)return defenseRoom(ctx,opening(),replySort)
  if(!R&&match().length>16)return `<section class="empty">
    <div class="eyebrow">Draft lab · ${match().length} of 20 actions</div>
    <h2>Revisit the decision.</h2><p>Open the first 16 actions to evaluate all fourth picks, or keep working in Series room.</p>
    <div class="row">${button('rewind','Rewind to turn 17','primary')}${D.first==='Cloud9'?button('book','Rehearse bans'):''}${button('series','Series room')}${button('reset','Restore example')}</div></section>`
  if(D.visible)return roleDesk.room(ctx)
  if(!R||R.reason)return `<section class="empty"><div class="eyebrow">Draft lab</div><h2>${!R?'Finish the opening':'No supported fork'}</h2><p>${R?.reason||'Use the first 16 actions in Series room. Either team can draft first.'}</p><div class="row">${button('series','Series room','primary')}${D.first==='Cloud9'&&match().length>=12?button('book','Rehearse bans'):''}${button('pools','Edit assumptions')}${D.playerMinimum&&R&&D.first==='Cloud9'?button('catalog','Try catalog roles'):''}${D.historical?button('reveal','Reveal actual finish'):''}${button('reset','Restore example')}</div></section>`
  if(blind)return `<section class="board">${opening().replace(rosterButton(),'')}
    <div class="blind">${button('blind','Exit blind test','quiet')}<div class="eyebrow">Public information only · Turn 17</div>
    <h2>What do you take away?</h2>
    <p>Lock one pick for ${D.scouts.S.team}. Cloud9 has two picks left. You close the draft. The plans stay hidden until you choose.</p>
    <p>${R.responses.length} choices within the current player pools. ${D.locked.length} shared locks.</p>
    <p>Current bans · ${match().filter((c,i)=>!M.picks.includes(i)).join(' · ')}</p>
    <div class="blindgrid">${[...R.responses].sort((a,b)=>a.name.localeCompare(b.name)).map(r=>button('choose',r.name,'',r.name)).join('')}</div></div></section>`
  const p=R.plans[view]
  const status=p?view===0?'Enter together. Hold the choke for the second engage.':jobsLine(p):firstRead()
  return `<section class="plateWrap">
    <div class="atlasPage ${mapLayer?'plane':''}">
      <div class="plate">
       ${atlas(view,D.side,R.plans,mapLayer)}
       <div class="routeLabels">${R.plans.map(planCaption).join('')}</div>
       <div class="switchMap" role="group" aria-label="Map view">${[['Relief',0],['Overhead',2],['Riot map',1]].map(([label,i])=>`<button class="plain" data-do="map" data-val="${i}" aria-pressed="${mapLayer===i}">${label}</button>`).join('')}</div>
       <div class="plateTitle"><i>Fig. 01</i> Summoner’s Rift</div>
      </div>
      <div class="plateNote"><span>${['Terrain model','Data Dragon · Map 11','Terrain model'][mapLayer]}　 /　Illustrative routes</span> ${p?'<span>'+status+'</span>':status}</div>
    </div>
    <aside class="controls" aria-live="polite">${control()}</aside>
  </section>
  <div class="draftLinks">${button('book',icon('back',16)+' Rewind bans','plain toBook')}${button('rpGo','Compare earlier lineups '+icon('arrow',14),'plain',view??0)}${button('history','View all bans '+icon('down',14),'plain')} ${rosterButton()} ${button('why','Read the model '+icon('book',16),'plain')}</div>
  ${verdict()}${ribbon()}<div class="hinge bkShortcut"><div>${icon('book',19)}<span>Ban window</span></div><p>${lastBanRead()}</p>${button('cut','Test last ban '+icon('arrow',15),'textlink')}</div>${timingStudy()}${resourceLink()}
  ${escapeRoute(R)?`<div class="hinge rescueBanner"><div>${icon('target',19)}<span>Hidden role</span></div><p>${escapeRoute(R).r.name} leaves a substitute if ${escapeRoute(R).champion} can move to ${escapeRoute(R).role.toLowerCase()}.</p>${button('escape','Check the precedent '+icon('arrow',15),'textlink',escapeRoute(R).r.name)}</div>`:''}
  ${D.rejoin?`<div class="hinge"><p>Optimistic timing · the solo laner rejoins before contact.</p>${button('timing','Restore conservative timing','textlink')}</div>`:''}
  ${hinge()?`<div class="hinge"><div>${icon('target',21)}<span>Check the assumption</span></div><p>The pivot depends on <strong>${hinge().champion} ${hinge().role.toLowerCase()}</strong>. Inspect the earlier lineups before spending a scrim.</p>${button('hinge','Test this flex '+icon('arrow',15),'textlink')}</div>`:''}
  <section class="below"><div><div class="eyebrow">Exposure · Before ${date(D.before)}</div><h2>What have they never had to defend against?</h2>
  <p>The large counts show how often ${D.scouts.S.team} faced each exact closing pair when both were open. The model asks a different question. Could earlier lineups do the same jobs?</p>
  ${button('rpGo','Compare the jobs '+icon('arrow'),'textlink',view??0)}</div><div>${R.unseen.map((u,i)=>`<button class="statline plain" data-do="exposure" data-val="${i}"><span class="tag ${i?'side':'river'}">${signs[i]}</span><strong>${R.plans[i].pair.join(' + ')}<small class="rpCaption">${D.repertoire?.routes[i].evaluable?'Modeled · '+D.repertoire.routes[i].matching+' of '+D.repertoire.routes[i].available+' earlier fives cover these jobs':'No job comparison'}</small></strong><b>${u.eligible?u.faced+' / '+u.eligible:'No cases'}<small class="rpObserved">Observed</small></b>${icon('arrow',14)}</button>`).join('')}
  ${D.historical?button('reveal','Reveal the actual finish '+icon('arrow'),'textlink'):''}</div></section>`
}
function render(){
  if(!D)return
  const restore=restoreFocus(main)
  buildRoom()
  restore()
}
function buildRoom(){
  const key=page()
  document.body.dataset.room=key
  document.body.classList.toggle('atRift',!!(key==='lab'&&(R?.plans||D.visible)&&!D.defense&&!blind))
  document.querySelectorAll('nav a').forEach(a=>a.getAttribute('href')==='#'+(['read','last','partners','switch','prep','travel','may','qiyana'].includes(key)?'wave':['returns','infernal'].includes(key)?'forecast':key==='film'?'motion':key==='book'?'lab':key)?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'))
  document.title='MĒTIS · '+(key==='relay'?'The missing ban':key==='qiyana'?'The fourth pick':key==='may'?'Who bans Gnar?':key==='read'?'The last word':key==='travel'?'Whose Gwen?':key==='prep'?'Before the bans':key==='switch'?'Ban him. Keep him.':key==='partners'?'Draft partners':key==='last'?'The fourth partner':key==='infernal'?'The second life of Vi':key==='returns'?'A ban comes back':key==='film'?'Film room':key==='book'?'Second bans':$('nav [aria-current]').textContent)
  const ctx={D,C,R,M,view,reply,answer,button,icon,esc,choices,match:match(),routes,tab,budget,drillPriority,date,seatHistory,repertoire:comparison.state(),assignment:comparison.trial(),report,transfer,horizon,draftQuery,privateReport,customRoster,fixedMemo,unseal,audit,defenseAudit,rolePage,flexReveal,flexStudy,tactics}
  if(key==='wave'){
    main.innerHTML=matchDesk.view()
    return
  }
  if(key==='relay'){
    main.innerHTML=relay.view()
    return
  }
  if(key==='qiyana'){
    main.innerHTML=decisive.view()
    return
  }
  if(key==='may'){
    main.innerHTML=may.view()
    return
  }
  if(key==='read'){
    main.innerHTML=reader.view()
    return
  }
  if(key==='travel'){
    main.innerHTML=traveller.view()
    return
  }
  if(key==='prep'){
    main.innerHTML=prepared.view()
    return
  }
  if(key==='switch'){
    main.innerHTML=pivots.view()
    return
  }
  if(key==='partners'){
    main.innerHTML=partners.view()
    return
  }
  if(key==='last'){
    main.innerHTML=last.view()
    return
  }
  if(key==='infernal'){
    main.innerHTML=pit.view()
    return
  }
  if(key==='returns'){
    main.innerHTML=banReplay.view()
    return
  }
  if(key==='motion'){
    main.innerHTML=movement.room({...ctx,date})
    return
  }
  if(key==='book'){
    main.innerHTML=bookDesk.room({...ctx,date})
    return
  }
  if(key==='film'){
    if(!film.data)openFilm().catch(fail)
    main.innerHTML=filmRoom(ctx,film)+`<footer><span>MĒTIS　/　Film room</span>${film.data?button('filmSources','Notes & timestamps ↗','plain'):''}</footer>`
    return
  }
  if(key==='forecast'){
    if(!study.slate)startStudy().catch(fail)
    main.innerHTML=forecastRoom(ctx,study)+`<footer><span>MĒTIS　/　Scouting</span>${button('about','Sources & assumptions ↗','plain')}</footer>`
    return
  }
  if(key==='practice'&&bookMemo){
    main.innerHTML=mast()+bookPractice(ctx,bookMemo.data,bookMemo.budget)+
       `<footer><span>MĒTIS　 /　 Second bans</span>${button('about','Sources & assumptions　↗','plain')}</footer>`
    return
  }
  const projected=carried&&carried.games===JSON.stringify(D.games)
  const provenance=[C.copiedFrom?'Copied from the '+esc(C.copiedFrom)+' matchup, including any series locks.':'',C.orderTest?'Draft actions have been reassigned to the other team.':''].filter(Boolean).join(' ')
  const copied=provenance?`<div class="projection">What-if · ${provenance}</div>`:''
  main.innerHTML=mast()+copied+(key==='lab'?roleDesk.banner(ctx):'')+(['lab','series'].includes(key)?approvalBanner(ctx,watch,key==='lab'&&!!D.visible):'')+(projected?`<div class="projection">Hypothetical next game · ${carried.note} ${button('returnCarry','Return to the prior decision','textlink')}</div>`:'')+({lab,series:seriesRoom,evidence:evidenceRoom,practice:D.defense?defensePractice:practiceRoom}[key])(ctx)+(key==='practice'?(D.defense?defenseSheet(ctx):coachSheet(ctx)):'')+
    `<footer><span>MĒTIS　 / 　Pre-match research</span>${button('about','Sources & assumptions　↗','plain')}</footer>`
}
function historyTable(actions){
  return `<div class="timeline">${Array.from({length:20},(_,i)=>`<div class="${i===actions.length?'now':''} ${M.picks.includes(i)?'':'ban'}"><small>${String(i+1).padStart(2,'0')}</small><span>${actor(M.seats[i])} · ${M.picks.includes(i)?'pick':'ban'}</span><strong>${actions[i]||'—'}</strong></div>`).join('')}</div>`
}
function why() {
  const b=R.bestFixed
  show('The cost of committing',`<p>Hold the first 16 turns fixed. For each legal fourth pick inside the role pools, score both finishes against their toughest remaining counterpick. A denied finish earns zero. Scores count five project-defined checks per route. They do not predict wins.</p>
    <div class="facts">${[
      ['Best single plan',b.value,b.pair.join(' + ')+' · '+(b.mode==='river'?routes[0]:routes[1])],
      ['Fixed A or B',R.fixed,'Commit to one displayed route before turn 17.'],
      ['Hidden random mix',R.mixed.value,Math.round(R.mixed.river*100)+'% A, rest B. They know the mix, not the draw.'],
      ['One tactic, two pairs',R.same.value,(R.same.mode==='river'?routes[0]:routes[1])+' · '+R.same.pairs.map(p=>p.join(' + ')).join(' / ')],
      ['One tactic, unlimited pairs',Math.max(R.tactics.river,R.tactics.side),'Pick one map plan now, choose any eligible pair later. River '+R.tactics.river+', side '+R.tactics.side+'.'],
      ['Role flexibility',R.flex.value,R.flex.pairs.map(x=>x.join(' + ')).join(' / ')+' · most assignments, then prior picks.'],
      ['Wait until S4',R.floor,'The better route after seeing turn 17.']
    ].map(([l,v,n])=>`<div><strong>${l}</strong><b>${v} / 5</b><p>${n}</p></div>`).join('')}</div>
    <h3>When does it matter?</h3><p>A is strictly better for ${R.switches[0]} replies. B is better for ${R.switches[1]}. They tie on ${R.responses.length-R.switches[0]-R.switches[1]} of ${R.responses.length}. A tie need not imply equal execution difficulty. Opening role icons show catalog defaults or a flex symbol.</p>
    <div class="row">${R.bestFixed.value?button('practiceFixed','Rehearse '+R.bestFixed.pair.join(' + '),'primary'):''}${button('belief','Test a read')}${button('sensitivity','Vary pool depth')}${button('stress','Challenge kit tags')}${button('roster','Check roles')}</div>
    <div class="researchLink">${button('tacticStudy','River checks missed their first-dragon target. See the test →','textlink')}</div>
    <h3>Where is the solo laner?</h3><p>${D.rejoin?'Optimistic. Credit the solo laner’s disengage after a timely return.':'Conservative. Only the four near river can disengage. The solo laner cannot clear their wave for them.'} This toggle changes the reset test only. It assumes the side wave was already pushed.</p>
    ${button('timing',D.rejoin?'Keep solo laner away':'Assume an on-time return')}
    <h3>Wave timing</h3><p>${D.sequential?'A player can clear first and then rotate.':'Require separate players to hold mid and rotate.'} The solo laner cannot take either job.</p>${button('sequence','Change timing and compare')}
    <h3>Scoring assumptions</h3><p>These are hand-coded kit tags. They ignore patch balance, gold and execution. A tag earns credit once per champion. A missing tag means no credit, not an inability to perform the job. A solo laner cannot also clear waves for the group of four.</p>
    <p>River checks require two starters, one area threat, two frontliners, more starters than resets, and more divers than enemy frontliners. Side checks require a pressure solo, clear, fast movement, at least as many available resets as enemy starts, and no tagged enemy side duelist.</p>
    ${R.plans.map((p,i)=>`<h4>${routes[i]} · ${p.pair.join(' + ')}</h4><p>${Object.entries(p.mapping).map(([r,c])=>r+' · '+c).join(' / ')}</p>
    <ol>${M.checks[p.mode].map(n=>'<li>'+n+'</li>').join('')}</ol>`).join('')}
    ${button('pools','Edit roles and kit tags')}`)
}
function roster(){
  show('Role evidence',rosterReport(scoutContext()),true)
}
function pools(){
  const scout=D.scouts[poolSeat], role=poolRole
  const active=D.pools[poolSeat][role], fixed=firstSix(poolSeat)
  const released=M.champions.filter(c=>!D.unreleased.includes(c))
  const names=released.filter(c=>c.toLowerCase().includes(poolFilter.toLowerCase())).sort((a,b)=>Number(active.includes(b))-Number(active.includes(a))||(scout.counts[b]||0)-(scout.counts[a]||0))
  show('Edit assumptions',`<div class="row tabs">${['F','S'].map(s=>button('poolSeat',D.scouts[s].team,poolSeat===s?'active':'',s)).join('')}</div>
    <p>${scout.games.length} earlier games in ${new Set(scout.games.map(g=>g.series)).size} series. ${D.playerMinimum?'Use earlier player assignments in each role. Opening picks must qualify for a role but skip the team minimum.':'The catalog includes plausible lanes without an earlier player record. Opening picks skip the team minimum.'} Explicit edits override the filters.</p>
    <div class="fields"><label>Before UTC<input id="before" type="date" max="${D.maximum}" min="2000-01-01" value="${D.before}"></label><label>Team minimum<select id="minimum">${choices([1,2,3,4,5],D.minimum)}</select></label><label>Patch filter<select id="patch"><option>All earlier</option><option ${C.patchOnly?'selected':''}>${D.patch} only</option></select></label></div>
    <div class="fields"><label>Opponent team minimum<select id="opponentMinimum">${[0,1,2,3,4,5].map(n=>`<option value="${n}" ${n===(C.opponentMinimum||0)?'selected':''}>${n||'Same as Cloud9'}</option>`).join('')}</select></label><label>Allowed assignments · both teams<select id="playerMinimum">${[0,1,2,3].map(n=>`<option value="${n}" ${D.playerMinimum===n?'selected':''}>${n?'At least '+n+' player game'+(n===1?'':'s')+' in role':'Catalog · include unobserved roles'}</option>`).join('')}</select></label>
    ${scout.choices[role].length?`<label>${role} · prior roster<select id="starter">${choices(scout.choices[role],scout.lineup[role])}</select></label>`:''}</div>
    ${D.playerMinimum?'':`<label><input type="checkbox" id="roleRule" ${C.roleRule?'checked':''}> Require an earlier lineup that forces each role under the catalog. Manual approvals override.</label>`}
    <h3 class="subhead">Role pool · ${active.length} allowed</h3>
    <div class="row tabs">${M.roles.map((r,i)=>button('role',esc(customRoster[i]===r||poolSeat==='S'?r:customRoster[i]+' · '+r),role===r?'active':'',r)).join('')}</div>
    ${poolSeat==='F'?`<label>Optional name on practice brief · ${role}<input maxlength="24" id="player" value="${esc(customRoster[M.roles.indexOf(role)])}"></label>`:''}
    <label>Find a champion<input type="search" id="filter" value="${esc(poolFilter)}" placeholder="Search all ${released.length} champions"></label>
    <p class="mininote">Numbers show earlier games by ${scout.lineup[role]||'the player'} in this role / all team picks. An asterisk marks an opening pick.</p>
    <div class="poolgrid">${names.map(c=>`<label><input type="checkbox" data-champ="${c}" ${active.includes(c)?'checked':''}><span>${c}</span><small>${fixed.includes(c)?'* ':''}${scout.played[role][c]||0}/${scout.counts[c]||0}</small></label>`).join('')}</div>
    <h3 class="subhead">Champion mechanics · both teams</h3>
    <select id="traitName" aria-label="Champion mechanics">${choices(released,traitName)}</select>
    <div class="taglist">${['start','zone','anchor','side','move','clear','reset','reach'].map(t=>`<label><input type="checkbox" data-tag="${t}" ${D.tags[traitName].includes(t)?'checked':''}>${t}</label>`).join('')}</div>
    <p>Changes recompute immediately. Approving a champion for one role leaves its other roles untouched.</p>
    <div class="sticky row">${button('close','Done','primary')}${button('resetPools','Reset assumptions')}<span>${R?.plans?R.floor+' / 5 floor':D.defense?D.defense.recommended?'Defense available':'No supported defense':R?.reason?'No fork':''}</span></div>`,true)
}
function chooseCases(){
  const choicesBySeat=caseSeat==='F'?M.cases:M.defenseCases
  const count=choicesBySeat.filter(g=>supported.includes(g.id)).length
  show('Choose a match',`<div class="row matchSetup"><label>Prepare against<select id="opponent">${choices(M.teams,D.scouts.S.team)}</select></label>
    ${button('prepare','Start fresh','primary',D.scouts.S.team)}
    ${D.games.length>1||match().length?button('reuseDraft','Copy this draft','',D.scouts.S.team):''}</div>
    <p class="mininote">A fresh series clears all picks, bans and edits. Evidence runs through ${date(M.lastStart)}.${D.games.length>1||match().length?' Copy keeps the current '+D.locked.length+' locks, '+match().length+' actions and cutoff for a what-if.':''}</p>
    <h3>Or replay through turn 16</h3>
    <p class="mininote">Opening a replay resets the draft and pool edits.</p>
    <div class="row tabs">${button('caseSeat','C9 first · '+M.cases.length,caseSeat==='F'?'active':'','F')}${button('caseSeat','C9 second · '+M.defenseCases.length,caseSeat==='S'?'active':'','S')}</div>
    <div class="vsExamples">${button('vsInspect',portrait('Ornn')+' Study the Ornn flex →','plain',209)}${button('vsInspect',portrait('Aurora')+' Try Aurora →','plain',92)}
    ${button('forecast','September holdout →','textlink')}</div>
    <div class="caseKey">${button('supportedOnly',supportedOnly?'Show all replays':'Show '+count+' supported','textlink')}<span><i></i>Default pools support ${caseSeat==='F'?'two plans':'a defense'}</span></div>
    <div class="caseList">${choicesBySeat.filter(g=>!supportedOnly||supported.includes(g.id)).map(g=>button('case',`<span>${date(g.at)}</span><strong>${g.opponent}${supported.includes(g.id)?'<i class="supported" role="img" aria-label="supported"></i>':''}</strong><span>G${g.game} · ${g.patch}</span>`,g.id===D.id&&D.historical?'active':'',g.id)).join('')}</div>`)
  const copy=dialog.querySelector('[data-do=reuseDraft]')
  if(copy)copy.disabled=true
}
function replyTable(){
  show('All fourth picks',`<p>Earlier S4 picks / games where the champion was open, regardless of lane. The last columns show worst-case checks after last pick. A dash means denied. Try a reply or review the scouting order.</p><div class="row">${button('scout','Scouting order →','textlink',R.scouting.rows[0].champion)}${button('belief','Test a read →','textlink')}</div>
    <div class="replytable"><div><span>Opponent</span><span>Prior S4</span><span>A</span><span>B</span></div>
    ${R.responses.map(r=>button('choose',`<strong>${r.name}</strong><span>${r.count} / ${r.available}</span>${r.details.map(d=>'<span>'+(d.denied?'—':d.score)+'</span>').join('')}`,'plain',r.name)).join('')}</div>`)
}
function attack() {
  const a=R.attack
  show('Break the plan',a?`<div class="eyebrow">Counterfactual · minimum targeted ban edits</div>
    <h3>${a.changes.length===0?'A single pick stops both.':a.changes.length===1?'One ban changes everything.':'Two ban edits stop both.'}</h3>
    <p>${a.changes.map(c=>`At turn ${c.turn}, ban <strong>${c.new}</strong> instead of ${c.old}.`).join(' ')} Take <strong>${a.fourth}</strong> at turn 17. Both exact finishes disappear. Cloud9 can still draft ${a.backup.join(' + ')}.</p>
    <p>We test zero, one and two targeted substitutions from the four closing champions into the opponent’s second-phase bans, keeping every other earlier action fixed. The replay proves legality within these pools. It does not predict their choices.</p>
    ${button('repair','Re-solve from this attack '+icon('arrow'),'primary')}
    <h4>Legal counterexample · all 20 actions</h4>${historyTable(a.witness)}`:'<p>No complete denial witness within two opposing ban edits and a legal fourth pick. This does not rule out different openings or in-game counters.</p>')
}
async function loadCarry(seat='F',scope='all',start='S'){
  const ticket=++carryRequest, token=revision
  const startTop=dialog.open?dialog.scrollTop:0
  if(!dialog.open)show('Next game','<p>Checking both draft orders…</p>',true)
  const both=await Promise.all(['F','S'].map(key=>api('continuity',{...C,targetSeat:seat,scope,attackerFirst:key!==seat})))
  if(ticket!==carryRequest||token!==revision||!dialog.open)return
  carryState={F:both[0],S:both[1]}
  carryStart=start;carryIndex=0;presentCarry(startTop)
}
function presentCarry(scroll=0){
  show('Next game',carryRoom(scoutContext(),carryState,carryStart,carryIndex),true)
  dialog.scrollTop=scroll
}
function downloadText(name,content){
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([content],{type:'text/plain'}))
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
// An approval is a reversible model edit. The snapshot can only be restored
// while it still describes this exact draft, never across later draft changes.
let trialSeat=null
async function roleAction(key,value){
  const [bench,pos]=String(value||'').split('-'),g=D.gap[bench]
  const current=()=>trialSeat?.after===C && trialSeat.bench===bench
  const panel=(index=0)=>show('Role assignments',seatReview({D,C,M,button,icon,esc},bench,index,current()),true)
  if(key==='rgHistory'){
    const champion=g?.picks[Number(pos)]
    const i=champion?match().indexOf(champion):match().length
    const phase=i<6?0:i<12?1:i<16?2:3
    const searched=draftQuery&&M.champions.find(c=>championQuery(c)===draftQuery)
    const seed={champion:champion||searched||undefined,bench:g?bench:'S',phase,game:D.games.length}
    if(!seed.champion)seed.open=M.champions.filter(name=>!D.locked.includes(name)&&!match().includes(name)&&!D.unreleased.includes(name))
    return openOpportunity({api,show,dialog,esc,config:C,D,M,seed})
  }
  if(!g?.picks.length)return
  if(key==='rgOpen')return panel()
  if(key==='rgShift')return panel(Number(pos))
  if(key==='rgEdit'){
    poolSeat=bench
    poolRole=g.slots[0]||g.roles[g.picks[0]]?.[0]||'Top'
    return action('pools')
  }
  if(key==='rgApply'){
    const before=structuredClone(C),next=structuredClone(C)
    next.edits??={}
    next.edits[bench]??={}
    for(const edge of g.repairs[Number(pos)]){
      next.edits[bench][edge.role]??={}
      next.edits[bench][edge.role][edge.champion]=true
    }
    await update(next,null,true)
    if(C!==next||page()!=='series')return
    trialSeat={before,after:next,bench}
    if(dialog.open)panel()
  }
  if(key==='rgUndo'&&current()){
    const before=trialSeat.before
    await update(before,null,true)
    if(C===before&&page()==='series'&&dialog.open)panel()
  }
}
async function action(key,value) {
  if(key==='close'){dialog.close();return}
  if(busy)return
  if(key.startsWith('run')&&page()==='practice')return runAction(key,value,{show,dialog,render,focusHeading})
  if(/^fc[A-Z]/.test(key)&&['series','read'].includes(page()))return reader.act(key,value)
  if(/^rl[A-Z]/.test(key)&&page()==='relay')return relay.act(key,value)
  if(/^qe[A-Z]/.test(key)&&page()==='qiyana')return decisive.act(key,value)
  if(/^mb[A-Z]/.test(key)&&page()==='may')return may.act(key,value)
  if(/^tr[A-Z]/.test(key)&&page()==='travel')return traveller.act(key,value)
  if(/^pb[A-Z]/.test(key)&&page()==='prep')return prepared.act(key,value)
  if(/^sw[A-Z]/.test(key)&&page()==='switch')return pivots.act(key,value)
  if(/^rg[A-Z]/.test(key)&&page()==='series')return roleAction(key,value)
  if(key==='workPartners')return partners.start('series','Series room',{config:C})
  if(/^pt[A-Z]/.test(key)&&page()==='partners')return partners.act(key,value)
  if(/^lp[A-Z]/.test(key)&&page()==='last')return last.act(key,value)
  if(/^in[A-Z]/.test(key)&&page()==='infernal')return pit.act(key,value)
  if(/^rt[A-Z]/.test(key))return banReplay.act(key,value)
  if(/^wv[A-Z]/.test(key))return matchDesk.act(key,value)
  if(/^vs[A-Z]/.test(key))return roleDesk.act(key,value)
  if(key.startsWith('rp'))return comparison.action(key,value)
  if(key.startsWith('mt'))return movement.action(key,value)
  if(/^ex[A-Z]/.test(key))return bookDesk.exchange(key,value)
  if(key==='bkSend'){dialog.close();location.hash='practice';return}
  if(key==='reviewGap'&&bookMemo){
    location.hash='book'
    return bookDesk.action('bkGap','')
  }
  if(key==='useDraft'){bookMemo=null;resetPlan();render();focusHeading(main.querySelector('h2'),true);return}
  if(key.startsWith('bk'))return bookDesk.action(key,value)
  switch(key){
    case 'book':dialog.close();location.hash='book';break
    case 'motion':dialog.close();location.hash='motion';break
    case 'film':dialog.close();location.hash='film';break
    case 'filmReplay':{
      watch=null
      await action('case',film.replay.id)
      break
    }
    case 'resources':return resourceReport(value)
    case 'resourceCard':resourceCard=value;return resourceReport()
    case 'resourceMode':resourceMode=value;return resourceReport()
    case 'filmSources':show('Review the tape',filmSources(film));break
    case 'filmScene':film.scene=+value;film.choice=null;film.frame=0;render();break
    case 'filmReset':film.choice=null;film.frame=0;render();focusHeading($('.filmAct h2'),true);break
    case 'filmCall':film.choice=+value;film.frame=1;showFrame();break
    case 'filmFrame':film.frame=+value;showFrame();break
    case 'filmDrill':show('Rehearse your call',filmDrill({button},film),true);break
    case 'filmLog':case 'filmUndo':{
      const pos=dialog.scrollTop
      let issue=''
      try{
        if(key==='filmLog')recordTrial(film,$('#clipLosses').valueAsNumber,$('#clipResult').value,$('#clipOwner').value)
        else undoTrial(film)
      }catch(e){issue=esc(e.message)}
      if(issue){
        let field=dialog.querySelector('[role="alert"]')
        if(!field){
          field=document.createElement('p')
          field.className='failCue'
          field.setAttribute('role','alert')
          dialog.querySelector('.filmInputs').after(field)
        }
        field.textContent=issue
        break
      }
      show('Rehearse your call',filmDrill({button},film),true)
      dialog.scrollTop=pos
      $('#clipResult').focus({preventScroll:true})
      break
    }
    case 'filmSave':downloadText('metis-film-review.txt',filmText(film));break
    case 'nominee':study.index=+value;render();break
    case 'openReserve':{
      if(study.results)study.results=null
      else{
        const [results,ctrl,replication]=await Promise.all(['reserves.json','control.json','replication.json'].map(x=>fetch(x).then(r=>r.json())))
        if(study.slate.digest!==results.forecast_sha256||ctrl.forecast!==study.slate.digest)throw Error('Forecast version mismatch.')
        study.results=results;study.control=ctrl;study.replication=replication
      }
      render();break
    }
    case 'reserveSources':show('Scouting record',reserveSources(study));break
    case 'reserveMethods':show('Forecast protocol',reserveMethods(study),true);break
    case 'reserveControl':show('Test the baseline',reserveComparison(study),true);break
    case 'openFailure':{
      const x=study.results.headline_cases.false_alarm
      study.team=x.team;study.index=x.regional_rank-1
      render();window.scrollTo(0,0);break
    }
    case 'scoutGames':show('Replay the matchup',scoutGames(scoutContext(),study));break
    case 'scoutGame':{
      const card=study.slate.cards.find(t=>t.team===study.team)
      watch={team:study.team,index:study.index,pick:card.queue[study.index]}
      seatHistory=[];customRoster=[...M.roles]
      const empty=+value===-1
      await update(empty?{prospective:true,opponent:study.team==='Cloud9'?D.scouts.S.team:study.team}:{id:+value},empty?'series':'lab')
      break
    }
    case 'acknowledge':{
      const config=structuredClone(C);config.edits??={}
      for(const x of D.approvals){
        config.edits[x.seat]??={};config.edits[x.seat][x.role]??={}
        config.edits[x.seat][x.role][x.champion]=true
      }
      await update(config);break
    }
    case 'approveWatch':{
      const config=structuredClone(C)
      const x=watch.pick
      config.edits??={};config.edits[value]??={};config.edits[value][x.lane]??={}
      const allowed=D.pools[value][x.lane].includes(x.champion)
      config.edits[value][x.lane][x.champion]=!allowed
      const keep=D.defense?.selected
      await update(config)
      if(keep&&D.defense?.fourths.some(f=>f.name===keep))await action('defend',keep)
      break
    }
    case 'carry':await loadCarry();break
    case 'carryFirst':carryStart=value;carryIndex=0;presentCarry();break
    case 'carryTarget':await loadCarry(value,carryState[carryStart].scope,carryStart);break
    case 'carryScope':await loadCarry(carryState[carryStart].targetSeat,value,carryStart);break
    case 'carryProof':show('Minimum approvals',carryProof(scoutContext(),carryState[carryStart],+value),true);break
    case 'carryBack':presentCarry();break
    case 'carryDownload':downloadText('metis-next-game.txt',carryText(D,carryState,carryStart,carryIndex));break
    case 'carryPlay':{
      const r=carryState[carryStart]
      const [role,index]=value.split('|').map(Number)
      const w=value==='main'?{add:[],attack:r.attack}:r.rolesTested[role].witnesses[index]
      const a=w.attack
      const back={settings:structuredClone(C),seats:structuredClone(seatHistory),note:w.add.length?'Testing '+w.add.join(' and '):'Example bans and first selection'}
      const games=[...D.games.slice(0,-1),a.current,a.next]
      const config={...structuredClone(C),games,first:a.first}
      if(w.add.length){
        const roleName=r.rolesTested[role].role
        config.edits??={};config.edits[r.targetSeat]??={};config.edits[r.targetSeat][roleName]??={}
        for(const c of w.add)config.edits[r.targetSeat][roleName][c]=true
      }
      seatHistory.push({first:D.first,side:D.side})
      carried={...back,games:JSON.stringify(games)}
      await update(config,'series');break
    }
    case 'returnCarry':{
      const prev=carried;carried=null;seatHistory=prev.seats
      await update(prev.settings,'lab');break
    }
    case 'blind':blind=!blind;render();focusHeading($(blind?'.blind h2':'.controls h2'),true);break
    case 'map':mapLayer=+value;render();break
    case 'view':fixedMemo=null;answer=null;view=view===+value&&!reply?null:+value;render();break
    case 'choose':{
      fixedMemo=null;blind=false;answer=null;reply=R.responses.find(r=>r.name===value)
      const [a,b]=reply.details
      view=a.score===b.score?(view??0):a.score>b.score?0:1
      dialog.close()
      if(page()!=='lab')location.hash='lab'
      else {render();focusHeading($('.controls h2'),true)}
      break
    }
    case 'retry':answer=reply=view=null;render();$('.reply').focus({preventScroll:true});break
    case 'answers':{
      const d=reply.details[view]
      show('Last counterpick',`<div class="eyebrow">Turn 20 · ${D.scouts.S.team}</div><h3>Answer ${R.plans[view].pair.join(' + ')}</h3><p>Every listed pick completes all five roles. Choose one to change the matchup and the drill. The overall guarantee still uses the worst response.</p>
      <div class="caseList">${[...d.alternatives].sort((a,b)=>a.score-b.score).map(x=>button('answer',`<strong>${x.last}</strong><span>${Object.keys(x.enemy).find(r=>x.enemy[r]===x.last)}</span><span>${x.score} / 5</span>`,'',x.last)).join('')}</div>`)
      break
    }
    case 'answer':answer=reply.details[view].alternatives.find(x=>x.last===value);dialog.close();render();break
    case 'substitution':substitution();break
    case 'timing':await update({...C,rejoin:!D.rejoin});break
    case 'sequence':{
      const old=R, prev=structuredClone(C)
      const before=old.plans[1], dual=D.sequential
      const original=reply?.name
      pending=prev
      await update({...C,sequential:!dual},'lab')
      if(original&&R.responses?.find(r=>r.name===original))await action('choose',original)
      show('The rotation test',`<div class="eyebrow">What-if · Same opening and champion pools</div>
      <h3>${D.sequential?'Clear first, rotate second.':'Two jobs at once.'}</h3>
      <p>${D.sequential?'Assume the wave can be cleared before the rotation is needed. One champion may now perform both jobs.':'The timings collide. Assign the jobs to two distinct members of the four.'} Re-run the full search before comparing scores.</p>
      <div class="facts"><div><strong>Before · ${before.pair.join(' + ')}</strong><p>${jobsLine(before)}</p></div>
      ${R.plans?`<div><strong>After · ${R.plans[1].pair.join(' + ')}</strong><p>${jobsLine(R.plans[1])}</p></div><div>Best one-tactic menu<b>${old.same.value} → ${R.same.value} / 5</b></div><div>Two-tactic menu<b>${old.floor} → ${R.floor} / 5</b></div></div>
      <h4>${proofTitle()}</h4><p>Test the timing in a scrim. Record whether the wave dies before the first river contact, and whether the rotating player arrives before the enemy commits. Reject the shortcut on either miss.</p>`:R.reason}
      <div class="row">${button('close','Keep assumption','primary')}${button('undoEdit','Undo edit')}${button('practice','Plan scrim')}</div>`)
      break
    }
    case 'hinge':hingePopup();break
    case 'challenge':{
      const d=hinge(), prev=structuredClone(C), next=structuredClone(C), old=R
      next.edits??={};next.edits.S??={};next.edits.S[d.role]??={}
      next.edits.S[d.role][d.champion]=false
      pending=prev
      await update(next,'lab')
      show('After the role edit',`<h3>${d.champion} ${d.role.toLowerCase()} removed</h3>
      <p>${old.responses.length} → ${R.search.replies} legal fourth picks in the role pools.</p>
      ${R.plans?`<div class="facts"><div>Best exact finish <b>${old.bestFixed.value} → ${R.bestFixed.value} / 5</b></div><div>One map plan <b>${old.same.value} → ${R.same.value} / 5</b></div><div>Two map plans <b>${old.floor} → ${R.floor} / 5</b></div></div>
      <p>${R.bestFixed.value>=R.floor?'A single finish now matches or beats the fork. Try '+R.bestFixed.pair.join(' + ')+' first.':'The fork still outperforms a single fixed finish.'} This is a conditional stress test. Other flex roles could reintroduce the threat.</p>`:`<p>${R.reason}</p>`}
      ${button('close','Keep edit','primary')} ${button('undoEdit','Undo edit')}`)
      break
    }
    case 'undoEdit':await update(pending,'lab');break
    case 'why':why();break
    case 'tacticStudy':dialog.close();await roomAction('tab','tactics');location.hash='evidence';break
    case 'all':replyTable();break
    case 'attack':attack();break
    case 'repair':{
      const old=R, a=R.attack
      const games=[...D.games.slice(0,-1),a.witness.slice(0,16)]
      await update({...C,games},'lab')
      const next=R?.responses?.find(r=>r.name===a.fourth)
      if(next)await action('choose',next.name)
      show('After the ban change',`<p>${a.changes.map(c=>c.old+' → '+c.new).join(' · ')} · S4 ${a.fourth}</p><h4>Original finishes · denied</h4><p>${old.plans.map(p=>p.pair.join(' + ')).join(' / ')}</p><h4>Recomputed from turn 16</h4><p>${R?.plans?R.plans.map(p=>p.pair.join(' + ')).join(' / '):R?.reason}</p><p>${next?'Best remaining score against '+a.fourth+' is '+next.floor+' / 5.':'Recheck the opponent pool.'}</p>${button('close','Inspect result','primary')} ${button('restore','Restore replay')}`)
      break
    }
    case 'stress':{
      show('Remove one assumption','<p>Re-solving each one-tag removal across all finishes…</p>')
      const rows=await api('stress',C)
      if(dialog.open&&$('#dialogTitle').textContent==='Remove one assumption'){
        const lead=R.floor-R.same.value
        show('Remove one assumption',`<p>Remove each current kit tag from the six opening picks and both proposed pairs, one at a time. Re-optimize the entire search. ${rows.filter(r=>r.floor===null||r.floor-r.same<lead).length} of ${rows.length} weaken the two-plan advantage or remove the fork. This is a sensitivity check, not a probability.</p><p>Scores show one map plan → two. Select a row to apply the edit.</p><div class="caseList">${rows.sort((a,b)=>(a.floor-a.same)-(b.floor-b.same)).map(x=>button('dropTag',`<strong>${x.champion}</strong><span>− ${x.tag}</span><span>${x.floor===null?'No fork':x.same+' → '+x.floor}</span>`,'',x.champion+'|'+x.tag)).join('')}</div>`)
      }
      break
    }
    case 'dropTag':{
      const [champ,tag]=value.split('|')
      await update({...C,traits:{...C.traits,[champ]:D.tags[champ].filter(t=>t!==tag)}})
      notify('Removed '+champ+' · '+tag)
      break
    }
    case 'waves':show('Rotation notebook',wavePanel(scoutContext(),button),true);break
    case 'addRep':{
      const fields=Array.from({length:7},(_,i)=>$('#time'+i))
      try{
        if(fields.some(f=>!f.checkValidity()))throw Error('Enter all seven timestamps in seconds from 0 to 600, to the nearest tenth.')
        addRep(protocol(scoutContext()),fields.map(f=>f.valueAsNumber))
        render();await action('waves')
      }catch(e){$('#timingError').textContent=e.message}
      break
    }
    case 'removeRep':{
      removeRep(protocol(scoutContext()),+value)
      render();await action('waves');break
    }
    case 'exportReps':{
      const a=document.createElement('a')
      a.href=URL.createObjectURL(new Blob([exportLog(protocol(scoutContext()))],{type:'application/json'}))
      a.download='metis-wave.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);break
    }
    case 'importReps':$('#repFile').click();break
    case 'ability':{
      const [champion,tag]=value.split('|')
      const config={...C,target:cutReport.target,champion,tag}
      if(cutWide)config.opponentMinimum=1
      ability=await api('ability',config)
      if(dialog.open)show('Challenge a spell',abilitySheet({...scoutContext(),D:{...D,opponentMinimum:config.opponentMinimum||D.opponentMinimum},cutWide},ability),true)
      break
    }
    case 'abilityUse':case 'abilityRehearse':{
      const original=structuredClone(C)
      const config={...C,traits:{...C.traits,[ability.champion]:ability.after}}
      if(cutWide)config.opponentMinimum=1
      const memo={row:ability.alternate.row,current:cutReport.current,target:cutReport.target,original,
          spell:ability.champion,credit:ability.tag,available:!ability.before,test:ability}
      await update(config,'lab')
      if(key==='abilityRehearse'){fixedMemo=memo;location.hash='practice';render()}
      else notify('Changed '+ability.champion+' · '+ability.tag)
      break
    }
    case 'cut':{
      const token=revision
      show('One ban or two plans?','<p>Replaying the first 15 turns and testing every pool ban…</p>',true)
      const report=await api('intervention',{...C,target:R.floor})
      if(!dialog.open||token!==revision||$('#dialogTitle').textContent!=='One ban or two plans?')return
      cutReport=report;cutWide=false;cutBan=''
      show('One ban or two plans?',cutSheet(scoutContext(),cutReport,cutWide,cutBan),true)
      break
    }
    case 'cutDepth':cutWide=value==='wide';cutBan='';show('One ban or two plans?',cutSheet(scoutContext(),cutReport,cutWide,cutBan),true);break
    case 'cutPick':cutBan=value;show('One ban or two plans?',cutSheet(scoutContext(),cutReport,cutWide,cutBan),true);break
    case 'cutVeto':{
      const [role,champion]=value.split('|')
      const edit=structuredClone(C)
      if(cutWide)edit.opponentMinimum=1
      edit.edits??={};edit.edits.F??={};edit.edits.F[role]??={};edit.edits.F[role][champion]=false
      const before=(cutWide?cutReport.wider.solutions.length:cutReport.successes)
      const after=await api('intervention',{...edit,target:cutReport.target})
      if(!dialog.open)return
      show('Veto the role',`<div class="eyebrow">Cloud9 · ${champion} ${role.toLowerCase()} removed</div>
       <h3>${after.reason||(!after.successes?'No ban holds the line.':after.successes+' candidate bans remain.')}</h3>
       <p>${before} → ${after.reason?'unsupported':after.successes} bans protect a fixed finish at ${cutReport.target} checks. ${after.reason?'There is no modeled comparison with these pools.':'We changed this assignment only and reran the same ban search.'}</p>
       <div class="row">${button('cutDepth','Back to comparison','primary',cutWide?'wide':'base')}${button('keepVeto','Apply veto','',value)}</div>`)
      break
    }
    case 'keepVeto':{
      const [role,champion]=value.split('|')
      const edit=structuredClone(C)
      if(cutWide)edit.opponentMinimum=1
      edit.edits??={};edit.edits.F??={};edit.edits.F[role]??={};edit.edits.F[role][champion]=false
      await update(edit,'lab');break
    }
    case 'practiceFixed':{
      const original=structuredClone(C),token=revision
      const drill=await api('fixed-rehearsal',{...C,focusFourth:reply?.name})
      if(token!==revision)return
      resetPlan()
      fixedMemo={...drill,original,visible:roleDesk.approved(),probe:roleDesk.probe()}
      bookMemo=null
      dialog.close()
      location.hash='practice'
      break
    }
    case 'rehearseCut':case 'applyCut':{
      const row=(cutWide?cutReport.wider.solutions:cutReport.rows).find(r=>r.ban===value)
      const original=structuredClone(C)
      const memo={row,current:cutReport.current,target:cutReport.target,original}
      const games=structuredClone(D.games)
      games.at(-1)[15]=row.ban
      const config={...C,games};if(cutWide)config.opponentMinimum=1
      await update(config,'lab')
      if(key==='rehearseCut'){
        fixedMemo=memo;location.hash='practice';render()
      }else{
        pending=original
        show('After turn 16',`<h3>${row.ban} banned.</h3><p>Replaced ${memo.current} and reran the two-route search. The fixed ${row.pair.join(' + ')} finish protects ${row.value} / 5 with a team threshold of ${D.minimum} for Cloud9 and ${D.opponentMinimum} for ${D.scouts.S.team}. Individual replies may get worse.</p><div class="row">${button('close','View new search','primary')}${button('undoEdit','Restore prior ban')}</div>`)
      }
      break
    }
    case 'restoreCut':
      if(fixedMemo.visible){fixedMemo=null;resetPlan();location.hash='lab'}
      else await update(fixedMemo.original,'lab')
      break
    case 'clearMemo':fixedMemo=null;render();break
    case 'roster':roster();break
    case 'catalog':await update({...C,playerMinimum:0,roleRule:false});break
    case 'observations':show('Player record',observations(scoutContext(),value));break
    case 'escape':show('Test the substitute',escapePanel(scoutContext(),value),true);break
    case 'takeRescue':{
      const {r,rescue}=escapeRoute(R,R.responses.find(x=>x.name===value))
      await update({...C,games:[...D.games.slice(0,-1),[...match(),r.name,...rescue.pair,rescue.last]]},'series')
      break
    }
    case 'veto':{
      const {r,rescue,role,champion,i}=escapeRoute(R,R.responses.find(x=>x.name===value))
      pending=structuredClone(C)
      const edit=structuredClone(C)
      edit.edits??={};edit.edits.F??={};edit.edits.F[role]??={};edit.edits.F[role][champion]=false
      const old=R
      await update(edit,'lab')
      const current=R?.responses?.find(x=>x.name===r.name)
      if(current)await action('choose',r.name)
      const after=current?.details[i]
      const score=after?.bestInTactic??null
      show('Without the flex',`<div class="eyebrow">Only change · Cloud9 ${role}</div>
      <h3>${champion} ${role.toLowerCase()} removed.</h3>
      <p>${old.search.ourPairs} → ${R.search.ourPairs} legal Cloud9 pairs. ${after?'Against '+r.name+', even the best '+routes[i].toLowerCase()+' finish now covers '+score+' of five checks.':'The original comparison no longer has support.'}</p>
      ${after?`<div class="facts"><div>Best ${routes[i].toLowerCase()} vs ${r.name}<b>${rescue.score} → ${score} / 5</b></div><div>Best of the two selected routes<b>${r.floor} → ${current.floor} / 5</b></div></div><p>${score<current.floor?'The other tactic now beats every modeled replacement.':'Review the new finish before calling the pivot necessary.'} The full search was rerun with one approval removed.</p>`:`<p>${R.reason||'No response in the new pool.'}</p>`}
      <div class="row">${button('undoEdit','Restore approval','primary')}${button('close','Keep veto')}${button('practice','Plan scrim')}</div>`)
      break
    }
    case 'scout':show('Fourth-pick record',scoutPanel(scoutContext(),value));break
    case 'belief':show('Information cost',beliefPanel(scoutContext())); break
    case 'useMix':$('#share').value=Math.round(100*R.mixed.river);$('#leak').value=0;changeRead();break
    case 'rankReport':{
      show('Scouting validation','<p>Replaying the LCS holdout…</p>')
      const info=await api('rank-benchmark')
      if(dialog.open&&$('#dialogTitle').textContent==='Scouting validation')show('Scouting validation',rankReport(info))
      break
    }
    case 'sensitivity':{
      show('Pool sensitivity','<p>Re-running the same opening at five thresholds…</p>')
      const rows=await api('sensitivity',C)
      if(dialog.open&&$('#dialogTitle').textContent==='Pool sensitivity')show('Pool sensitivity',`<p>Both teams must have used a champion at least this often. Opening picks and explicit edits override the threshold. A larger opponent pool also creates more ways to deny a plan.</p>${rows.map(r=>`<div class="block"><h3>${r.minimum} prior pick${r.minimum===1?'':'s'}</h3><p>${r.reason||`Fixed ${r.fixed.value}/5 · Same ${r.same}/5 · Wait ${r.delayed}/5 · ${r.replies} replies<br>Best fixed pair · ${r.fixed.pair.join(' + ')}<br>${r.gaps.every(n=>n>0)?'Neither tactic matches every reply.':'One tactic can match every reply.'}`}</p>${button('threshold','Use this threshold','',r.minimum)}</div>`).join('')}`)
      break
    }
    case 'threshold':{const cfg={...C,minimum:+value};delete cfg.opponentMinimum;await update(cfg);break}
    case 'supportedOnly':supportedOnly=!supportedOnly;chooseCases();break
    case 'cases':{
      const token=revision
      if(!supported){
        show('Choose a match','<p>Checking player pools on both sides…</p>')
        supported=await api('openings')
        if(token!==revision||!dialog.open||$('#dialogTitle').textContent!=='Choose a match')break
      }
      supportedOnly=false;caseSeat=D.first==='Cloud9'?'F':'S';chooseCases();break
    }
    case 'caseSeat':caseSeat=value;chooseCases();break
    case 'prepare':{
      const team=$('#opponent')?.value||value
      watch=null;seatHistory=[];customRoster=[...M.roles]
      await update({prospective:true,opponent:team,first:'Cloud9'},'series');break
    }
    case 'newSeat':await update({...C,first:value,games:[...D.games.slice(0,-1),[]],orderTest:undefined},'series');break
    case 'copySeat':await update({...C,first:value,orderTest:true,games:D.games},'series');break
    case 'reuseDraft':{
      const team=$('#opponent')?.value||value
      watch=null
      const old=seatHistory
      seatHistory=seatHistory.map(g=>({...g,first:g.first==='Cloud9'?g.first:team}))
      const from=C.copiedFrom||D.scouts.S.team
      try{
        await update({...C,id:D.id,games:D.games,copiedFrom:from===team?undefined:from,rosters:{F:C.rosters?.F||{}},
          first:D.first==='Cloud9'?'Cloud9':team,opponent:team,edits:{F:C.edits?.F||{}}},match().length===16?'lab':'series')
      }catch(e){seatHistory=old;throw e}
      break
    }
    case 'defend':{
      const token=++revision
      const data=await api('solve',{...C,fourth:value})
      if(token!==revision)break
      D.defense=data.defense
      defenseLast=defenseDetail=null
      if(!D.defense.replies.some(r=>r.ambiguity))replySort='worst'
      dialog.close();render();break
    }
    case 'defenseSort':replySort=value;render();break
    case 'defensePair':{
      const [a,b,last]=value.split('|')
      const token=revision
      const detail=await api('answer',{...C,fourth:D.defense.selected,pair:[a,b]})
      if(token!==revision)break
      defenseDetail=detail
      defenseLast=last||detail.bestLast||detail.alternatives[0]?.last
      show('Their last two picks',defensePair(scoutContext(),defenseDetail,defenseLast),true)
      break
    }
    case 'defenseLast':{
      const scroll=dialog.scrollTop
      defenseLast=value;show('Their last two picks',defensePair(scoutContext(),defenseDetail,value),true)
      dialog.scrollTop=scroll
      dialog.querySelector('[data-do="defenseLast"].active')?.focus({preventScroll:true})
      break
    }
    case 'defenseLock':{
      const game=defenseLast?[...defenseDetail.visible,defenseLast]:defenseDetail.visible
      await update({...C,games:[...D.games.slice(0,-1),game]},'series');break
    }
    case 'defenseAudit':{
      if(!defenseAudit||defenseAudit.playerMinimum!==+value)defenseAudit=await api('defense-audit',{playerMinimum:+value})
      show('Second selection',defenseStudy(defenseAudit,button),true);break
    }
    case 'defenseCase':seatHistory=[];await update({id:+value,playerMinimum:defenseAudit.playerMinimum},'lab');break
    case 'case':if(!M.playoffs.some(g=>g.id===+value))watch=null;seatHistory=[];await update({id:+value},'lab');break
    case 'restore':seatHistory=[];await update({id:D.id},'lab');break
    case 'reset':resetPlan(true);watch=null;seatHistory=[];budget=60;tab='archive';drillPriority='balance';customRoster=[...M.roles];await update({},'lab');break
    case 'history':show('Draft sequence',`<p>${D.historical?'Recorded sequence. ':C.copiedFrom?'Hypothetical sequence copied from the '+esc(C.copiedFrom)+' draft. ':'Hypothetical sequence. '}First selection · ${D.first}. Cloud9 on ${D.side} side. F and S refer to draft order. Picks by either team are unavailable for the rest of this series. Bans reset after each game.</p>
      <h4>Series locks · ${D.locked.length}</h4><p>${D.locked.join(' · ')||'None yet'}</p>${historyTable(match())}${button('series','Open Series room','primary')}`);break
    case 'reveal':{
      const result=await api('reveal',C)
      const [s,a,b,last]=result.actions
      if(D.defense){
        const candidate=D.defense.fourths.find(r=>r.name===s)
        let coverage='This Cloud9 fourth pick was outside the modeled pool.'
        if(candidate){
          const options=s===D.defense.selected?D.defense:(await api('solve',{...C,fourth:s})).defense
          const row=options.replies.find(r=>r.pair.includes(a)&&r.pair.includes(b))
          coverage='Cloud9’s fourth pick was covered. '
          if(!row)coverage+='The opposing pair fell outside the role pools.'
          else{
            const details=await api('answer',{...C,fourth:s,pair:[a,b]})
            const observed=details.alternatives.find(x=>x.last===last)
            coverage+=observed?'All four picks were in the search. '+(observed.hidden==null?'The pair had no modeled tactic.':`Their modeled maximum against ${last} is ${observed.hidden}/5. The best hidden-plan defense allows ${details.hidden}/5.`):'The opposing pair was covered. Cloud9’s last pick fell outside the pool.'
          }
        }
        show('What happened next',`<div class="eyebrow">Observed · ${date(selected().at)} · Game ${D.games.length}</div><h3>Cloud9 took ${s}.</h3>
          <p>${D.scouts.S.team} closed with <strong>${a} + ${b}</strong>. Cloud9 took <strong>${last}</strong> last.</p><p>${coverage} The draft cannot identify either team’s intended tactic.</p>
          ${selected().at==='2026-09-27 21:01'?button('film','Pause at Herald '+icon('arrow',16),'primary'):''}
          ${videoLink(selected())}${historyTable([...match(),...result.actions])}${button('actual','Take to Series room','primary')}`)
        break
      }
      const predicted=R?.responses?.find(r=>r.name===s)
      show('What happened next',`<div class="eyebrow">Observed · ${date(selected().at)} · Game ${D.games.length}</div><h3>${D.scouts.S.team} took ${s}.</h3>
        <p>Cloud9 closed with <strong>${a} + ${b}</strong>. ${D.scouts.S.team} last-picked <strong>${last}</strong>.</p>
        <p>${predicted?'The fourth pick was in the modeled pool.':'The fourth pick fell outside this search.'} ${R?.plans?.some(p=>p.pair.includes(a)&&p.pair.includes(b))?'One modeled pair appeared.':'Neither proposed closing pair was observed.'} This draft cannot validate execution or a win advantage.</p>
        ${videoLink(selected())}${historyTable([...match(),...result.actions])}${button('actual','Take to Series room','primary')}`)
      break
    }
    case 'actual':await update({...C,games:[...D.games.slice(0,-1),[...match(),...(await api('reveal',C)).actions]]},'series');break
    case 'pools':traitName=R?.plans?.[0].pair[0]||M.champions[0];poolFilter='';pools();break
    case 'poolSeat':poolSeat=value;pools();break
    case 'role':poolRole=value;pools();break
    case 'resetPools':customRoster=[...M.roles];await update({id:D.id,prospective:D.prospective,copiedFrom:C.copiedFrom,orderTest:C.orderTest,games:D.games,opponent:D.scouts.S.team,side:D.side,first:D.first});break
    case 'about':show('About MĒTIS',`<p>Pre-match draft research for Cloud9. Runs on this device. No credentials, live match service or external model calls.</p><h4>Observed</h4><p>210 checked LCS drafts from January–August 2026. One incomplete series removed. Match times in UTC. Earlier whole series only. Team picks cannot prove player comfort.</p>
    <p>Draft facts adapted under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a> from <a href="https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08">LoL-Draft</a> by DeusExMachina1993, via Leaguepedia contributors (CC BY-SA 3.0). Filtered and normalized. Results omitted.</p>
    <p>Prior lineups, CS and gold from <a href="https://chaincc.lol/free/data" target="_blank" rel="noreferrer">ChainCC</a> · 17 Dec 2026 · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>. Matched on time, patch and both teams’ picks by side. The 17 later Cloud9 drafts, earlier regional scouting counts and study aggregates are separate ChainCC adaptations. Later roles never enter the forecast. Only prior whole series inform the pools.</p>
    <h4>The last word</h4><p>Two names at turn 17. A fitted ranking replayed against 435 LCP and LTA South games in 2025, then 745 LCK CL and NACL games in 2026. The separate Cloud9 rehearsal uses the same model on known 2026 matches. Public drafts and historical features from ChainCC, with fixture order checked against Leaguepedia (CC BY-SA 3.0). See the open facts notice in the build for the adaptation terms. <a href="#read/test">First test</a> · <a href="#read/retest">Replication</a>.</p>
    <h4>Cartography and portraits</h4><p>Map 11 and champion portraits © Riot Games via <a href="https://developer.riotgames.com/docs/lol">Data Dragon</a>. The illustrated relief is an artistic interpretation. Routes show intended destinations, with no pathfinding or timing implied.</p>
    <h4>Fourth-player replays</h4><p>Worlds 2025 minute positions and broadcast detector estimates adapted from <a href="https://github.com/ZhengGao-30/lol-setups/tree/b782a79e2f34342c0f1722f6bb7990790201aa69/data" target="_blank" rel="noreferrer">Gao, Liu, Yang and Li</a> and Leaguepedia contributors. <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. No Riot Games endorsement. ${button('motion','Open film room','textlink')}</p>
    <h4>Model</h4><p>Routes, kit tags and map paths are tactical hypotheses. Scores are five binary checks. No opponent intent, win probability or pro adoption is assumed.</p><h4>Local feeds</h4><p>Macro examples are synthetic unless you load a report. Official match data is provided by GRID. No GRID records are bundled. MĒTIS is not endorsed by Riot Games.</p>${button('reset','Reset demo')}`);break
    case 'lock':{
      const actions=[...match(),reply.name,...R.plans[view].pair,(answer||reply.details[view]).last]
      await update({...C,games:[...D.games.slice(0,-1),actions]},'series');break
    }
    case 'series':case 'forecast':case 'practice':case 'evidence':case 'lab':if(key==='evidence')tab='archive';dialog.close();location.hash=key;break
    default:await roomAction(key,value)
  }
}
function fail(err){console.error(err);notify(err.message)}
document.addEventListener('click',e=>{
  const target=e.target.closest('[data-do]')
  if(target)action(target.dataset.do,target.dataset.val).catch(fail)
  if(e.target===dialog&&e.clientX<dialog.getBoundingClientRect().left)dialog.close()
})
$('.skip').addEventListener('click',e=>{e.preventDefault();main.focus()})
function incomingReplay(){
  const fragment=location.hash.match(/^#replay\/(\d+)$/)
  if(!fragment||!M)return
  history.replaceState(null,'','#lab')
  return allCases().find(g=>g.id===Number(fragment[1]))
}
window.addEventListener('hashchange',event=>{
  matchDesk.leaveShortcut()
  notify()
  dialog.close()
  const replay=incomingReplay()
  if(replay){action('case',String(replay.id)).catch(fail);return}
  const prior=new URL(event.oldURL).hash
  if(page()==='last'&&prior.startsWith('#read'))last.fromRead(reader.shown())
  if(page()==='practice'&&prior==='#book'){
    bookMemo=bookDesk.rehearsal()
    resetPlan()
  }else if(page()==='practice'&&['lab',''].includes(prior.slice(1))){
    bookMemo=null
    if(!fixedMemo&&reply)rehearseReply(view,reply)
  }
  render()
  window.scrollTo(0,0)
  const selectedReply=page()==='lab'&&reply
  focusHeading((selectedReply?$('.controls h2'):main.querySelector('h1,h2'))||main,!!selectedReply)
})
function changeRead(){
  const q=+$('#share').value,l=+$('#leak').value
  $('#shareRead').value=q+'%';$('#leakRead').value=l+'%'
  $('#beliefPlot').innerHTML=beliefPlot(R,q/100,l/100)
}
document.addEventListener('input',e=>{
  if(e.target.matches('.fcSearch'))return reader.search(e.target)
  if(e.target.matches('.rtSearch'))return banReplay.search(e.target)
  if(e.target.id==='mtSweep')return movement.action('mtSweep',e.target.value)
  if(e.target.id==='mtScrub')return movement.action('mtScrub',e.target.value)
  if(['leak','share'].includes(e.target.id))changeRead()
  if(e.target.id==='filter'){
    poolFilter=e.target.value
    document.querySelectorAll('.poolgrid label').forEach(l=>l.hidden=!l.querySelector('input').dataset.champ.toLowerCase().includes(poolFilter.toLowerCase()))
  }
  if(e.target.id==='player')customRoster[M.roles.indexOf(poolRole)]=e.target.value.trim()||poolRole
  if(e.target.id==='draftSearch'){
    draftQuery=championQuery(e.target.value)
    const buttons=[...document.querySelectorAll('#draftResults button')]
    buttons.forEach(b=>b.hidden=!championQuery(b.dataset.val).includes(draftQuery))
    $('#draftExcluded').innerHTML=unavailable({D,M,seatHistory},draftQuery,buttons.some(b=>!b.hidden))
    $('#draftResults').scrollTop=0
  }
})
document.addEventListener('keydown',async e=>{
  if(e.target.matches('.fcMark'))return reader.navigate(e)
  if(e.target.matches('.ptCell')&&['ArrowRight','ArrowLeft','Home','End'].includes(e.key)){
    e.preventDefault()
    return partners.act('ptMove',e.key)
  }
  if(e.key!=='Enter'||e.target.id!=='draftSearch'||e.isComposing||e.repeat||busy||!draftQuery)return
  const options=[...document.querySelectorAll('#draftResults button:not([hidden])')]
  const pick=options.find(b=>championQuery(b.dataset.val)===draftQuery)||(options.length===1&&options[0])
  if(!pick)return
  e.preventDefault()
  try{
    await action('draft',pick.dataset.val)
    const next=$('#draftSearch')
    if(next)next.focus({preventScroll:true})
    else focusHeading(main.querySelector('h2'))
  }catch(err){fail(err)}
})
async function change(t) {
  if(t.matches('.fcSelect'))return reader.act(t.id,t.value)
  if(['mbFirst','mbSecond','mbFamiliar'].includes(t.id)&&page()==='may')return may.act(t.id,t.value)
  if(['swFirstSelect','swSecondSelect'].includes(t.id))return pivots.act(t.id,t.value)
  if(t.id==='lpBan')return last.act(t.id,t.value)
  if(t.id.startsWith('rp'))return comparison.action(t.id,t.value)
  if(movement.filter(t))return
  let config=structuredClone(C)
  if(t.id==='scoutTeam'){study.team=t.value;study.index=0;render();$('#scoutTeam').focus({preventScroll:true});return}
  if(t.id==='carryChoice'){
    carryIndex=+t.value;presentCarry(dialog.scrollTop);$('#carryChoice').focus({preventScroll:true});return
  }
  if(t.id==='cutPick')return action('cutPick',t.value)
  if(t.id==='first'){
    const first=t.value
    if(!match().length)return update({...C,first})
    t.value=D.first
    show('Change first selection?',`<p>${D.first} acted first. Giving ${first} the first turn will swap the teams on all ${match().length} actions in this game. Earlier games keep their locks.</p>
      <div class="row">${button('newSeat','Restart this game','primary',first)}${button('copySeat','Swap actions','',first)}${button('close','Cancel','plain')}</div>`)
    return
  }
  if(t.id==='opponent'){
    const copy=dialog.querySelector('[data-do=reuseDraft]')
    if(copy)copy.disabled=t.value===D.scouts.S.team
    return
  }
  if(t.id==='newOpponent'){
    const next=t.value
    if(D.games.length===1&&!match().length){
      watch=null
      return update({...C,copiedFrom:undefined,rosters:{F:C.rosters?.F||{}},first:D.first==='Cloud9'?'Cloud9':next,opponent:next,edits:{F:C.edits?.F||{}}},'series')
    }
    t.value=D.scouts.S.team
    show('Switch to '+next+'?',`<p>The draft against ${D.scouts.S.team} has ${D.locked.length} series locks and ${match().length} actions this game.</p>
      <p>Start fresh to clear the draft and pool edits. Copy keeps this sequence and cutoff as a what-if against ${next}. The new opponent uses its own player pools.</p>
      <div class="row">${button('prepare','Start fresh','primary',next)}${button('reuseDraft','Copy this draft','',next)}${button('close','Cancel','plain')}</div>`)
    return
  }
  if(t.id==='traitName'){traitName=t.value;pools();return}
  if(t.id==='before'){config.before=t.value;delete config.rosters}
  else if(t.id==='playerMinimum')config.playerMinimum=+t.value
  else if(t.id==='starter'){config.rosters??={};config.rosters[poolSeat]??={};config.rosters[poolSeat][poolRole]=t.value}
  else if(t.id==='minimum')config.minimum=+t.value
  else if(t.id==='opponentMinimum'){if(+t.value)config.opponentMinimum=+t.value;else delete config.opponentMinimum}
  else if(t.id==='roleRule')config.roleRule=t.checked
  else if(t.id==='patch'){config.patchOnly=t.selectedIndex===1;delete config.rosters}
  else if(t.dataset.champ){
    config.edits??={};config.edits[poolSeat]??={};config.edits[poolSeat][poolRole]??={}
    config.edits[poolSeat][poolRole][t.dataset.champ]=t.checked
  }else if(t.dataset.tag){
    config.traits??={}
    config.traits[traitName]=[...dialog.querySelectorAll('[data-tag]:checked')].map(c=>c.dataset.tag)
  }else return roomChange(t)
  const scroll=dialog.scrollTop,grid=$('.poolgrid').scrollTop
  await update(config,null,true)
  if(dialog.open){
    pools();dialog.scrollTop=scroll;$('.poolgrid').scrollTop=grid
    const selector=t.id?'#'+t.id:t.dataset.champ?'[data-champ="'+CSS.escape(t.dataset.champ)+'"]':'[data-tag="'+t.dataset.tag+'"]'
    dialog.querySelector(selector)?.focus({preventScroll:true})
  }
}
document.addEventListener('change',e=>change(e.target).catch(fail))
async function boot(){
  M=await api('meta')
  const replay=incomingReplay()
  if(page()==='wave')matchDesk.start()
  if(page()==='relay')relay.start()
  await update(replay?{id:replay.id}:{})
}
boot().catch(err=>{main.textContent='Could not load the local archive. '+err.message})

let unseal=false,rolePage=false,flexReveal=false,flexStudy
async function roomAction(key,value){
  const games=structuredClone(D.games)
  const changes=()=>update({...C,games},'series')
  switch(key){
    case 'draft':games.at(-1).push(value);return changes()
    case 'clear':show('New series',`<p>Clear all picks, bans and locks in this working series. Keep the current teams and pool edits.</p>${button('confirmClear','Start empty','primary')} ${button('close','Cancel')}`);break
    case 'confirmClear':seatHistory=[];await update({...C,copiedFrom:undefined,orderTest:undefined,games:[[]]},'series');break
    case 'undo':
      if(!games.at(-1).length){
        games.pop()
        const item=seatHistory.pop()||{side:D.side,first:D.first}
        return update({...C,games,side:item.side,first:item.first==='Cloud9'?'Cloud9':D.scouts.S.team},'series')
      }
      games.at(-1).pop();return changes()
    case 'advance':seatHistory.push({side:D.side,first:D.first});games.push([]);return changes()
    case 'rewind':games[games.length-1]=games.at(-1).slice(0,16);return update({...C,games},'lab')
    case 'exportCase':{
      const payload={format:'metis-draft-1',settings:{...C,id:D.id,games:D.games},roster:customRoster,seatHistory,budget,drillPriority}
      const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}))
      const a=document.createElement('a');a.href=url;a.download='metis-series.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);break
    }
    case 'loadCase':$('#loadCase').click();break
    case 'reserve':{
      const r=await api('reserve',{...C,games,horizon})
      const f=r.shortfall
      show('Fearless reserves',`<div class="eyebrow">Feasibility · ${r.games} more games</div><h3>${r.matched} of ${r.required} slots filled</h3>
      <p>Only earlier picks carry over. No later bans or changes of form are assumed. These assignments certify availability, not composition quality.</p>
      ${f?`<h4>First shortage in Game ${r.earliest_failure+D.games.length}</h4><p>${f.slots.length} slots share ${f.champions.length} champions. The shortage is ${f.deficit}.</p>
        <p>${[...new Set(f.slots.map(s=>(s.side==='ours'?'Cloud9':D.scouts.S.team)+' '+s.role))].join(', ')}<br>${f.champions.join(', ')||'Empty pool'}</p>
        <h4>Repair options</h4><p>${r.repairs.add_to_pool.slice(0,6).map(s=>(s.side==='ours'?'Cloud9':D.scouts.S.team)+' · '+s.role+' → '+s.champion).join('<br>')||'No one-role addition from known pools solves this.'}</p>${button('pools','Review pools')}`:
        `<h4>${r.critical.length} single losses break the reserve</h4><p>${r.critical.length?'Expand a loss to inspect the shortage.':'No single champion loss removes all assignments.'}</p>
        ${r.critical.map(x=>`<details><summary>${x.champion} · Game ${D.games.length+x.first_failure}</summary><p>${x.shortfall.slots.length} role slots share ${x.shortfall.champions.length} remaining champions. Deficit · ${x.shortfall.deficit}.</p><p>${[...new Set(x.shortfall.slots.map(s=>(s.side==='ours'?'Cloud9':D.scouts.S.team)+' '+s.role))].join(' / ')}<br>${x.shortfall.champions.join(' · ')||'Empty pool'}</p><p>Possible expansions · ${x.repairs.add_to_pool.slice(0,4).map(s=>(s.side==='ours'?'Cloud9':D.scouts.S.team)+' '+s.role+' → '+s.champion).join(' / ')||'Add an unused option to the affected roles.'}</p></details>`).join('')}${r.assignments.map(g=>`<h4>Game ${g.game+D.games.length}</h4><p>${M.roles.map(role=>role+' · '+g.ours[role]+' vs '+g.theirs[role]).join('<br>')}</p>`).join('')}`}`)
      break
    }
    case 'tab':
      tab=value
      if(tab==='audit'&&!audit){render();audit=await api('audit')}
      if(tab==='transfer'&&!transfer)transfer=await (await fetch('transfer.json')).json()
      if(tab==='tactics'&&!tactics)tactics=await (await fetch('tactics.json')).json()
      if(tab==='feed'&&!report)report=await api('fixture')
      render();break
    case 'test':await action('choose',value);break
    case 'auditDepth':{
      audit=null;render();audit=await api('audit',{playerMinimum:+value});render();break
    }
    case 'auditCase':seatHistory=[];await update({id:+value,playerMinimum:audit.playerMinimum},'lab');break
    case 'foresightPage':{
      rolePage=value==='roles'
      if(rolePage&&!flexStudy)flexStudy=await (await fetch('flex.json')).json()
      render();break
    }
    case 'flexReveal':flexReveal=!flexReveal;render();break
    case 'unseal':unseal=!unseal;render();break
    case 'import':$('#report').click();break
    case 'fixture':report=await api('fixture');privateReport=false;render();break
    case 'window':case 'sampleMap':case 'samplePick':
      return openWindow({button,show,esc},report,key,value,sample)
    case 'exposure':{
      const u=R.unseen[+value],p=R.plans[+value]
      const prior=D.scouts.F.games.filter(g=>p.pair.every(c=>g.picks.includes(c)))
      show('Exposure record',`<h3>${p.pair.join(' + ')}</h3><p>Both open at turn 17 in ${u.eligible} second-seat games across ${u.series} series. Both survived S4 in ${u.survived}. Faced together as the next two picks in ${u.faced}. In any slot, either seat, they appeared together ${p.exposure.length} times against ${D.scouts.S.team}.</p>
      <h4>Cloud9 familiarity · ${prior.length} / ${D.scouts.F.games.length}</h4><p>${prior.map(g=>g.at.slice(0,10)+' vs '+g.vs+' · Game '+g.game).join('<br>')||'No earlier drafts with both picks. Check execution before approving.'}</p><h4>Eligible games · actual closing picks</h4>${u.games.map(g=>`<p>${esc(g.at)} · G${g.game} vs ${g.team} · S4 ${g.fourth}<br><strong>${g.pair.join(' + ')}</strong></p>`).join('')||'<p>No qualified opportunities.</p>'}`)
      break
    }
    case 'print':await document.fonts.ready;window.print();break
    case 'save':{
      if(bookMemo){
        downloadText('metis-second-bans.txt',bookBrief({...scoutContext(),C,customRoster},bookMemo.data,bookMemo.budget))
        break
      }
      const content=D.defense?defenseText({D,M,budget,match:match()}):practiceText({D,C,R,view,reply,answer,budget,drillPriority,customRoster,fixedMemo,assignment:comparison.trial(),match:match()})
      downloadText('metis-practice.txt',content);break
    }
    default:throw Error('Unknown action')
  }
}
async function roomChange(t){
  if(t.id==='repFile'&&t.files[0]){
    try{
      if(t.files[0].size>65536)throw Error('Load a smaller timing log.')
      const trial=protocol(scoutContext())
      importLog(trial,JSON.parse(await t.files[0].text()))
      render();await action('waves')
    }catch(e){if($('#timingError'))$('#timingError').textContent=e.name==='SyntaxError'?'Expected a saved MĒTIS timing log.':e.message}
    return
  }
  if(t.id==='loadCase'&&t.files[0]){
    if(t.files[0].size>65536)throw Error('This is too large for a draft file.')
    const file=JSON.parse(await t.files[0].text())
    if(file.format!=='metis-draft-1'||file.roster?.length!==5||!file.roster.every(n=>typeof n==='string'&&n.length<=24)||
        !Array.isArray(file.seatHistory)||file.seatHistory.length>4||
        !file.seatHistory.every(s=>['blue','red'].includes(s.side)&&M.teams.concat('Cloud9').includes(s.first))||
        ![15,30,45,60,75,90].includes(file.budget)||!['side','river','balance'].includes(file.drillPriority))
      throw Error('Expected a MĒTIS series file.')
    if(file.seatHistory.length!==file.settings?.games?.length-1)throw Error('The saved draft must include the seat for each completed game.')
    const cfg=Object.fromEntries(Object.entries(file.settings).filter(([k])=>['id','games','prospective','first','side','minimum','opponent','before','traits','opponentMinimum','playerMinimum','rosters','roleRule','edits','patchOnly','rejoin','sequential'].includes(k)))
    if(file.settings.orderTest===true)cfg.orderTest=true
    if(file.settings.copiedFrom){
      if(!M.teams.includes(file.settings.copiedFrom))throw Error('Unrecognized source opponent.')
      cfg.copiedFrom=file.settings.copiedFrom
    }
    await update(cfg,'series')
    customRoster=file.roster;budget=file.budget;drillPriority=file.drillPriority;seatHistory=file.seatHistory
    render();notify('Draft and role pools restored.');return
  }
  if(t.id==='mapSide')return update({...C,side:t.value})
  if(t.id==='horizon')horizon=+t.value
  if(t.id==='budget'){
    if(bookMemo)bookMemo=bookDesk.rehearsal(+t.value)
    else budget=+t.value
    render()
  }
  if(t.id==='priority'){drillPriority=t.value;render()}
  if(t.id==='fixtureDate'){report=await api('fixture',{cutoff:t.value});render()}
  if(t.id==='report'&&t.files[0]){
    if(t.files[0].size>10_000_000)throw Error('Use a report smaller than 10 MB.')
    try{
      const x=JSON.parse(await t.files[0].text())
      if(x.schema_version!==1||!['synthetic','observed'].includes(x.source))throw Error()
      const original=JSON.stringify(x)
      if(/[<>]/.test(original))throw Error()
      evidenceRoom({D,report:x,privateReport:true,tab:'feed',button,esc,choices})
      validateWindows(x)
      report=x;privateReport=true;render()
    }catch{throw Error('Expected a version 1 MĒTIS evidence report with valid coordinates.')}
  }
}
