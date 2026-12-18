// A staff exercise, independent of the observed game and of the controlled pair.
// A draw prescribes the test. Only manually reviewed footage can score it.
import {callText} from './contact.js'
import {link} from './proof.js'

const sessions=new Map()
const names=['River','Jungle']
const when={early:'Before clear',late:'After clear'}
const cues={vision:'Direct sight',spell:'Identifying spell',destiny:'Destiny reveal',none:'No reliable cue'}
const exits={clear:'Both groups escaped',caught:'Someone caught',uncertain:'Unclear on film'}
const reasons={missing:'No defending POV',trigger:'Wrong trigger or wave',route:'Entry script changed',stopped:'Drill interrupted'}
const responses={river:'Call river',jungle:'Call jungle',hold:'Hold both spells',out:'Disengage'}
const spells={yes:'Yes',no:'No'}
const valid=(d,k)=>typeof k==='string'&&Object.hasOwn(d,k)
const showTime=n=>Number.isFinite(n)?n.toFixed(1)+'s':'—'
const stamp=n=>String(n).padStart(2,'0')

export function scriptFor(mask,trigger){
  if(!Number.isInteger(mask)||mask<0||mask>3||!valid(when,trigger))throw Error('Choose a valid drill and Destiny trigger.')
  return {trigger,angle:mask&1,feint:mask>=2}
}

function draw(trigger){
  // Four equiprobable practice scripts, deliberately independent of team tendencies.
  return scriptFor(crypto.getRandomValues(new Uint8Array(1))[0]&3,trigger)
}

function time(r,field){
  const t=r[field]
  if(!Number.isFinite(t)||t<0||t>180||Math.abs(10*t-Math.round(10*t))>1e-6)
    throw Error('Record '+({wave:'wave clear',cast:'Destiny cast',gate:'Gate channel start',seen:'the first visible cue',call:'the first call',ready:'when both could act',danger:'the danger deadline'}[field])+' in seconds, to the nearest tenth.')
  return t
}

export function scoreProbe(script,r){
  const {trigger,angle,feint}=script
  const result=(status,why,lead=null)=>({status,why,lead})
  if(r.void){
    if(!valid(reasons,r.void))throw Error('Choose a reason to void this draw.')
    return result('Void',reasons[r.void])
  }
  if(!valid(responses,r.choice)||!valid(exits,r.exit))throw Error('Record the first team decision and both exits.')
  const cast=time(r,'cast'),wave=time(r,'wave')
  if((trigger==='early'&&cast>=wave)||(trigger==='late'&&cast<=wave))
    return result('Void','The recorded order does not establish the selected Destiny trigger.')
  if(r.gate!=null){
    const gate=time(r,'gate')
    if(gate<=cast)throw Error('The Gate channel must follow Destiny.')
    if(gate<wave)return result('Void','Gate started before the wave was clear.')
  }
  const commits=['river','jungle'].includes(r.choice)
  const safe=r.exit==='clear'
  if(feint){
    if(!valid(spells,r.spent))throw Error('Record whether either peel ultimate was spent.')
    if(commits||r.spent==='yes')return result('False alarm','A committed call or defensive ultimate went to a clone.')
    if(r.exit==='caught')return result('Failed','The retreat left someone behind.')
    return safe?result('Held','No commitment. Both spells available and both groups safe.'):result('Review','Confirm the exits on film.')
  }
  if(!valid(cues,r.origin))throw Error('Identify the first distinguishing cue, or select no reliable cue.')
  const danger=time(r,'danger')
  const observed=r.origin!=='none'
  if(observed){
    const seen=time(r,'seen')
    if(r.origin==='destiny'&&seen<cast)throw Error('A Destiny cue cannot precede the cast.')
  }else if(r.seen!=null)throw Error('Clear the cue time when no cue is visible.')
  if(!commits){
    if(r.call!=null||r.ready!=null)throw Error('Only a committed assignment has call and response times.')
    if(r.exit==='caught')return result('Failed','An exit failed without a committed assignment.')
    return safe?result('Stood down','Both groups escaped. The reactive assignment remains unproved.'):result('Review','Verify the retreat.')
  }
  const called=time(r,'call')
  if(r.ready!=null){
    if(r.gate==null)throw Error('Record the Gate channel or mark never ready.')
    if(time(r,'ready')<Math.max(called,wave)||r.ready<=r.gate)
      throw Error('The four need a call, a clear wave and time to finish Gate before they can act.')
  }
  if(r.choice!==['river','jungle'][angle])return result('Failed','The first call assigned the wrong defenders.')
  if(r.exit==='caught')return result('Failed','At least one player failed to escape.')
  if(called>danger)return result('Failed','The assignment came after the deadline.')
  if(r.ready==null)return result('Failed','The four never reached an executable position.')
  const lead=+(danger-r.ready).toFixed(1)
  if(lead<0)return result('Failed','The four could only act after the deadline.',lead)
  if(!observed||called<r.seen)return result('Unverified','The correct call lacks an earlier cue from defending POV.',lead)
  if(called===r.seen||lead===0||!safe)return result('Review','A tied timestamp or unclear exit needs film review.',lead)
  return result('Answered','Both defenders could act in time. Both groups escaped.',lead)
}

const scriptName=s=>names[s.angle]+' · '+(s.feint?'Clone only':'Real engage')
const statusLine=row=>row.status+(row.lead===null?'':' · '+(row.lead>0?'+':'')+showTime(row.lead))
function notes(row){
  const r=row.values
  if(r.void)return row.why
  const fields=[`Cast ${showTime(r.cast)} · Clear ${showTime(r.wave)} · Gate ${r.gate==null?'unused':showTime(r.gate)}`,responses[r.choice]]
  if(row.script.feint)fields.push('Ultimate spent · '+spells[r.spent])
  else fields.push(`${cues[r.origin]} ${showTime(r.seen)} · First call ${showTime(r.call)} · Can act ${showTime(r.ready)} · Deadline ${showTime(r.danger)}`)
  return [...fields,exits[r.exit],row.why,r.note&&'Film note · '+r.note].filter(Boolean).join('. ')
}

export function breakdown(records,trigger){
  const draws=records.filter(r=>r.script.trigger===trigger)
  const scored=draws.filter(r=>r.status!=='Void')
  const n=status=>scored.filter(r=>r.status===status).length
  const controls=scored.filter(r=>r.script.feint).length
  return {total:draws.length,voids:draws.length-scored.length,controls,real:scored.length-controls,
    answered:n('Answered'),held:n('Held'),falseAlarms:n('False alarm'),withdrawals:n('Stood down')}
}
function summary(records,k){
  const a=breakdown(records,k)
  return when[k]+' · '+(a.total?
    [a.real?a.answered+' of '+a.real+' answered':'No real entry',a.controls?a.falseAlarms+' false alarms in '+a.controls+' controls':'No clone',a.voids?a.voids+' void':''].filter(Boolean).join(' · '):
    'Untested')
}

function specimen(pending,covered){
  const reveal=pending&&!covered
  const feint=reveal&&pending.feint
  const angle=reveal?pending.angle:-1
  const pins=[[398,319,222,204],[758,206,939,111]]
  return `<svg class="rdPlate" viewBox="0 0 1200 620" preserveAspectRatio="xMidYMid slice" role="img" aria-label="Proposed approaches to dragon. ${reveal?scriptName(pending):'No entry disclosed.'}">
    <image href="ocean.webp" width="1200" height="800" y="-90" opacity=".84"/>
    ${pins.map(([x,y,u,v],i)=>{
      const active=i===angle, tint=active?'#f8d38b':'#d2eaff'
      const tag=active&&feint?'Decoy':names[i]
      return `<g fill="none" stroke="${tint}" stroke-width="2.6" opacity="${angle===-1||active?1:.5}">
       <path d="M${x} ${y} L${u} ${v}" stroke="#06121d" stroke-width="8"/>
       <path d="M${x} ${y} L${u} ${v}"/>
       <circle cx="${x}" cy="${y}" r="46" stroke-dasharray="${active&&!feint?'none':'9 7'}" fill="#03101ce0"/>
       <circle cx="${x}" cy="${y}" r="20" fill="${active&&!feint?tint:'#03101c'}"/>
       <rect x="${u-103}" y="${v-34}" width="206" height="68" fill="#06121d"/>
       <text x="${u}" y="${v+11}" font-size="33" fill="${tint}" text-anchor="middle" stroke="none">${tag}</text>
      </g>`
    }).join('')}
    <g stroke="#f29676" stroke-width="2.4" fill="#06131f" opacity="${feint?.4:1}">
      <path d="M650 399L894 486H991" fill="none"/>
      <circle cx="650" cy="399" r="25"/>
      <circle cx="650" cy="399" r="11" fill="#f29676"/>
      <rect x="852" y="453" width="241" height="66"/>
      <text x="974" y="497" text-anchor="middle" font-size="32" stroke="none" fill="#ffb293">Wukong</text>
    </g>
  </svg>`
}

const select=(key,label,values)=>`<label>${label}<select name="${key}"><option value="">Choose…</option>${Object.entries(values).map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select></label>`
const timeBox=(key,label)=>`<label>${label}<input type="number" name="${key}" inputmode="decimal" min="0" max="180" step="0.1" placeholder="Seconds"></label>`
function scoreForm(ctx,pending,plan){
  const {button}=ctx
  return `<div class="eyebrow">Staff log　/　${scriptName(pending)}</div>
   <h3>What did the four see?</h3>
   <p>Use defending POV and comms. Record seconds from dragon −45 to the nearest tenth. For this draw cast Destiny <b>${when[pending.trigger].toLowerCase()}</b>. Gate only after clear.</p>
   <div class="rdForm">
    <div>${timeBox('cast','Destiny cast')}${timeBox('wave','Wave cleared')}</div>
    <div>${timeBox('gate','Gate channel start')}<label class="rdNever"><input type="checkbox" name="noGate">No Gate used</label></div>
    ${!pending.feint?`<div>${select('origin','First reliable cue',cues)}${timeBox('seen','Cue time, if seen')}</div>`:''}
    <div>${select('choice','First team decision',responses)}${select('exit','Exit',exits)}</div>
    ${pending.feint?select('spent','Spent a peel ultimate?',spells):
     `<p>${callText({...plan,angle:pending.angle})} Time the first committed order and when all four were set to act on it. Leave both blank for a retreat or hold.</p>
       <div>${timeBox('call','First call')}${timeBox('ready','Able to act')}</div>
       <div>${timeBox('danger','Danger deadline')}<label class="rdNever"><input type="checkbox" name="never">Never ready</label></div>
       <p class="mininote">Use the scripted cue or an earlier engage on any of the four. Check both exits through the second Cyclone.</p>`}
    <label>Player view and film clock · optional<input name="note" maxlength="160" autocomplete="off" placeholder="Who could see it, when and why?"></label>
   </div>
   <p id="rdError" role="alert"></p>
   <div class="row">${button('wvLogProbeSave','Score this draw','primary')}${button('close','Cancel','plain')}</div>`
}

function readForm(pending){
  const el=k=>document.querySelector('#drawer [name="'+k+'"]')
  const number=k=>{
    if(el(k).validity.badInput)throw Error('Check the recorded times.')
    return el(k).value===''?null:el(k).valueAsNumber
  }
  const data={cast:number('cast'),wave:number('wave'),choice:el('choice').value,exit:el('exit').value}
  data.gate=number('gate')
  if(el('noGate').checked!==(data.gate===null))throw Error('Record the Gate channel start or mark no Gate used, leaving that time blank.')
  data.note=el('note').value.trim().replace(/\s+/g,' ')
  if(pending.feint)data.spent=el('spent').value
  else{
    Object.assign(data,{origin:el('origin').value,seen:number('seen'),call:number('call'),ready:number('ready'),danger:number('danger')})
    const never=el('never').checked
    if(never&&!['river','jungle'].includes(data.choice))throw Error('Only a committed assignment needs a readiness check.')
    if(never&&data.ready!==null)throw Error('Clear the time for “Able to act” before selecting never ready.')
    if(['river','jungle'].includes(data.choice)&&data.ready===null&&!never)
      throw Error('Record when the four could act, or mark never ready.')
  }
  return data
}

function studyNotes(){
  return `<h3>Spend Destiny for information?</h3>
  <p>Use B for every probe. Keep the wave, vision, defenders, enemy trigger and positions the same. Commit to a cast timing before each draw. Scout during the clear or wait until it is over. Gate after the clear either way. Record the real order.</p>
  <p>Only a cue visible to the defenders can support a call. A correct guess, a simultaneous timestamp or a late order earns no clean read. If identification is late, call the retreat. That can protect the players without validating the assignment.</p>
  <h4>Clone control</h4>
  <p>Each draw independently picks river or jungle and real engage or clone. Each of four scripts has the same chance in practice. These are experiment settings. They say nothing about Liquid’s habits.</p>
  <p>In a control, show a clone alone. Neither champion commits. A call to spend or the use of either defensive ultimate is a false alarm. Check that both groups got out.</p>
  <h4>Coverage and limits</h4>
  <p>Allow 18 minutes for three prepared situations after the 12-minute wave pair. A draw can repeat. Log voids. A few trials can disprove a response, but cannot establish a superior cast timing. Keep player views separate from the staff screen.</p>
  <p>${link('https://www.leagueoflegends.com/en-us/champions/twistedfate/','Destiny and Gate')} · ${link('https://www.leagueoflegends.com/en-us/news/game-updates/league-of-legends-patch-26-21-notes/','Reveal changes in 26.21')} · ${link('https://www.leagueoflegends.com/en-gb/news/game-updates/patch-13-9-notes/','Neeko’s clone')} · ${link('https://www.leagueoflegends.com/en-au/news/game-updates/patch-10-6-notes/','Second Cyclone')}</p>
  <p>Confirm the interactions on the scrim patch. No rule assumes Destiny exposes the disguised unit. The model does not infer range, vision, decoy duration or reaction time.</p>`
}

function renderRecord(ctx,rows){
  return `<div class="eyebrow">Staff only · Manual entries</div>
    <h3>Read or guess?</h3>
    <p>${summary(rows,'early')}<br>${summary(rows,'late')}</p>
    <p>Check for either kind of entry missing under one trigger. This is a review log. It cannot establish a better timing.</p>
    ${[...rows].reverse().map((r,i)=>`<article class="wvNote"><strong>${stamp(rows.length-i)}　${when[r.script.trigger]} · ${scriptName(r.script)}</strong>
     <p>${statusLine(r)}. ${ctx.esc(notes(r))}</p>
     ${(r.corrections??[]).map(z=>`<p class="mininote">Superseded · ${statusLine(z)}. ${ctx.esc(notes(z))}</p>`).join('')}
     ${!i&&!r.values.void?ctx.button('wvLogProbeCorrect','Correct this score','textlink'):''}</article>`).join('')}
     <div class="row">${ctx.button('wvLogSave','Download staff brief','primary')}${ctx.button('close','Done','plain')}</div>`
}

export function readTest(host,key,plan){
  if(!sessions.has(key))sessions.set(key,{trigger:'late',pending:null,rows:[]})
  const state=sessions.get(key),rows=state.rows
  let open=false,covered=true
  const text=()=>[
    'Blind probes · Staff only. TF clears every time. Keep the script from defenders.',
    'Draw the entrance and real or clone independently with replacement. Keep the setup and danger cue fixed. Use player POV to identify the first cue. A correct guess earns no read. Confirm both exits through a possible second Cyclone.',
    summary(rows,'early'),summary(rows,'late'),
    ...rows.flatMap((r,i)=>[`${stamp(i+1)} · ${when[r.script.trigger]} · ${scriptName(r.script)} · ${statusLine(r)}. ${notes(r)}`,
      ...(r.corrections??[]).map(z=>`   Superseded · ${statusLine(z)}. ${notes(z)}`)]),
    ...(state.pending?['Awaiting review · '+when[state.pending.trigger]+' · '+scriptName(state.pending)]:[]),
    'Manual review log only. No frequency or causal claim.'
  ].join('\n')
  const sheet=()=>`<section class="rdSheet"><h3>Blind test · TF clears</h3><p>Draw separately in MĒTIS. Keep the script private. Verify a real cue before the call. On a lone clone hold both spells.</p>
  <p>${rows.length?summary(rows,'early')+' · '+summary(rows,'late'):'Log cast, clear, cue, call, readiness, deadline and both exits from player view. No draws scored.'}</p></section>`
  function panel(ctx){
    const {button,icon}=ctx
    const current=state.pending
    if(current&&covered)return `<div class="eyebrow">Staff only　/　Draw ${stamp(rows.length+1)}</div>
       <h2>Script <em>hidden.</em></h2><p>The same draw stays active. Show only the player instructions to the defense.</p>
       <div class="wvActions">${button('wvLogProbeShow','Show staff script '+icon('arrow'),'primary')}${button('wvLogPlayer','Player brief','textlink')}</div>`
    if(current)return `<div class="eyebrow">Staff only　/　Draw ${stamp(rows.length+1)}</div>
      <h2>${names[current.angle]}.<br><em>${current.feint?'Clone only.':'Commit.'}</em></h2>
      <p>${current.feint?'Show only Neeko’s clone. Neither champion engages. A committed order or spent peel ultimate is a false alarm.':
        'Send Wukong in front and Neeko through '+names[current.angle].toLowerCase()+'. Check the exit against a second Cyclone.'}</p>
      <div class="wvInset"><strong>Destiny · ${when[state.trigger]}</strong><p>${current.feint?'Hold both spells.':callText({...plan,angle:current.angle})}</p></div>
      <div class="wvActions">${button('wvLogProbeScore','Score from player view '+icon('arrow'),'primary')}
      ${button('wvLogProbeHide','Hide the script','textlink')}${button('wvLogProbeVoid','Void with a reason','textlink')}</div>`
    return `<div class="eyebrow">Staff only　/　18 min review</div>
     <h2>The <em>false flank.</em></h2>
     <p>Twisted Fate clears mid. Does casting Destiny early help the four tell a real engage from a lone clone?</p>
     <div class="wvInset"><strong>When to cast Destiny</strong>
      <div class="ocChoices">${Object.entries(when).map(([k,v])=>`<button data-do="wvLogProbeTiming" data-val="${k}" aria-pressed="${k===state.trigger}">${v}</button>`).join('')}</div>
      <p>Gate after the clear in both tests. Keep the draw from defenders.</p></div>
     <div class="wvActions">${button('wvLogProbeDraw','Draw a hidden entry '+icon('arrow'),'primary')}
     ${button('wvLogPlayer','Player brief','textlink')}${button('wvLogProbeNotes','How to run the test','textlink')}</div>`
  }
  function page(ctx){
    const {button,icon}=ctx
    const last=rows.at(-1)
    return `<div class="rdSpread">
      <div class="rdMap">
       <div class="rdLegend"><span>Blind test　/　Proposed positions</span>${button('wvLogProbeBack',icon('back',15)+' Wave pair','plain')}</div>
       <div class="rdArt">${specimen(state.pending,covered)}</div>
       <div class="rdLevel">${last&&!state.pending?
         `<div><small>Manual result · ${stamp(rows.length)}</small><h3>${statusLine(last)}</h3><p>${last.why}</p></div>`:
         `<div><small>Defending view　/　First commitment</small><h3>Call <em>or hold?</em></h3><p>${state.pending?'Check the first reliable cue and the first order on the same clock.':'Change the entrance or send a clone. A correct guess earns no credit.'}</p></div>`}
        ${rows.length?button('wvLogProbeReview','Review '+rows.length+' draw'+(rows.length===1?'':'s'),'plain'):''}
       </div>
      </div>
      <section class="wvPaper">${panel(ctx)}</section>
    </div>`
  }
  function paint(){
    host.close()
    host.render()
    const target=document.querySelector('.rdSpread .wvPaper h2,.wvNotebook h2')
    if(target)host.focusHeading(target)
    if(innerWidth<=800)document.querySelector('.rdSpread,.wvNotebook')?.scrollIntoView({block:'start',behavior:'instant'})
    else if(scrollY>95)window.scrollTo(0,0)
  }
  function record(values){
    const script=state.pending
    if(!script)throw Error('Draw an entry before scoring.')
    rows.push({script,values,...scoreProbe(script,values)})
    state.pending=null
    covered=true
    paint()
  }
  function correct(ctx){
    const row=rows.at(-1)
    if(!row||row.values.void)return
    const form=scoreForm(ctx,row.script,plan).replace('wvLogProbeSave','wvLogProbeUpdate').replace('Score this draw','Save correction')
    host.show('Correct last score',form,true)
    const el=k=>document.querySelector('#drawer [name="'+k+'"]')
    for(const [name,v] of Object.entries(row.values)){
      if(el(name))el(name).value=v??''
    }
    el('noGate').checked=row.values.gate===null
    if(el('never'))el('never').checked=row.values.ready==null&&['river','jungle'].includes(row.values.choice)
  }
  function act(k,v,ctx){
    const {button}=ctx
    const current=state.pending
    switch(k){
      case 'wvLogProbe':open=true;covered=true;paint();break
      case 'wvLogProbeBack':open=false;covered=true;paint();break
      case 'wvLogProbeTiming':if(!current&&valid(when,v)){state.trigger=v;host.render()}break
      case 'wvLogProbeDraw':if(!current){state.pending=draw(state.trigger);covered=false;paint()}break
      case 'wvLogProbeShow':case 'wvLogProbeHide':covered=k==='wvLogProbeHide';paint();break
      case 'wvLogProbeNotes':host.show('Blind controls',studyNotes());break
      case 'wvLogProbeReview':host.show('All draws',renderRecord(ctx,rows),true);break
      case 'wvLogProbeScore':if(current&&!covered)host.show('Score the first call',scoreForm(ctx,current,plan),true);break
      case 'wvLogProbeCorrect':correct(ctx);break
      case 'wvLogProbeUpdate':{
        const last=rows.at(-1)
        if(!last||last.values.void)break
        const {corrections=[],...previous}=last
        try{
          const values=readForm(last.script)
          const result=scoreProbe(last.script,values)
          rows[rows.length-1]={script:last.script,values,...result,corrections:[...corrections,previous]}
          paint()
        }catch(e){document.querySelector('#rdError').textContent=e.message}
        break
      }
      case 'wvLogProbeSave':
        if(current&&!covered){
          try{record(readForm(current))}
          catch(e){document.querySelector('#rdError').textContent=e.message}
        }
        break
      case 'wvLogProbeVoid':
        if(current&&!covered)host.show('Void this draw',`<p>${scriptName(current)}. Retain this attempt in the staff log and draw again separately.</p><div class="wvActions">${Object.entries(reasons).map(([id,title])=>button('wvLogProbeDiscard',title,'',id)).join('')}</div>`)
        break
      case 'wvLogProbeDiscard':if(current&&!covered&&valid(reasons,v))record({void:v});break
    }
  }
  return {text,sheet,act,page,active:()=>open,entry:()=>state.pending?'Resume blind test':'Run a blind test'}
}
