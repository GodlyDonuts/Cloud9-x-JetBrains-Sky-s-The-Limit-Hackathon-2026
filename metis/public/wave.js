import {callNotes,callSheet,contact,contactReady,filmSources,playedFilm,split} from './contact.js'
import {atlas,portrait} from './map.js'
import {gallery} from './riot/gallery.js'
import {plates} from './riot/index.js'
import {ledgerPairs,precommit,proofDecision,proofFigure,scriptBook} from './wave-proof.js'
import {topPanel,topSwitches,interactive,checkTops,testable} from './wave-challenge.js'
import {choose,drillPicker,fourthProof,grant,reserveDecision,reserveFigure,timingCase,trials} from './wave-rescue.js'
import {allPairs,answers,assumptions,breadth,counter,counterDecision,counterFigure,oldGames,revealRole,saveNote,scoutNote,vetoPanel} from './wave-counter.js'
import {notebook} from './wave-notebook.js'
import {videoLink,link} from './proof.js'

const names={side:'Side pressure',river:'River collapse'}
const pair=p=>p.pair.join(' + ')
const num=n=>String(n).padStart(2,'0')
const label=c=>c==='Other'?'Other ban':c
const glyph=c=>c==='Other'?'<span class="wvOther">···</span>':portrait(c)
const count=(n,sing,pl=sing+'s')=>n+' '+(n===1?sing:pl)
const methods={
  default:['Split the jobs','The wave holder and the rotator must be different champions.'],
  lower_team_gate:['Widen Cloud9’s pool','Allow any champion with a previous start by the player. Keep the jobs simultaneous.'],
  sequential:['Clear, then rotate','One player can clear the wave before leaving. Test whether the timing is realistic.'],
  yunara_clear:['Yunara holds mid','Credit Yunara with the wave. Keep both jobs simultaneous.'],
  xin_no_reset:['Remove Xin’s peel','Crescent Guard leaves the challenged target in place. Does that take away an exit?'],
  gragas_no_start:['Remove Gragas’s engage','Reserve Explosive Cask for peel. Can he still start this fight?'],
  viktor_start:['Count Viktor as engage','Can Gravity Field force first contact here?'],
  player_two:['Require two role starts','Require two earlier games on the champion from each assigned player.'],
  opponent_two:['Tighten Liquid’s pool','Require at least two earlier team picks for both sides.'],
  duelist_veto:['Veto a side threat','Reject side pressure if Liquid can field any tagged duelist.'],
  ambessa_start:['Count Ambessa as engage','Can Public Execution reach the four? Test removing Ambessa from their pool by picking her.'],
  jax_start:['Count Jax as engage','Could Leap Strike and Counter Strike force contact with the four?'],
  both_top_starts:['Count Jax and Ambessa','Credit both possible top laners with a way to start.']
}
const modeOrder=['default','lower_team_gate','sequential','yunara_clear']
const formatRows=(heads,rows)=>`<div class="tablewrap"><table><thead><tr>${heads.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map(cells=>`<tr>${cells.map(c=>`<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
const indexes=(a,index)=>a.find(r=>r.id===index)||a[0]
const fourthRank=(a,b)=>a.answers-b.answers||b.history-a.history||a.name.localeCompare(b.name)
const pickRows=d=>d.replies.slice().sort(fourthRank)
const lockedPool=(s,k=s.method)=>s.studies[k]
const record=(d,first)=>d.choices.find(r=>r.name===first)
const choice=(s,k=s.method)=>record(lockedPool(s,k),s.first)
const activeLine=s=>indexes(s.data.line.answers,s.index)
const finalPick=s=>{
  const a=activeLine(s)
  return a?.trials.find(r=>r.last===s.last)||a?.trials[0]
}
const sec=(d,k)=>d.final.find(r=>r.name===k)
const top=(d,seat,c)=>d.history[c]?.[seat]?.[0]
const initial=()=>({phase:0,layer:0,method:'default',first:'',second:'',fourth:'',last:'',index:null,focus:null,ruling:null,proof:null,ruleAnchor:null,reserve:null,counter:null,lens:null,frame:5,angle:0,bits:split,call:null,studies:{},data:null})

function mast(ctx,s){
  const {button,icon,date,M}=ctx
  const d=s.studies.default
  const g=M.cases.find(r=>r.id===d.id)
  const team=(label,cs)=>`<div class="inkSide">
    <div class="wvName">${label}</div><div class="inkPicks">${cs.map(c=>`<span>${portrait(c)}${c}</span>`).join('')}</div>
  </div>`
  return `<div class="folio wvMast">
    <div class="inkMeta">
      <div class="inkDate">LCS playoffs<i></i>${date(g.at)}<i></i>Game ${g.game}<i></i>Patch ${d.patch}</div>
      <div class="inkControls">
        <a class="fcPortal" href="#read">Forecast the last pick ${icon('arrow',14)}</a>
        ${button('wvHistory',d.locked.length+' prior-game locks','plain')}
        ${button('wvRules',icon('book',16)+' Draft rules','plain')}
        ${s.phase?button('wvReset',icon('reset',15)+' Start over','plain'):button('wvOcean','Ocean Drake · 13:17 '+icon('arrow',15),'plain')}
      </div>
    </div>
    <h1 class="srOnly">Cloud9 vs Team Liquid · The last two bans</h1>
    <div class="inkFixture">${team('Cloud9',d.us)}<em>vs</em>${team(d.opponent,d.them)}</div>
  </div>`
}

function nextStudies(ctx){
  const topics=[
    ['read','fcMobile','Forecast the last pick','Test a two-name shortlist on unseen endings.'],
    ['switch','swMobile','The Xin Zhao switch','Keep the opening. Change Liquid’s ban.'],
    ['last','','Read Liquid’s fourth pick','How much does a familiar pairing tell you?'],
    ['returns','rtPortal','Worlds · Read the bans','Could last game’s ban be Karmine’s next pick?']
  ]
  return `<div class="wvFurther" role="group" aria-label="Related studies">${topics.map(([to,style,title,detail])=>
    `<a href="#${to}" class="${style}"><span>${title} ${ctx.icon('arrow',16)}</span><small>${detail}</small></a>`
  ).join('')}</div>`
}

function timeline(ctx,s){
  const d=s.studies.default
  const display=s.counter?.r||s.reserve||s.proof?.test
  const steps=[
   [13,'TL ban',d.prefix[12],'wvHistory'],
   [14,'C9 ban',d.prefix[13],'wvHistory'],
   [15,'TL ban',s.first,'wvFirsts'],
   [16,'C9 ban',s.phase>0?display?.second||display?.ban||s.second:'',s.counter?'wvAllPairs':s.reserve?'wvTrials':s.proof?'wvScriptBook':'wvSeconds'],
   [17,'TL pick',s.phase>0?display?.fourth||s.fourth:'',s.counter?'wvAllPairs':s.reserve?'wvTrials':s.proof?'wvScriptBook':'wvPicks']
  ]
  return `<div class="wvTape">
    <div class="wvTapeKey"><span>Recorded</span><span>Your draft <i>·</i> Model</span></div>
    <div class="wvTimeline" aria-label="Decision timeline">
    ${steps.map(([n,labelText,c,trigger])=>{
      const active=n===(s.phase===0?15:s.phase===1?15:s.phase===2?16:17)
      const inside=`<div>${c?glyph(c):'<span class="wvVacant"></span>'}<span><small>${n} · ${labelText}</small><b>${c?label(c):n===15?'Choose':'Open'}</b></span></div>`
      return c||active?ctx.button(trigger,inside,'plain wvStep '+(active?'current':'')+(n===15?' divide':'')):`<span class="wvStep unknown">${inside}</span>`
    }).join('')}
  </div></div>`
}

function layers(which){
  return `<div class="switchMap" role="group" aria-label="Map view">
   ${[['Relief',0],['Overhead',2],['Riot map',1]].map(([caption,i])=>`<button data-do="wvMap" data-val="${i}" class="plain" aria-pressed="${which===i}">${caption}</button>`).join('')}
  </div>`
}

function disk(point,name,size=100){
  const [sheet,x,y]=plates[name]
  return `<g transform="translate(${point})" class="wvMarker">
    <title>${name}</title>
    <circle r="${size/2+6}" fill="#05101d" stroke="#ffda95" stroke-width="3"/>
    <g transform="scale(${size/100})" clip-path="url(#wvFace)">
     <svg x="-50" y="-50" viewBox="${x*48} ${y*48} 48 48" width="100" height="100"><image href="riot/champion${sheet}.png" width="480" height="144"/></svg>
    </g>
  </g>`
}

// The three leaders attach to projected map locations in every view. Only
// the proposed order of operations is shown. No timing is simulated.
function callMap(ctx,s,live,p){
  const paired=p.holder==='Twisted Fate'
  const peel=live.tools.reset
  const {icon}=ctx
  const plot={
    label:`Proposed call. ${p.solo} plays top. ${p.holder} clears mid. Twisted Fate rotates to the lower river. ${peel.join(' and ')} can peel.`,
    draw:({q,line,solo,middle,lower,mode,trace,routePath,wire})=>{
      const [x,y]=q(middle)
      const [u,v]=q(lower)
      const gate=`M${x} ${y} Q${x+137} ${y-185} ${u} ${v}`
      const lead=d=>`<g fill="none" class="wvLead"><path d="${d}" stroke="#03111c" stroke-width="8" opacity=".62"/><path d="${d}" stroke="#f0c782" stroke-width="2"/></g>`
      return `<defs><clipPath id="wvFace"><circle r="50"/></clipPath></defs>
        ${trace(routePath(line.top,mode),'side',1)}
        ${trace(routePath(line.other,mode),'side',1,true)}
        ${lead(wire)}
        ${lead(`M${x} ${y} L${x-240} ${mode?"846 H52":"762 H152"}`)}
        ${lead(`M${u} ${v} L1480 ${mode?"846 H1865":"762 H1788"}`)}
        <g class="wvGateLine" stroke-linecap="round" fill="none">
          <path d="${gate}" stroke="#05101b" stroke-width="16"/>
          <path d="${gate}" pathLength="100" stroke="#ffdc97" stroke-width="7"/>
          <circle cx="${u}" cy="${v}" r="46" fill="#181d24" stroke="#ffd692" stroke-width="4"/>
          <path transform="translate(${u} ${v}) rotate(${mode?65:80})" d="M-20-19L21 0 -20 19 -11 0Z" fill="#ffdf9d"/>
        </g>
        ${disk(q(solo),p.solo)}
        ${paired?disk([x,y],p.holder):disk([x-92,y+8],p.holder,80)+disk([x,y],p.mover)}
        ${paired?disk([u+90,v-121],p.mapping.Bot,80):''}
        ${peel.map((c,i)=>disk([u+75+i*88,v-30],c,80)).join('')}
        <g transform="translate(${q(line.start)})"><path d="M-22 0L0-22 22 0 0 22Z" fill="#f9e2b6" stroke="#03111c" stroke-width="4"/></g>`
    }
  }
  return `<div class="wvMap wvCall ${s.layer?'plane':''}"><div class="plate">
    ${atlas(1,s.data.side,null,s.layer,'wvRoute',plot)}
    <div class="routeLabels">
      <button class="plan side" data-do="wvPairs"><span class="planTitre">Solo　 /　 Top lane</span>
        <span class="planname">${p.solo}</span><span class="duo">Change pair ${icon('arrow',14)}</span></button>
      <button class="plan wvHold" data-do="wvFlip"><span class="planTitre">Clear　 /　 Mid lane</span>
        <span class="planname">${p.holder}</span><span class="duo">Switch to ${paired?'Yunara':'TF'} ${icon('swap',15)}</span></button>
      <button class="plan river" data-do="wvChecks"><span class="planTitre">Peel　 /　 River</span>
        <span class="planname">${peel.join(' + ')}</span><span class="duo">Inspect tools ${icon('arrow',14)}</span></button>
    </div>
    ${layers(s.layer)}
  </div></div>`
}

function baseMap(ctx,s){
  const d=s.studies.default
  const live=s.phase===3?activeLine(s):null
  const p=live?.assignments[0]
  if(live?.works&&p.mode==='side'&&p.mover==='Twisted Fate')return callMap(ctx,s,live,p)
  const selected=p?p.mode==='river'?0:1:s.focus
  const pins=[null,{solo:p?.solo||'a solo laner'}]
  const area=(k,idx)=>{
    const list=d.inventory.filter(p=>p.mode===k)
    const subtitle=p?k===p.mode?pair(live):'Check alternatives':count(list.length,'finish','finishes')
    const muting=selected!==null&&idx!==selected
    return `<button class="plan ${k} ${muting?'wvMuted':''}" data-do="wvRoute" data-val="${idx}">
      <span class="planTitre"><b class="routeId">${idx?'B':'A'}</b> ${idx?'Top lane':'Lower river'}</span>
      <span class="planname">${names[k]}</span><span class="duo"><span class="wvTallyText">${subtitle}</span> ${ctx.icon('arrow',14)}</span>
    </button>`
  }
  return `<div class="wvMap ${s.layer?'plane':''}">
    <div class="plate">
      ${atlas(selected,d.side,pins,s.layer,'wvRoute')}
      <div class="routeLabels">${area('side',1)}${area('river',0)}</div>
      ${layers(s.layer)}
      <div class="plateTitle"><i>Fig. ${s.phase===3?'04':'01'}</i>　Summoner’s Rift</div>
    </div>
  </div>`
}

function option(ctx,key,name,subtitle,v=name){
  return ctx.button(key,`${glyph(name)}<span>${label(name)}<small>${subtitle}</small></span>${ctx.icon('arrow',18)}`,'wvOption',v)
}

// A ban can remove a champion immediately or make a later counter possible.
// Preview only the first mechanism. The search below handles the second.
const branches=(d,c,mode)=>d.inventory.filter(p=>p.mode===mode&&!p.pair.includes(c)).length
function peek(root,d,champion){
  const board=root.querySelector('.wvMain.step0')
  if(!board||!d)return
  for(const mode of Object.keys(names)){
    const label=board.querySelector(`.plan.${mode} .wvTallyText`)
    if(!label)continue
    const full=branches(d,'',mode)
    const left=branches(d,champion,mode)
    label.textContent=champion?`${left} of ${full} left`:count(full,'finish','finishes')
    board.classList.toggle(mode+'Cut',Boolean(champion)&&left===0)
  }
  const note=board.querySelector('.wvLegendBar>span')
  if(champion)note.dataset.ban=champion
  else delete note.dataset.ban
}

function start(ctx,s){
  const {button,icon}=ctx
  const d=s.studies.default
  // Choose by direct impact before searching for Liquid's counterattack.
  const exposure=c=>d.inventory.filter(p=>p.pair.includes(c)).length
  const featured=d.choices.map(r=>r.name).sort((a,b)=>exposure(b)-exposure(a)||a.localeCompare(b))
    .slice(0,3).sort((a,b)=>(top(d,'F',a)?.starts||0)-(top(d,'F',b)?.starts||0))
  const proposed=featured.map(c=>{
    const h=top(d,'F',c)
    const detail=h?`${h.player} · ${count(h.starts,'start')}`:'Outside pool'
    const losses=Object.keys(names).map(k=>count(branches(d,'',k)-branches(d,c,k),names[k]+' finish',names[k]+' finishes')).join(' and ')
    return `<button class="wvCandidate" data-do="wvFirst" data-val="${c}">
      <span class="wvEtching"><img src="riot/${gallery[c]}" alt=""></span>
      <span class="srOnly">Ban </span><b>${c}</b> <small>${detail}</small>
      <span class="srOnly">Removes ${losses} before the reply.</span>
    </button>`
  })
  return `<div class="eyebrow">Ban for Team Liquid　/　Turn 15</div>
    <h2>Which ban <em>breaks</em> both plans?</h2>
    <p>Cloud9 has ${d.routes} ways to finish. Stop their river fight and top push, whatever they ban next.</p>
    <div class="wvTriptych">${proposed.join('')}</div>
    <div class="wvEnds">${button('wvFirsts','All '+d.legal+' ban effects '+icon('arrow',15),'textlink')}
    ${button('wvFind','Find the forcing ban '+icon('arrow',15),'textlink')}</div>`
}

function railChart(ctx,s){
  const {data:d}=s
  const {line}=d
  const columns=[s.first,s.second,s.fourth]
  const list=d.inventory.slice().sort((a,b)=>a.mode.localeCompare(b.mode)||pair(a).localeCompare(pair(b)))
  const remaining=columns.map((_,j)=>list.filter(p=>!columns.slice(0,j+1).some(c=>p.pair.includes(c))).length)
  const passed=line.answers.filter(r=>r.works).length
  return `<div class="wvLedger">
    <div class="wvLedgerHead"><div class="eyebrow">What-if　/　${s.method==='lower_team_gate'?'Wider player pools':'Split jobs'}</div>
      ${ctx.button('wvSeconds','Change C9 ban '+ctx.icon('down',15),'plain')}</div>
    <div class="wvTracks ${list.length>10?'many':''}">
      <div class="wvTrack wvTh"><div>Cloud9 finishes</div>${columns.map((c,j)=>ctx.button(['wvFirsts','wvSeconds','wvPicks'][j],`<small>${j+15} · ${j<2?'Ban':'Pick'}</small>${glyph(c)}<b>${label(c)}</b>`,'plain')).join('')}<span>Test</span></div>
      ${list.map((p,i)=>{
        const until=columns.findIndex(c=>p.pair.includes(c))
        const live=line.answers.find(a=>a.id===p.id)
        const failed=live?.trials.find(r=>r.reasons.length)
        const outcome=until>=0?'Out':!live?'No S5':live.works?'Holds':p.mode==='side'?'Peel '+live.tools.reset.length+'/'+failed.tools.start.length:'Stopped'
        return `<button class="wvTrack wvTrackLine ${p.mode} ${until>=0?'closed':''} ${i===0||list[i-1].mode!==p.mode?'begin':''}" data-do="wvRow" data-val="${p.id}">
          <span><b>${p.mode==='river'?'A':'B'}</b> <span class="srOnly">${names[p.mode]}, </span> ${pair(p)}${until>=0?`<span class="srOnly">Denied by ${columns[until]}</span>`:''}</span>
          ${columns.map((_,j)=>`<span class="wvThread ${j===until?'end':until!==-1&&j>until?'out':''}" style="--wait:${j*90}ms"><i></i></span>`).join('')}
          <span class="wvOutcome ${until<0&&!live?.works?'failed':''}">${outcome}</span></button>`
      }).join('')}
      <div class="wvTrack wvTally"><span>Still available</span>${remaining.map(n=>`<b>${n}</b>`).join('')}<strong>${passed} pass</strong></div>
    </div>
    <div class="wvLegend"><span class="river">A　River</span><span class="side">B　Side</span>Each line is one finish. Select it for evidence.</div>
  </div>`
}

function afterBan(ctx,s){
  const {button,icon}=ctx
  const d=s.data
  const a=choice(s)
  const survivors=d.line.answers.filter(r=>r.works)
  const all=sec(d,s.second)
  const base=s.studies.default
  const opening=record(base,s.first)
  if(a.count){
    const immediate=base.inventory.filter(p=>p.pair.includes(s.first))
    const removed=Object.keys(names).map(k=>[k,immediate.filter(p=>p.mode===k).length]).filter(([,n])=>n)
    const cuts=removed.map(([k,n])=>`${n===branches(base,'',k)?'all ':''}${n} ${k==='side'?'side':'river'}`).join(' and ')
    return `<div class="eyebrow">You banned ${label(s.first)}</div>
    <h2>Cloud9 has <em>${a.count===1?'one reply.':'options.'}</em></h2>
    <p>${cuts?`That cuts ${cuts} ${immediate.length===1?'finish':'finishes'}. `:'No finish drops immediately. '}${a.count===1?'Only one of '+a.total+' Cloud9 bans covers':a.count+' of '+a.total+' Cloud9 bans cover'} every modeled fourth pick. ${a.safe.includes(s.second)?`Banning ${label(s.second)} leaves ${count(survivors.length,'answer')} to ${s.fourth}.`:`Try ${label(a.safe[0])} instead of ${label(s.second)}.`}</p>
    <div class="wvActions">
      ${button('wvFind','Find the forcing ban '+icon('arrow'),'primary')}
      ${button('wvFirsts','Try another Liquid ban','textlink')}
      ${button('wvPicks','Inspect fourth picks','textlink')}
    </div>`
  }
  const active=s.method==='lower_team_gate'
  const lines=d.line.answers
  const side=lines.find(r=>r.mode==='side')
  const press=side?.trials[0].tools.start
  const job=side?.assignments[0]
  return `<div class="eyebrow">${active?'One earlier team pick':'You banned '+label(s.first)}</div>
    <h2>${active?`${d.own} pairs.<br><em>Still stuck.</em>`:`No ban <em>is enough.</em>`}</h2>
    <p>${active?`Cloud9’s pool grows from ${base.own} to ${d.own} pairs. None of ${a.total} final bans covers every reply.`:`Each of Cloud9’s ${opening.total} last ban choices leaves Liquid a counter. Here’s one.`}</p>
    <div class="wvInset"><strong>${label(s.second)} banned · ${s.fourth} picked</strong><p>${
      survivors.length?`This pick leaves ${count(survivors.length,'reply','replies')}. Try ${all.failures[0]} instead.`:
      side&&press?.length?`${job.holder} holds mid. ${job.mover} rotates. ${side.tools.reset.join(' + ')||'Nobody'} alone must peel ${press.join(' + ')}.`:
      'No remaining finish passes against every last pick.'}</p></div>
    <div class="wvActions">
      ${button('wvTiming','Let TF clear, then rotate '+icon('arrow'),'primary','sequential')}
      ${button('wvTiming','Have Yunara clear instead','textlink','yunara_clear')}
      ${button('wvWide',active?'Restore the smaller pool':'Try more Cloud9 champions','textlink')}
    </div>`
}

function contrast(ctx,s){
  const d=s.data,row=activeLine(s),opp=finalPick(s)
  if(!row||!opp)return railChart(ctx,s)
  const p=row.assignments[0]
  const before=s.almost?.line?.answers.find(r=>r.mode===row.mode&&pair(r)===pair(row))
  const losing=before?.trials.find(r=>r.last===s.second&&r.reasons.length)
  const compare=row.mode==='side'&&losing
  const start=compare?losing.tools.start:opp.tools.start
  const guard=row.tools.reset
  const marker=(c,off=false)=>`<div class="wvPerson ${off?'gone':''}">${portrait(c)}<b>${c}</b>${off?'<small>Banned</small>':''}</div>`
  const roster=(title,people,cut)=>`<div class="wvTools"><div><small>${title}</small><strong>${people.length-(people.includes(cut)?1:0)}</strong></div>
     <div class="wvPeople">${people.map(c=>marker(c,c===cut)).join('')||'<span>None</span>'}</div></div>`
  return `<div class="wvContract">
    <div class="wvLedgerHead"><div class="eyebrow">${s.method==='sequential'?'Clear, then rotate':'Split the jobs'}</div>
        ${ctx.button('wvChecks','What counts? '+ctx.icon('arrow',16),'plain')}</div>
    <div class="wvOrder"><div>${portrait(p.holder||'Twisted Fate')}<span><small>Hold mid</small><strong>${p.holder||'Group'}</strong></span></div>
      <div class="wvThen"><i></i><b>${p.holder===p.mover?'then':'while'}</b><i></i></div>
      <div>${portrait(p.mover||'Twisted Fate')}<span><small>Rotate</small><strong>${p.mover||'Group'}</strong></span></div></div>
    <div class="wvDemand">
      <div class="eyebrow">If Liquid takes ${s.fourth} · ${pair(row)} for Cloud9</div>
      <div class="wvDuet">${roster('Liquid engage',start,compare?s.second:null)}
      ${roster('Cloud9 peel',guard,null)}</div>
    </div>
    <div class="wvResult" aria-live="polite">
      ${compare?`<strong>Leave ${s.second} open</strong><span>${start.length} vs ${guard.length} · short</span>
        <strong>Ban ${s.second}</strong><span>${opp.tools.start.length} vs ${guard.length} · ${row.works?'covered':'short'}</span>`:
        `<strong>Hardest last pick</strong><span>${opp.last}</span><strong>Peel rule</strong><span>${row.works?'Covered':'Short'}</span>`}
    </div>
  </div>`
}

function clocks(ctx,s){
  const {button,icon}=ctx
  const summary=choice(s)
  const d=s.data
  const active=s.method==='sequential'
  const found=summary.count===1
  const selected=sec(d,s.second)
  if(selected.failures.length){
    return `<div class="eyebrow">Cloud9 banned ${label(s.second)}</div>
      <h2>${s.fourth} <em>gets through.</em></h2>
      <p>${selected.failures.length} of ${d.replies.length} modeled fourth picks leave Cloud9 without an answer. Liquid only needs one.</p>
      <div class="wvInset"><strong>Keep the timing</strong><p>Try the same wave assignment with a different ban.</p></div>
      <div class="wvActions">
        ${button('wvSecond','Ban '+label(summary.safe[0])+' instead '+icon('arrow'),'primary',summary.safe[0])}
        ${button('wvPlay','Play out '+s.fourth,'textlink')}
        ${button('wvSeconds','Compare final bans','textlink')}
      </div>`
  }
  return `<div class="eyebrow">Cloud9’s last ban　/　Turn 16</div>
    <h2>${found?`Only <em>${label(summary.safe[0])}.</em>`:`${summary.count} <em>ban choices.</em>`}</h2>
    <p>${active?'Twisted Fate clears mid before using Destiny.':'Yunara holds mid while Twisted Fate moves.'} Now ${found?'one of '+summary.total+' final bans covers':summary.count+' of '+summary.total+' final bans cover'} every modeled fourth pick.</p>
    <div class="wvInset"><strong>${label(s.second)} banned · ${count(d.replies.length,'reply','replies')}</strong>
      <p>${sec(d,s.second).failures.length?'Liquid still has a counterpick.':s.almost?`Without ${s.second}’s engage, Cloud9 can answer ${s.fourth} with ${activeLine(s).tools.reset.join(' and ')}.`:'Choose Cloud9’s finish after Liquid reveals its fourth pick.'}</p>
    </div>
    <div class="wvActions">${button('wvPlay','Test '+s.fourth+' fourth '+icon('arrow'),'primary')}
      ${button('wvTiming',active?'Try Yunara on the wave':'Try Twisted Fate on both jobs','textlink',active?'yunara_clear':'sequential')}
      ${button('wvSeconds','Compare final bans','textlink')}
    </div>`
}

function failures(ctx,s){
  const failed=s.data.line.answers
  const misses=p=>p.trials.filter(r=>r.reasons.length)
  const best=failed.slice().sort((a,b)=>misses(a).length-misses(b).length).slice(0,5)
  return `<section class="wvLosses">
    <div class="eyebrow">Legal counters　/　${s.fourth} fourth</div>
    <h2>Where the plan <em>fails.</em></h2>
    <p>${failed.length?`For each of ${failed.length} available plans, Liquid has a last pick that breaks it. Inspect the ${best.length} closest finishes.`:'No Cloud9 finish meets the job and availability rules.'}</p>
    <div class="wvPairs">${best.map(r=>ctx.button('wvRow',`<span>${r.pair.map(portrait).join('')}<b>${pair(r)}</b></span><small>${misses(r)[0].last} · ${misses(r).length}/${r.trials.length} fail →</small>`,'plain '+r.mode,r.id)).join('')}</div>
  </section>`
}

function finish(ctx,s){
  const {button,icon}=ctx
  const data=s.data
  const play=activeLine(s)
  const last=finalPick(s)
  const fourth=data.replies.find(r=>r.name===s.fourth)
  const consistent=fourth.required.length===1
  const p=play?.assignments[0]
  const failed=last?.reasons.length
  const ruled=s.ruling?.changed?.length>0
  const quick=interactive(s,play)
  const noneTogether=quick&&data.line.answers.filter(a=>a.works).every(a=>a.past.length===0)
  const denial=ruled&&s.ruling.holds.length===1&&s.ruling.changed.find(c=>play.pair.includes(c))
  if(!play||!play.works){
    return `<div class="eyebrow">Liquid took ${s.fourth}</div><h2>No complete <em>answer.</em></h2>
     <p>${play?`${pair(play)} is available. ${last.last} ${failed?'stops it.':'passes this test, but another last pick breaks the plan.'}`:'No admitted finish remains against this choice.'}</p>
     <div class="wvActions">${button('wvSecond','Ban '+label(choice(s).safe[0])+' instead','primary',choice(s).safe[0])}${button('wvSeconds','Change the final ban','textlink')}${button('wvFind','Return to the forcing ban','textlink')}</div>`
  }
  return `<div class="eyebrow">Liquid took ${s.fourth}　/　Turn 17</div>
    <h2>${ruled?`${s.ruling.holds.length} <em>${s.ruling.holds.length===1?'pair holds.':'pairs hold.'}</em>`:consistent?`${count(fourth.answers,'pair')}.<br><em>One ${top(data,'F',fourth.required[0])?.role==='Jungle'?'jungler':'constant'}.</em>`:`${count(fourth.answers,'answer')} <em>${fourth.answers===1?'remains.':'remain.'}</em>`}</h2>
    <p>${denial?`Take ${denial} to deny Liquid that engage. `:ruled?`Counting ${s.ruling.changed.join(' and ')} as engage. `:consistent?`Each needs ${fourth.required[0]}. `:''}${p.mode==='side'?`${noneTogether&&!ruled?'None of these pairs appeared in Cloud9’s earlier games. ':'Send '+p.solo+' top. '}${p.holder===p.mover?p.holder+' clears mid, then moves.':p.holder+' holds mid while '+p.mover+' rotates.'}`:'Group five toward lower river. Keep one engage in reserve.'}</p>
    <div class="wvInspect">
      ${button('wvPairs',`<span><small>Cloud9 · 18–19</small><b>${pair(play)}</b></span>${icon('down',17)}`,'plain')}
      ${button('wvLasts',`<span><small>Liquid · 20${quick?`<span class="srOnly"> · ${play.trials.length} choices</span>`:` · ${play.trials.length} choices`}</small><b>${last.last}</b></span>${icon('down',17)}`,'plain')}
    </div>
    ${quick?topSwitches(ctx,s):''}
    <div class="wvActions">
      ${p.mode==='side'&&p.mover==='Twisted Fate'?button('wvDrill','Test the timing '+icon('arrow'),'primary'):button('wvRow','Inspect the finish '+icon('arrow'),'primary',play.id)}
      ${quick?'':testable(play)?button('wvDuel',ruled?'Review their engage':'Can their top force a fight?','textlink'):button('wvStress','Challenge the assumptions','textlink')}
      ${contactReady(s)?button('wvOcean','See the actual river setup','textlink'):button('wvPicks','Try another fourth pick','textlink')}
    </div>`
}

function recordGrid(ctx,d){
  const {date}=ctx
  return `<div class="eyebrow">Observed · through turn 14</div>
  <p>Series locks remove all ten picks from each earlier game. Bans reset. Cloud9 had first selection on red side.</p>
  <h3>${d.locked.length} champions unavailable</h3>
  <div class="wvCluster">${d.locked.map(c=>`<span>${portrait(c)}${c}</span>`).join('')}</div>
  <h3>Order of play</h3>
  ${formatRows(['Turn','Side','Action','Champion'],d.prefix.map((c,i)=>[num(i+1),ctx.M.seats[i]==='F'?'Cloud9':d.opponent,ctx.M.picks.includes(i)?'Pick':'Ban',c]))}
  <p>Evidence cuts off before ${date(d.cutoff)} UTC. The interpretation of each job is a staff assumption.</p>
  ${ctx.button('wvActual','See the recorded finish →','primary')}`
}

function actual(ctx,d,result){
  const game=ctx.M.cases.find(g=>g.id===d.id)
  const [a,b,c,e,f,g]=result
  return `<div class="eyebrow">Observed · turns 15–20 · game ${game.game}</div>
    <h3>Liquid banned ${a}.</h3>
    <p>Cloud9 banned ${b}. Liquid took <strong>${c}</strong> fourth, Cloud9 chose <strong>${e} + ${f}</strong> and Liquid closed with <strong>${g}</strong>.</p>
    <p>The match study freezes every action through Renekton. Later bans and picks in the experiment are hypothetical. The draft cannot establish how a different line would have played out.</p>
    ${videoLink(game)}<div class="row">${ctx.button('wvOcean','Review Ocean Drake · 13:17 →','primary')}</div>
    <div class="row">${link('https://sightstonestats.com/matches/167650/c9-vs-tl-lcs-2026-spring-playoffs-round-3/game/3','Game record')}${ctx.button('wvLab','Open turn 17 in Draft lab','primary',d.id)}</div>`
}

function signals(ctx,s){
  const d=s.studies.default
  const {button}=ctx
  return `<div class="eyebrow">Last two bans　/　Model assumptions</div>
    <h3>What counts as an answer?</h3>
    <p>After the first 14 actual turns, Liquid bans one champion, Cloud9 bans one and Liquid picks fourth. Cloud9 can now pick two. A finish has to work on paper against every available last pick by Liquid.</p>
    <div class="wvDef"><b>A　River collapse</b><p>Two ways to start and a zoning tool. Demand more starts than their disengages, or more dive threats than their frontliners.</p>
    <b>B　Side pressure</b><p>One solo threat top, a wave holder and a rotator. Each tagged enemy engage needs a disengage tool among the four. This is the peel rule. The solo player cannot help.</p></div>
    <h3>Who can play what?</h3>
    <p>Use the last reported lineup before ${ctx.date(d.cutoff)} UTC. Require one earlier player start in role. For unrevealed champions require two earlier team picks for Cloud9, one for Liquid. That leaves ${d.own} Cloud9 and ${d.enemy} opposing pairs after turn 14.</p>
    <p>Check each champion in a remaining pair as a distinct ban. “Other” groups bans with the same zero effect. A ban leaving no modeled enemy finish earns no credit. Each fourth pick must leave at least one last pick after Cloud9 responds.</p>
    <p>These are role and ability assumptions. The test counts tools, ignores range and cooldowns and gives no estimate of a win. Neither wave assignment has been timed here.</p>
    <div class="row">${button('wvChecks','Inspect the abilities','primary')}${button('wvAudit','All openings')}${button('wvHistory','Game record')}</div>`
}

const abilities=[
  ['Neeko','Neeko','Pop Blossom','An area knock-up can start the fight.'],
  ['Wukong','MonkeyKing','Cyclone','Count him once even if he casts twice.'],
  ['Gragas','Gragas','Explosive Cask','Displacement can force first contact. Try withholding that credit.'],
  ['Xin Zhao','XinZhao','Crescent Guard','A challenged target can stay in. Remove the peel credit to test it.'],
  ['Lulu','Lulu','Wild Growth','An ally can knock up nearby attackers. That requires contact range.'],
  ['Twisted Fate','TwistedFate','Destiny','The same player must have time to clear mid, leave and arrive.'],
  ['Yunara','Yunara','Cultivation of Spirit','Can empowered attacks finish this wave on schedule?'],
  ['Jax','Jax','Counter Strike','The default calls him a duelist. Try counting his stun as an engage.'],
  ['Ambessa','Ambessa','Public Execution','If the target is reachable, the suppression could open a fight.']
]
function kit(ctx){
  return `<div class="eyebrow">Patch 16.11.1 · Riot Data Dragon</div><h3>What the tags assume</h3>
    <p>Credit one tool per tagged champion for a job. The team can contest the tag. A spell description alone cannot tell us that the tool is ready or in range.</p>
    <div class="wvAbilities">${abilities.map(([champ,id,name,desc])=>`<div>${portrait(champ)}<span><b>${champ}</b> · ${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/'+id+'.json',name)}<small>${desc}</small></span></div>`).join('')}</div>
    <div class="row">${ctx.button('wvStress','Run sensitivity tests →','primary')}${ctx.button('wvRules','Draft rules')}</div>`
}

function listBans(ctx,s,first){
  const d=s.data||s.studies.default
  const choices=first?s.studies.default.choices:d.final
  const ordered=choices.slice().sort(first?(a,b)=>a.name.localeCompare(b.name):(a,b)=>a.failures.length-b.failures.length||a.name.localeCompare(b.name))
  const before=!s.phase&&first
  return `<div class="eyebrow">${first?'Team Liquid · turn 15':'Cloud9 · turn 16 after '+label(s.first)}</div>
    <p>${before?'Choose a Liquid ban. Each name shows one Cloud9 player’s earlier starts in that role.':first?'Each count shows how many final bans cover every fourth pick.':'Choose Cloud9’s last ban. Each count shows the fourth picks that leave Cloud9 no answer.'} “Other” combines bans outside the remaining pairs, such as ${d.witnesses.join(' or ')}.</p>
    <div class="wvPicker">
    ${ordered.map(r=>option(ctx,first?'wvFirst':'wvSecond',r.name,first?
        before?(top(d,'F',r.name)?top(d,'F',r.name).player+' · '+count(top(d,'F',r.name).starts,'prior start'):'Outside the Cloud9 pool'):count(r.count,'covering ban'):
        r.failures.length?count(r.failures.length,'gap')+' · '+r.failures.slice(0,2).join(', '):'All '+r.fourths+' picks covered')).join('')}</div>`
}

function replyChoices(ctx,s){
  return `<div class="eyebrow">Liquid · turn 17　/　${s.data.replies.length} choices</div>
    <p>One answer is one Cloud9 pair and map plan that passes against every modeled last pick. Choose a fourth pick to inspect the surviving line.</p>
    <div class="wvPicker">${pickRows(s.data).map(r=>option(ctx,'wvFourth',r.name,
      count(r.answers,'answer')+' · '+(r.required.length?'needs '+r.required.join(' and '):r.modes.map(k=>k==='side'?'side':'river').join(' / ')||'uncovered'))).join('')}</div>`
}
function routeChoices(ctx,s,mode){
  const d=s.data||s.studies.default
  const menu=d.inventory.filter(p=>!mode||p.mode===mode)
  const brief=d.line?.answers
  const choose=p=>brief?.some(r=>r.id===p.id&&r.works)&&s.phase===3?'wvPair':'wvRow'
  return `<div class="eyebrow">${mode?names[mode]:'Both map plans'} · ${count(menu.length,'finish','finishes')}</div>
    <p>${s.ruling?'Changing the pair restores the original engage tags. ':''}${brief?'Select a passing pair to put it on the map, or inspect why one falls short.':'Every listed pair can fill the roles and required jobs before the last two bans. Both teams still have two picks left.'}</p>
    <div class="wvPairs">${menu.slice().sort((a,b)=>Number(choose(a)!=='wvPair')-Number(choose(b)!=='wvPair')).map(p=>{
      const a=brief?.find(x=>x.id===p.id)
      const note=d.line?.denied.find(x=>x.id===p.id)
      const status=note?note.by?'Out · '+note.by:'No enemy last pick':a?a.works?'Passes · '+count(a.trials.length,'reply','replies'):'Fails · '+a.trials[0].last:names[p.mode]
      return ctx.button(choose(p),`<span>${p.pair.map(portrait).join('')}<b>${pair(p)}</b></span><small>${status} →</small>`,'plain '+p.mode,p.id)
    }).join('')}</div>`
}

function matchups(ctx,s){
  const a=activeLine(s)
  return `<div class="eyebrow">Liquid · turn 20</div>
   <p>${pair(a)} · ${count(a.trials.length,'model reply','model replies')}. Every remaining reply must pass. Pick one to set the practice matchup.</p>
   <div class="wvPicker">${a.trials.map(t=>option(ctx,'wvLast',t.last,a.mode==='side'?
     count(t.tools.start.length,'engage')+' · '+(t.reasons.length?'fails':'covered'):t.reasons.length?'Stops river':'River holds')).join('')}</div>`
}

function person(ctx,d,seat,c,role){
  const info=d.history[c]?.[seat]?.find(h=>h.role===role)
  if(!info)return ''
  return `<details class="wvPersonNote"><summary>${glyph(c)} ${c} · ${info.player} ${role.toLowerCase()} · ${count(info.starts,'prior start')}</summary>
    ${info.games.length?info.games.map(g=>`<p>${ctx.date(g.at)} · vs ${g.vs}, game ${g.game} · pick ${g.order}</p>`).join(''):'<p>No earlier games under these filters.</p>'}</details>`
}
function rowStudy(ctx,s,id){
  const d=s.data||s.studies.default
  const p=d.inventory.find(p=>p.id===id)
  const opt=p.assignments[0]
  const live=d.line?.answers.find(a=>a.id===id)
  const denial=d.line?.denied.find(a=>a.id===id)
  const trial=live?.trials[0]
  return `<div class="eyebrow">${names[p.mode]} · ${count(p.assignments.length,'job assignment')}</div>
   <h3>${pair(p)}</h3>
   <p>${opt.mode==='side'?`${opt.solo} on side. ${opt.holder} holds mid. ${opt.mover} rotates.`:'Group in river with two starts and a zoning tool.'}</p>
   ${denial?`<p><strong>${denial.by?denial.by+' is already taken or banned.':'This leaves no supported last pick for Liquid.'}</strong></p>`:''}
   ${live?`<p><strong>${live.works?'Passes every remaining last pick.':'Fails against '+trial.last+'.'}</strong> ${p.mode==='side'?
     `The four can disengage with ${live.tools.reset.join(' and ')||'no tagged champion'}. Liquid can start with ${trial.tools.start.join(', ')||'no tagged champion'}.`:
     `Starts ${live.tools.start.length} versus ${trial.tools.reset.length} resets. Reach ${live.tools.reach.length} versus ${trial.tools.anchor.length} anchors.`}</p>
     ${formatRows(['Last pick','Starts','Resets','Anchors','Result'],live.trials.map(t=>[t.last,t.tools.start.length,t.tools.reset.length,t.tools.anchor.length,t.reasons.length?'Miss':'Pass']))}
     <p>${count(live.past.length,'earlier Cloud9 game')} with both closing champions. The search requires role evidence separately for each player.</p>`:''}
   <h3>Cloud9 before ${ctx.date(d.cutoff)}</h3>
   ${ctx.M.roles.map(r=>person(ctx,d,'F',opt.mapping[r],r)).join('')}
   ${trial?`<h3>Example opposition</h3>${ctx.M.roles.map(r=>person(ctx,d,'S',trial.enemy[r],r)).join('')}`:''}
   <div class="row">${ctx.button('wvChecks','Check the tags','primary')}${ctx.button('wvRules','Draft rules')}</div>`
}

function robustness(ctx,tests){
  const {button}=ctx
  return `<div class="eyebrow">Same opening · after the Annie ban</div>
   <h3>What would you dispute?</h3>
   <p>Start from Twisted Fate clearing and then moving. Change one judgment and repeat the search. A last ban counts only if it covers every modeled fourth pick.</p>
   <div class="wvSensitivity">${tests.map(({key,count,first,examples,opposing})=>{
      const [name,why]=methods[key]
      return `<div class="${count?'':'lost'}"><div><strong>${name}</strong><p>${why}</p>
        <small>${first==='Other'?'Annie acts like an outside ban. ':''}${count===1?'Ban '+examples[0]+' · ':''}${opposing} Liquid pairs after turn 14.</small></div>
        ${button('wvVariant',count?count+' '+(count===1?'ban':'bans')+' →':'No reply →','textlink',key)}</div>`
    }).join('')}</div>
    <p>Every result describes the stated rule. Judging whether a spell is available at that instant takes a scrim.</p>`
}

function variation(ctx,test){
  const {d,first,second,fourth}=test
  const result=record(d,first)
  const hits=d.line.answers.filter(r=>r.works)
  const failed=d.line.answers.filter(r=>!r.works)
  const nearest=failed.slice().sort((a,b)=>a.trials.filter(t=>t.reasons.length).length-b.trials.filter(t=>t.reasons.length).length)[0]
  return `<div class="eyebrow">Sensitivity　/　${methods[d.key][0]}</div>
   <p>${methods[d.key][1]}</p>
   <h3>${result.count?count(result.count,'covering final ban'):'No covering ban.'}</h3>
   <p>${first==='Other'?'Annie no longer enters any modeled pair and acts like Other. ':''}Liquid bans Annie. Cloud9 bans ${label(second)}. Liquid takes ${fourth}.</p>
   <p>${hits.length?`<strong>${count(hits.length,'passing finish','passing finishes')}.</strong> ${hits.slice(0,6).map(pair).join(' · ')}${hits.length>6?' …':''}`:
      'No passing finish against this fourth pick.'}</p>
   ${nearest?`<p>${pair(nearest)} falls short into ${nearest.trials[0].last}. ${nearest.trials[0].reasons.includes('duel')?'The opponent can answer the side threat.':nearest.mode==='side'?`${nearest.tools.reset.length} disengage tools face ${nearest.trials[0].tools.start.length} starts.`:'The river tests fail.'}</p>`:''}
   ${hits.length?Object.entries(hits[0].assignments[0].mapping).filter(([,c])=>hits[0].pair.includes(c)).map(([r,c])=>person(ctx,d,'F',c,r)).join(''):''}
   <div class="row">${ctx.button('wvStress','All sensitivities','primary')}${ctx.button('wvChecks','Ability sources')}</div>`
}

function auditPage(ctx,data){
  const changed=data.rows.filter(r=>r.default.force!==r.sequential.force)
  const wins=changed.filter(r=>r.sequential.force)
  const rows=data.rows.filter(r=>!r.default.reason)
  return `<div class="eyebrow">Retrospective · ${data.total} first-selection openings</div>
   <h3>How often does timing change the answer?</h3>
   <p>${rows.length} of ${data.total} Cloud9 openings have a legal five for both teams under these role gates. A covered opening needs a Cloud9 ban for every opposing ban, then a finish for every opposing fourth pick.</p>
   ${formatRows(['Rule','Covered','Series','No lineups'],modeOrder.map(k=>{
     const x=data.totals[k];return [methods[k][0],x.answered+' / '+data.total,x.series,x.unsolved]
   }))}
   <p>Staggering the jobs changes ${count(changed.length,'opening')}. ${wins.map(r=>ctx.date(r.date)+' vs '+r.opponent+', game '+r.game).join(' · ')}. We chose the June replay after inspection. The exercise cannot establish what either team intended or what would have won.</p>
   ${formatRows(['Replay','Split','Wider C9','Stagger','Yunara'],rows.map(r=>[
      ctx.button('wvLab',ctx.date(r.date)+' · '+r.opponent+' G'+r.game+' →','textlink',r.id),
      ...modeOrder.map(k=>r[k].reason?'Unknown':r[k].force?'Covered':r[k].failures+' gap'+(r[k].failures===1?'':'s'))
   ]))}
   <p>Choose a replay to open its turn 17 in Draft lab. That lab uses a separate five-check comparison. A gap here counts an opposing ban without a covering response.</p>`
}

export function matchStudy(host){
  const {api,show,render,close,context,active,focusHeading,fail}=host
  let s=initial(),pending,busy=false,checks,results,attempts,dispute,jump,priorView
  const root=document.getElementById('main')
  for(const type of ['pointerover','pointerout','focusin','focusout']){
    root.addEventListener(type,event=>{
      const tile=event.target.closest?.('.wvCandidate')
      if(!tile||tile.contains(event.relatedTarget)||event.pointerType==='touch')return
      const selected=type.endsWith('out')?'':tile.dataset.val
      peek(root,s.studies.default,selected)
    })
  }
  const fetchData=(variant,first,second,fourth)=>api('wave',{variant,first,second,fourth})
  async function load(k){
    return s.studies[k]??=(await fetchData(k))
  }
  function startStudy(){
    if(pending)return pending
    pending=load('default').then(()=>{if(active())render()}).catch(error=>{pending=null;fail(error)})
    return pending
  }
  function display(title,content,wide=false){
    if(active())show(title,content,wide)
  }
  function paint(move=false){
    if(!active())return
    render()
    if(move){
      host.notify()
      const target=document.querySelector('.wvPaper h2,.wvNotebook h2,.ocHead h1')
      if(target)focusHeading(target)
      const pane=document.querySelector('.wvMain,.wvNotebook')
      if(innerWidth<=800&&pane)pane.scrollIntoView({block:'start',behavior:'instant'})
      else if(scrollY>95)window.scrollTo(0,0)
    }
  }
  function view(){
    if(!s.studies.default){
      startStudy()
      return '<p class="load">Solving the last two bans…</p>'
    }
    if(location.hash==='#wave/flex'&&!s.shortcut){
      if(!jump)openShortcut()
      return '<p class="load" role="status">Checking the Gragas role, both bans and every reply…</p>'
    }
    const ctx=context()
    const {button,icon}=ctx
    if(s.lens==='film')return playedFilm(ctx,s)
    if(s.lens==='call')return callSheet(ctx,s)
    const inBook=s.phase===4
    const reserve=s.lens==='reserve'
    const opposing=s.lens==='counter'
    const right=[start,afterBan,clocks,opposing?counterDecision:reserve?reserveDecision:s.proof?proofDecision:finish]
    const noPass=s.phase===3&&!activeLine(s)?.works
    const art=[baseMap,railChart,contrast,opposing?counterFigure:reserve?reserveFigure:s.proof?proofFigure:noPass?failures:baseMap]
    const focus=opposing?' mxStudy':reserve?' rcStudy':s.proof?' prStudy':s.phase===3&&interactive(s,activeLine(s))?' prQuick':''
    return `<article class="waveStudy">
      ${mast(ctx,s)}
      ${inBook?attempts.page(ctx):`<div class="wvMain step${s.phase}${focus}">
       <div class="wvStage">
         ${art[s.phase](ctx,s)}
         <div class="wvLegendBar">
           ${opposing?button('wvContext','Model · how we got here '+icon('arrow',15),'plain'):`<span>${reserve?'Model · Annie and Jax banned':s.proof?'Model · fixed Liquid picks':s.phase===0||s.phase===3&&!noPass?(s.layer===1?'Riot map 11':s.layer===2?'Overhead model':'Terrain model')+' · proposed routes':'Model · first 14 actions observed'}</span>`}
           ${s.fromPrep?button('wvReturn',icon('back',15)+' Back to plans','plain'):s.phase?button('wvBack',icon('back',15)+' Back','plain'):button('wvRules','How the two plans work '+icon('arrow',15),'plain')}
         </div>
       </div>
       <section class="wvPaper" aria-label="Coaching decision">
         ${right[s.phase](ctx,s)}
       </section>
      </div>
      ${timeline(ctx,s)}`}
      <div class="wvFoot">
        ${button('wvActual','Reveal the played draft '+icon('arrow',15),'textlink')}
        ${!s.phase?`<a href="#wave/flex" class="mxShortcut">Play the Gragas flex ${icon('arrow',15)}</a>`:opposing?`<a href="#may" class="mxShortcut">Reverse the seats · Gnar ${icon('arrow',15)}</a>`:''}
        ${s.phase&&!s.reserve&&!contactReady(s)?button('wvOcean','Ocean Drake · 13:17 '+icon('arrow',15),'plain'):''}
        ${s.phase===3&&!s.proof?button('wvPartners','Take their partners? '+icon('arrow',15),'textlink'):''}
        ${button('wvAudit','Check all 43 openings','plain')}
        ${button('wvStress','Change a rule','plain')}
        ${button('wvLab','Open Draft lab '+icon('arrow',15),'plain',s.studies.default.id)}
      </div>
      ${nextStudies(ctx)}
      <footer><span>MĒTIS　 /　 Match study</span>${button('about','Sources & assumptions　↗','plain')}</footer>
    </article>${inBook?attempts.sheet():''}`
  }

  // A standalone entry uses the same endpoints and constraints as the
  // longer walk. A late response cannot overwrite a different navigation.
  async function openShortcut(){
    const token=jump={}
    try{
      const next={...initial(),studies:s.studies,layer:s.layer,...await buildDecision('Annie','sequential',3,'Gragas','Wukong')}
      const ruling=await checkTops(next,3,fetchData)
      if(ruling.all.length||next.second!=='Gragas'||next.fourth!=='Wukong')throw Error('The archived line has changed. Check the ban and roles again.')
      next.ruling=ruling
      const [proof,reserve]=await Promise.all([
        precommit(api,ruling.variant,next.second),
        api('wave-salvage',{variant:ruling.variant,permit:true,reset:true,start:true}).then(r=>choose(r,0))
      ])
      Object.assign(next,{proof,reserve})
      const objection=await counter(api,next)
      if(jump!==token||location.hash!=='#wave/flex')return
      priorView=s
      s={...next,lens:'counter',counter:objection,shortcut:true}
      paint(true)
    }catch(error){
      if(jump!==token||location.hash!=='#wave/flex')return
      history.replaceState(null,'','#wave')
      paint()
      fail(error)
    }finally{
      if(jump===token)jump=null
    }
  }
  function leaveShortcut(){
    if(location.hash==='#wave/flex')return
    jump=null
    if(s.shortcut&&priorView)s=priorView
    priorView=null
  }

  // Pick a legal witness without consulting the recorded suffix. Prefer the
  // same last ban on both sides of the timing experiment to isolate its effect.
  async function buildDecision(first,key,phase,requestedBan=null,requestedPick=null){
    const [d,late]=await Promise.all([load(key),load('sequential')])
    const a=record(d,first)
    if(!a)throw Error('That ban belongs to another pool. Reopen the study.')
    const options=await fetchData(key,first)
    const preferred=a.safe.length?a.safe:record(late,first)?.safe||[]
    const second=[requestedBan,...preferred,'Other',options.final[0].name].find(name=>options.final.some(c=>name===c.name))
    const table=await fetchData(key,first,second)
    const fourth=table.replies.find(p=>p.name===requestedPick)?.name||pickRows(table)[0].name
    const data=await fetchData(key,first,second,fourth)
    let almost
    if(phase===2&&second!=='Other'&&sec(data,'Other')?.failures.includes(fourth)){
      almost=await fetchData(key,first,'Other',fourth)
    }
    return {phase,method:key,first,second,fourth,data,index:null,last:'',almost,ruling:null,proof:null,ruleAnchor:null,reserve:null,counter:null,call:null,lens:null,bits:split,angle:0,fromPrep:false}
  }
  async function decide(...args){
    Object.assign(s,await buildDecision(...args))
    close()
    paint(true)
  }

  // The shared book chooses a *specific* job and position for every
  // pick. Do not silently substitute the locally cheapest pair.
  async function rehearse({variant,first,second,fourth,last,card},current){
    const [next]=await Promise.all([buildDecision(first,variant,3,second,fourth),load('default')])
    if(!current())return
    const answer=next.data.line.answers.find(a=>a.id===card.route)
    const job=answer?.assignments[0]
    const valid=next.second===second&&next.fourth===fourth&&answer?.works&&
      answer.trials.some(t=>t.last===last&&!t.reasons.length)&&
      job&&['mode','holder','mover','solo'].every(k=>job[k]===card[k])&&
      Object.keys(job.mapping).every(r=>job.mapping[r]===card.mapping[r])
    if(!valid)throw Error('The staff sheet and the matchup disagree. Reopen your selected menu.')
    Object.assign(s,next,{index:answer.id,last,fromPrep:true})
    close()
    location.hash='wave'
  }

  async function sensitivities(){
    if(!checks){
      const keys=Object.keys(methods).filter(k=>!['yunara_clear','lower_team_gate'].includes(k))
      checks=await Promise.all(keys.map(async key=>{
        const data=await load(key)
        const first=record(data,'Annie')?'Annie':'Other'
        const decision=record(data,first)
        return {key,first,count:decision.count,examples:decision.safe,opposing:data.enemy}
      }))
    }
    display('Challenge the assumptions',robustness(context(),checks),true)
  }

  // Preserve the coach’s actual choices across a temporary denial, even
  // when the strongest reply under the new assumption changes the pair.
  async function credit(bits){
    const trial=await checkTops(s,bits,fetchData)
    const anchor=s.ruleAnchor||{index:activeLine(s).id,last:finalPick(s).last}
    let proof=null,move
    if(trial.holds.length){
      move=trial.holds.find(p=>p.base.id===anchor.index)||trial.holds[0]
    }else if((bits&2)&&!trial.all.length&&s.first==='Annie'&&s.second==='Gragas'&&s.fourth==='Wukong'){
      proof=await precommit(api,trial.variant,s.second)
    }else{
      dispute=trial
      display('Can their top force a fight?',topPanel(context(),s,dispute),true)
      return
    }
    if(move){
      s.index=move.base.id
      s.last=move.trials.some(t=>t.last===anchor.last)?anchor.last:''
    }
    const changedView=!!s.proof!==!!proof
    Object.assign(s,{ruling:bits?trial:null,proof,ruleAnchor:bits?anchor:null,call:null})
    close()
    paint(changedView)
  }

  async function act(key,value){
    if(busy)return
    if(key.startsWith('wvLog'))return attempts?.act(key,value,context())
    busy=true
    const main=document.getElementById('main')
    main.setAttribute('aria-busy','true')
    const wait=setTimeout(()=>{if(active())document.body.classList.add('busy')},180)
    const ctx=context()
    const d=s.studies.default
    try{
      if(s.shortcut&&['wvBack','wvReset','wvFirst'].includes(key)){
        history.replaceState(null,'','#wave')
        priorView=null
        s.shortcut=false
      }
      switch(key){
        case 'wvContext':display('How we got here',assumptions(ctx,s));break
        case 'wvMap':s.layer=+value;paint();break
        case 'wvHistory':display('The first 14 turns',recordGrid(ctx,d));break
        case 'wvActual':{
          const r=await api('wave-record',{id:d.id})
          display('The actual finish',actual(ctx,d,r.actions));break
        }
        case 'wvLab':close();await host.open(+value);break
        case 'wvAudit':
          if(!results){
            display('Across the archive','<p role="status">Checking all first-selection games under four rules…</p>',true)
            results=await api('wave-audit')
            if(!document.querySelector('dialog[open] #dialogTitle')?.textContent.includes('Across the archive'))break
          }
          display('Across the archive',auditPage(ctx,results),true);break
        case 'wvRules':display('Draft rules',signals(ctx,s));break
        case 'wvChecks':display('Ability evidence',kit(ctx));break
        case 'wvStress':await sensitivities();break
        case 'wvVariant':{
          const study=checks.find(r=>r.key===value)
          const first=study.first
          const options=await fetchData(value,first)
          const second=(sec(options,'Gragas')?'Gragas':options.final[0].name)
          const replies=await fetchData(value,first,second)
          const fourth=replies.replies.find(r=>r.name==='Wukong')?.name||pickRows(replies)[0].name
          const response=await fetchData(value,first,second,fourth)
          display('A different rule',variation(ctx,{d:response,first,second,fourth}))
          break
        }
        case 'wvPartners':host.partners({wave:{variant:s.method,first:s.first,second:s.second,fourth:s.fourth,extra:s.ruling?.changed||[]}});break
        case 'wvReset':close();s={...initial(),studies:s.studies,layer:s.layer};paint(true);break
        case 'wvReturn':location.hash='prep';break
        case 'wvBack':
          close()
          if(s.phase===4){s.phase=3;if(s.reserve)s.lens='reserve';paint(true)}
          else if(s.counter){s.lens='reserve';s.counter=null;paint(true)}
          else if(s.reserve){s.reserve=null;s.lens=null;paint(true)}
          else if(s.proof){await credit(0);break}
          else if(s.phase===3)await decide(s.first,s.method,modeOrder.slice(2).includes(s.method)?2:1,s.second,s.fourth)
          else if(s.phase===2)await decide(s.first,'default',1)
          else {s={...initial(),studies:s.studies,layer:s.layer};paint(true)}
          break
        case 'wvFind':await decide(d.breaks[0]||d.choices.slice().sort((a,b)=>a.count-b.count)[0].name,'default',1);break
        case 'wvFirst':await decide(value,'default',1);break
        case 'wvFirsts':display('All Liquid bans',listBans(ctx,s,true),true);break
        case 'wvSeconds':display('Cloud9’s last ban',listBans(ctx,s,false),true);break
        case 'wvPicks':display('Liquid’s fourth pick',replyChoices(ctx,s),true);break
        case 'wvSecond':await decide(s.first,s.method,s.phase,value);break
        case 'wvFourth':await decide(s.first,s.method,s.phase===1?1:3,s.second,value);break
        case 'wvTiming':await decide(s.first,value,2);break
        case 'wvWide':await decide(s.first,s.method==='lower_team_gate'?'default':'lower_team_gate',1);break
        case 'wvPlay':await decide(s.first,s.method,3,s.second,s.fourth);break
        case 'wvRoute':case 'wvPairs':
          display('Possible finishes',routeChoices(ctx,s,key==='wvRoute'?+value?'side':'river':null),false);break
        case 'wvPair':
          if(s.ruling){host.notify('The new pair uses the original engage tags.');s.ruling=null}
          s.index=+value;s.last='';s.call=null;s.ruleAnchor=null;s.proof=null;close();paint();break
        case 'wvLasts':display('Last counterpick',matchups(ctx,s),true);break
        case 'wvLast':s.last=value;s.call=null;close();paint();break
        case 'wvRow':display('Inspect a finish',rowStudy(ctx,s,+value));break
        case 'wvCredit':await credit(value==='reset'?0:(s.ruling?.bits||0)^(1<<Number(value)));break
        case 'wvApplyTest':await credit(dispute.bits);break
        case 'wvOppose':
          s.counter=await counter(api,s,value||'Gragas')
          s.lens='counter'
          close();paint(true);break
        case 'wvVeto':
          s.counter=await counter(api,s,s.counter.r.name,value)
          close();paint(true);break
        case 'wvJobs':display('Contest an ability',vetoPanel(ctx,s));break
        case 'wvOld':display('Older player records',oldGames(ctx,s));break
        case 'wvBreadth':
          display('One role for Liquid',breadth(ctx,s,await api('wave-counter',{variant:s.ruling.variant,tiers:true})),true);break
        case 'wvAnswers':display('Every remaining last pick',answers(ctx,s),true);break
        case 'wvAllPairs':display('Cloud9’s possible finishes',allPairs(ctx,s),true);break
        case 'wvProofNote':display('Scout brief',scoutNote(ctx,s),true);break
        case 'wvSaveCounter':host.save('metis-liquid-response.txt',saveNote(s));break
        case 'wvLock':
          if(!s.counter.r.rows[+value])throw Error('Choose an available pair.')
          s.counter={...s.counter,index:+value};close();paint(true);break
        case 'wvRevealRole':
          s.counter=revealRole(s.counter,value);close();paint(true);break
        case 'wvReserve':
          s.reserve=await grant(api,s)
          s.lens='reserve';close();paint(true);break
        case 'wvTryGrant':case 'wvGrant':{
          const next=await grant(api,s,value)
          const change=s.reserve.covered!==next.covered
          s.reserve=next
          close();paint(change);break
        }
        case 'wvTrials':display('After the Jax ban',trials(ctx,s),true);break
        case 'wvBranch':display(value+' fourth',fourthProof(ctx,s,value),true);break
        case 'wvSelectDrill':case 'wvPin':
          if(key==='wvPin')s.reserve=choose(s.reserve,+value,s.reserve.last)
          display('Hold the draft fixed',drillPicker(ctx,s),true);break
        case 'wvDrillLast':
          s.reserve=choose(s.reserve,s.reserve.which,value)
          close();paint(true);break
        case 'wvRunGrant':
          attempts=notebook(host,timingCase(s))
          s.phase=4;s.lens=null
          close();paint(true);break
        case 'wvLedgerPairs':display('All role-complete pairs',ledgerPairs(ctx,s),true);break
        case 'wvScriptBook':display('Can Cloud9 ban its way out?',scriptBook(ctx,s),true);break
        case 'wvTryBan':{
          s.proof=await precommit(api,s.ruling.variant,value)
          close();paint(true);break
        }
        case 'wvDuel':case 'wvToggleTop':{
          const bits=key==='wvDuel'?s.ruling?.bits||0:value==='reset'?0:dispute.bits^(1<<Number(value))
          dispute=await checkTops(s,bits,fetchData)
          display('Can their top force a fight?',topPanel(ctx,s,dispute),true)
          break
        }
        case 'wvAdopt':{
          const plan=dispute.holds.find(p=>p.base.id===+value)
          if(!plan)throw Error('Select a pair that passes the revised peel test.')
          s.index=plan.base.id;s.last=''
          s.ruling=dispute.bits?dispute:null;s.call=null;s.proof=null;s.ruleAnchor=null
          close();paint(true);break
        }
        case 'wvFlip':{
          const alt=s.method==='sequential'?'yunara_clear':'sequential'
          await load(alt)
          const data=await fetchData(alt,s.first,s.second,s.fourth)
          const a=activeLine(s)
          const move=data.line.answers.find(r=>r.works&&pair(r)===pair(a)&&r.mode===a.mode)
          if(!move)throw Error('This pair does not cover all last picks with that timing.')
          const next={...s,method:alt,data,index:move.id,call:null,ruleAnchor:null}
          if(s.ruling){
            next.ruling=await checkTops(next,s.ruling.bits,fetchData)
            if(!next.ruling.holds.some(r=>r.base.id===move.id))throw Error('The alternate clear does not hold with these engage credits.')
          }
          Object.assign(s,next)
          paint()
          break
        }
        case 'wvOcean':s.lens='film';s.frame=5;close();paint(true);break
        case 'wvFrame':s.frame=+value;paint();break
        case 'wvExitLens':s.lens=null;close();paint(true);break
        case 'wvFootage':display('Broadcast notes',filmSources(),true);break
        case 'wvSetLine':
          await decide(d.breaks[0],'sequential',3,null,'Wukong')
          if(contactReady(s)){s.lens='call';paint(true)}
          break
        case 'wvCover':s.lens='call';close();paint(true);break
        case 'wvPermit':s.bits^=+value;paint();break
        case 'wvAngle':s.angle=+value;paint();break
        case 'wvPosture':case 'wvRepair':s.bits=+value;close();paint();break
        case 'wvCase':display('The early call',callNotes(ctx,s));break
        case 'wvUnbind':case 'wvBind':case 'wvDrill':{
          const plan=key==='wvBind'?{...contact(s.bits),angle:s.angle}:key==='wvUnbind'?null:s.call
          if(plan&&(!contactReady(s)||plan.kind==='stop'))throw Error('Review your assignments before booking a test.')
          const a=activeLine(s)
          const alt=s.method==='sequential'?'yunara_clear':'sequential'
          const match=await fetchData(alt,s.first,s.second,s.fourth)
          const other=match.line.answers.find(r=>r.works&&pair(r)===pair(a)&&r.mode===a.mode)
          if(!other)throw Error('No matching wave assignment for this lineup.')
          attempts=notebook(host,{d:s.data,play:a,alternative:other,possible:contactReady(s),plan,changed:s.ruling?.changed||[],last:finalPick(s),fourth:s.fourth,first:s.first,second:s.second})
          s.call=plan;s.lens=null;s.phase=4;paint(true);break
        }
        default:throw Error('Unknown study interaction.')
      }
    }finally{
      clearTimeout(wait)
      document.body.classList.remove('busy')
      main.removeAttribute('aria-busy')
      busy=false
    }
  }
  return {start:startStudy,view,act,rehearse,leaveShortcut}
}
