import {capture,cueLeader,orderText,readOrder} from './order-view.js'
import {clock,roles,contrast,matches,names,number,radii,signature} from './motion-model.js'
import {tacticalMap,ranking,sourceLabel} from './motion-map.js'
import {link,video} from './proof.js'

const timing=r=>clock(r.minute*60)+' → '+clock(r.minute*60+60)
const label=r=>r.kind+(r.ordinal>1?' '+r.ordinal:'')
const showBoth=t=>t.map(s=>s.count).join(' – ')
const teams=(ctx,r)=>r.teams.map(ctx.esc).join(' <em>vs</em> ')
const source=r=>r.vod?link(video(...r.vod),'Broadcast near '+clock(r.minute*60)):''
const status=s=>s.answer!==null
const signed=n=>(n>0?'+':n<0?'−':'')+Math.abs(n).toFixed(4)
function countdown(r,t){
  const n=r.spawn-(r.minute*60+t)
  return Math.abs(n)<.5?'Spawn tick':Math.abs(n).toFixed(0)+'s '+(n>0?'to spawn':'after spawn')
}

function tape(ctx,r,s){
  const shown=status(s)
  const {button}=ctx
  return `<div class="mtTape ${shown?'revealed':''}">
    <div class="mtClock"><output id="mtTime">${clock(r.minute*60+s.second)}</output>
       <small id="mtCountdown">${countdown(r,s.second)}</small></div>
    ${shown?`<div class="mtTransport">
      <button data-do="mtPlay" id="mtPlay" class="plain" aria-label="Play or pause replay">${s.play?'Ⅱ':'▶'}</button>
      <div class="mtRail"><input aria-label="Seconds after cue" type="range" id="mtScrub" min="0" max="60" step="${s.data.replay.step}" value="${s.second}">
       <div>${button('mtScrub','Cue','plain','0')}<span>2 s steps</span>${button('mtScrub','Readout','plain','60')}</div>
      </div></div>`:`<div class="mtLock"><span>Call before the reveal</span>
        <div><i></i><i></i></div><span>${clock(r.minute*60+60)}</span></div>`}
    <div class="mtSource" id="mtSource">${sourceLabel(r,s)}</div>
  </div>`
}

function question(ctx,r,s){
  const mapping=names(r)
  return `<div class="eyebrow">${s.quiz?`Call ${s.quiz.results.length+1} of ${s.quiz.ids.length}`:[s.data.replay.intro,s.data.replay.first].includes(s.id)?'Selected example · Post hoc':'Observer drill'}　 /　${label(r)}</div>
  <h2>Who gets <em>four</em> to ${r.kind}?</h2>
  <p>${!s.quiz&&s.id===s.data.replay.first&&cueLeader(r)?ctx.esc(cueLeader(r))+' starts closer at all five distance ranks. ':''}At <strong>${clock(r.minute*60+60)}</strong>, which side will have at least four players inside the circle?</p>
  <div class="mtAnswers">${['blue','red','both','neither'].map(a=>ctx.button('mtCall',ctx.esc(mapping[a])+ctx.icon('arrow',17),a,a)).join('')}</div>
  <div class="mtLower">${s.quiz?'<p>One call per setup · 3,000 units</p>':ctx.button('mtCall','Reveal without a call','textlink','pass')}</div>`
}

function later(r,s){
  const dt=r.kill-60*(r.minute+1)
  if(r.kill===null)return 'The release has no kill time for this spawn.'
  if(Math.abs(dt)<1)return 'Recorded kill within a second of the readout.'
  return 'Recorded kill at '+clock(r.kill)+', '+Math.abs(dt).toFixed(0)+'s '+(dt<0?'before':'after')+' the readout.'
}

function result(ctx,r,s){
  const {end,label:answer}=signature(r,s.radius),mapping=names(r)
  const active=s.answer.label
  const same=s.answer.radius===s.radius
  const verdict=!same?'Radius changed':answer==='unknown'?'Could go either way':active==='pass'?'Readout':answer===active?'Matched your call':'Review your call'
  const note=answer==='unknown'?'Missing positions could change the verdict. Counts include the full possible range.':later(r,s)
  let more=''
  if(s.quiz){
    const {ids,results}=s.quiz
    more=results.length===ids.length?ctx.button('mtResults','Review set '+ctx.icon('arrow'),'primary'):
       ctx.button('mtNext','Next setup '+ctx.icon('arrow'),'primary')
  } else {
    const view=readOrder(r)
    const changed=contrast(r,s.data.replay.records,s.radius)
    if(view)more=ctx.button('mtOrder',(view.flip?'See all five ranks reverse':'Compare both minutes')+' '+ctx.icon('arrow',16),'primary')
    more+=changed?ctx.button('mtCompare','Find a counterexample '+ctx.icon('arrow',16),view?'textlink':''):ctx.button('mtNext','Next setup '+ctx.icon('arrow',16),view?'textlink':'')
  }
  return `<div class="eyebrow">${verdict}　 /　${clock((r.minute+1)*60)}</div>
  <h2 tabindex="-1" id="mtVerdict">${ctx.esc(mapping[answer])}.</h2>
  <div class="mtAtEnd">${end.map((e,i)=>`<div class="${i?'warm':'cool'}"><span>${ctx.esc(r.teams[i])}</span><strong>${e.count}<small> / 5</small></strong></div>`).join('')}</div>
  <p>${note}${active!=='pass'?` Your call at ${number(s.answer.radius)} units was <strong>${ctx.esc(mapping[active])}</strong>.`:''}</p>
  <div class="mtActions">${more}${ctx.button('mtPractice','Turn into a drill','textlink')}</div>
  <div class="mtLower">${source(r)}</div>`
}

function radiusSwitch(ctx,r,s){
  const {button}=ctx
  if(s.quiz)return `<div class="mtQuizNote">${s.quiz.results.filter(x=>x.correct).length} matched · ${s.quiz.results.length} answered</div>`
  return `<div class="mtScale"><span>Radius</span>${radii.map(n=>`<button data-do="mtRadius" data-val="${n}" aria-pressed="${n===s.radius}">${number(n)}</button>`).join('')}</div>`
}

function takeaway(ctx,r,s){
  const {button,icon}=ctx
  const pairs=s.data.samples[1].pairs
  const headline=pairs.flips+' of '+pairs.lead+' leads reversed.'
  return `<section class="mtFinding">
    <div><div class="eyebrow">Worlds 2025　/　Both snapshots complete　/　3,000 units</div>
    <h3>${headline}</h3></div>
    <p>One team had more players near the pit. A minute later the other side did. When the counts started level, only one team reached four in ${pairs.split} of ${pairs.tied} examples.</p>
    <div>${button('mtStudy','Why the model failed '+icon('arrow'),'textlink')}
    ${button('mtBrowse','Explore reversals '+icon('arrow'),'textlink','flip')}
    ${s.id===s.data.replay.intro?button('mtLead','Start with a lead '+icon('arrow'),'textlink'):button('mtTie','Start with a tie '+icon('arrow'),'textlink')}</div>
  </section>`
}

export function motionRoom(ctx,s){
  if(!s.data)return `<p class="load">${s.error?'The local archive could not be loaded. '+ctx.button('mtRetry','Try again'):'Preparing the Worlds map…'}</p>`
  const r=s.data.replay.records[s.id],{button,icon,date}=ctx
  const shown=status(s)
  return `<div class="mast motionMast">
    <div><div class="eyebrow"><span class="dot"></span>Worlds　/　${date(r.date)}　/　Game ${r.game}　/　${label(r)}</div><h1>${teams(ctx,r)}</h1></div>
    <div class="row">${s.quiz?button('mtStop','End exercise','quiet'):`${s.saved?button('mtResults','Review set','quiet'):button('film','C9 film','quiet')}${button('mtBrowse','Archive · '+s.data.replay.records.length+' '+icon('down',14))}${button('mtStart','Blind set '+icon('arrow',16))}`}</div>
  </div>
  <section class="board motionBoard ${shown?'revealed':''}">
    <div class="mtTheatre">
      <div id="mtMap">${tacticalMap(r,s)}</div>
      <div class="mtRoster">
        <div class="mtLayer">${['Riot map','Terrain'].map((name,i)=>`<button class="plain" data-do="mtMap" data-val="${i}" aria-pressed="${s.riot===!i}">${name}</button>`).join('')}</div>
        <div id="mtRanking">${ranking(ctx,r,s)}</div>
        <div class="mtFocus" id="mtFocus">${focusNote(ctx,s)}</div>
      </div>
      ${tape(ctx,r,s)}
    </div>
    <aside class="mtPanel">
      <div class="mtPrompt">${shown?result(ctx,r,s):question(ctx,r,s)}</div>
      ${radiusSwitch(ctx,r,s)}
    </aside>
  </section>
  <div class="mtKey">
    <p>${shown?'Filled markers are inside. Dotted trails are broadcast estimates. Blank slots are unknown.':'Filled markers are inside. The line shows the radius in each distance bar. Observer view, both teams visible.'}</p>
    <div class="row">${shown?button('mtTrail',s.paths?'Hide trails':'Show trails','textlink'):''}${button('mtSources','Map & sources ↗','plain')}</div>
  </div>
  ${s.quiz?'':takeaway(ctx,r,s)}
  <footer><span>MĒTIS　/　The fourth player · Gao et al. · CC BY-SA 4.0</span>${button('mtStudy','Study & limits ↗','plain')}</footer>`
}
export function focusNote(ctx,s){
  return s.focus===null?'Select a role to isolate it.':ctx.button('mtClear','Show all roles '+ctx.icon('close',14),'textlink')
}

export function redraw(ctx,r,s){
  const target=id=>document.getElementById('mt'+id)
  if(!target('Map'))return
  target('Map').innerHTML=tacticalMap(r,s)
  const was=document.activeElement.closest('.mtBar')
  target('Ranking').innerHTML=ranking(ctx,r,s)
  if(was)target('Ranking').querySelector('[data-val="'+was.dataset.val+'"]')?.focus({preventScroll:true})
  target('Focus').innerHTML=focusNote(ctx,s)
  target('Time').textContent=clock(r.minute*60+s.second)
  target('Countdown').textContent=countdown(r,s.second)
  target('Source').innerHTML=sourceLabel(r,s)
  if(target('Scrub')){
    target('Scrub').value=s.second
    target('Scrub').setAttribute('aria-valuetext',clock(r.minute*60+s.second)+' game time')
    target('Play').textContent=s.play?'Ⅱ':'▶'
    target('Play').setAttribute('aria-label',s.play?'Pause replay':'Play replay')
  }
}

export function browserList(ctx,s){
  const rows=s.data.replay.records.map((r,id)=>({r,id})).filter(({r})=>matches(r,s.filters))
  return `<div class="eyebrow">${rows.length} setups　 /　Worlds 2025</div>
    <div class="mtArchive">${rows.map(({r,id})=>`<button data-do="mtPick" data-val="${id}" aria-pressed="${s.id===id}">
    <span>${ctx.date(r.date).slice(0,-5)} · G${r.game}</span><strong>${teams(ctx,r)}</strong><span>${label(r)} · ${clock(r.minute*60)}</span></button>`).join('')||
      '<p>No setups match these filters. Broaden the selection or set all teams.</p>'}</div>`
}

export function library(ctx,s){
  const teams=[...new Set(s.data.replay.records.flatMap(r=>r.teams))].sort()
  const select=(key,title,all,values)=>`<label>${title}<select id="mtFilter-${key}"><option value="">${all}</option>${values.map(([name,value])=>`<option value="${ctx.esc(value)}" ${s.filters[key]===value?'selected':''}>${ctx.esc(name)}</option>`).join('')}</select></label>`
  return `<div class="mtFilters">
  ${select('team','Team','All teams',teams.map(t=>[t,t]))}
  ${select('pit','Objective','Any',[['Dragon','Dragon'],['Herald','Herald'],['Baron','Baron']])}
  ${select('group','Group · 3,000 units','All cues',[['Tied at cue','tie'],['Tie, only one gets four','split'],['Lead reverses','flip'],['Complete at both ticks','full'],['Unresolved at readout','lost']])}
  </div>
  <p>All ten players located at the cue. Groups use a fixed 3,000-unit radius. Filters that use the ending are for review only.</p>
  <div id="mtList">${browserList(ctx,s)}</div>`
}

export function comparison(ctx,r,s,exposed){
  const other=contrast(r,s.data.replay.records,s.radius)
  if(!other)return '<p>No complete counterexample at this radius.</p>'
  exposed.add(other.id)
  const cases=[{c:r,id:s.id,s:signature(r,s.radius)},other]
  return `<div class="eyebrow">After the reveal　 /　${number(s.radius)} units</div>
    <h3>Same count. Different ending.</h3>
    <p>Same objective type and initial numbers on each side. Of ${other.total} complete examples with a different answer, this one has the most similar starting distances. The result is part of the search.</p>
    <div class="mtCompare">${cases.map(({c,id,s:t})=>`<div><div class="eyebrow">${label(c)} · ${clock(c.minute*60)}</div>
      <div class="mtMini">${tacticalMap(c,{...s,focus:null,second:0,paths:false})}</div>
      <strong>${teams(ctx,c)}</strong><p>${timing(c)}<br>${showBoth(t.cue)}　→　${showBoth(t.end)}</p>
      ${ctx.button('mtInspect','Inspect ending '+ctx.icon('arrow',14),'textlink',id)}</div>`).join('')}</div>
    <p>The maps show only the cue. Compare who could leave the far lane, then check vision and waves in the broadcast. Similarity sums absolute distance gaps after sorting each team separately. Side is fixed. Teams, spawn lead and game state can differ.</p>`
}

export function method(ctx,s){
  const d=s.data,{primary:p,variants:v}=d
  const loss=Object.entries(p.seriesLoss).sort((a,b)=>a[1]-b[1])
  const band=p.intervals.count.map(x=>x.toFixed(6)).join(' to ')
  const labels={base:'MSI rate',clock:'Clock and side',count:'Add headcounts',distance:'Add distances',formation:'Add shape and roles'}
  return `<div class="eyebrow">Frozen event test　 /　No model routing</div>
    <h3>Headcount held up better.</h3>
    <p>Could positions outside the circle tell us who gets four within a minute? Fit on ${p.fit.labeled} MSI team observations. Test once on ${p.test.labeled} at Worlds, with equal weight for each of ${p.test.series} series. Lower Brier loss is better.</p>
    <div class="mtStudy">${loss.map(([k,n])=>`<div><span>${labels[k]}</span><span><i style="width:${n/.16*100}%"></i></span><b>${n.toFixed(4)}</b></div>`).join('')}</div>
    <p>Formation needed to improve on the first three baselines by at least 0.005. Its gain over count was <strong>${signed(p.gain.count)}</strong>. The 95% series interval was ${band}. This missed the test.</p>
    <h4>What if positions are missing?</h4>
    <p>${p.test.unknown} of ${p.test.labeled+p.test.unknown} team outcomes were unresolved. Set all of these to zero and the gain becomes ${signed(p.extremes[0].gain.count)}. Set all to one and it becomes ${signed(p.extremes[1].gain.count)}.</p>
    <p>Repeat the fit and test at 2,500 or 3,500 units. Gains were ${signed(v[0].gain.count)} and ${signed(v[1].gain.count)}. Require ten at both ticks and the gain was ${signed(v[2].gain.count)}.</p>
    <h4>Observed at the original boundary</h4>
    <div class="mtTable"><div><strong>At cue</strong><strong>Four later</strong><strong>Uncertain</strong></div>
    ${p.byCount.map((v,i)=>`<div><span>${i===4?'4–5':i}</span><span>${v.four} of ${v.labeled} resolved</span><span>${v.unknown}</span></div>`).join('')}</div>
    <p>Agendas, kills and player vision are outside this study. Repeated teams, event selection and the patch change can all matter. See MOVEMENT_PROTOCOL.md and MOVEMENT.md for the frozen rule, calibration and exclusions.</p>
    ${ctx.button('mtSources','Measurement notes '+ctx.icon('arrow',14),'textlink')}`
}

export function limits(ctx,s){
  const d=s.data,sample=d.samples[1]
  return `<h3>Two anchors, one minute.</h3>
    <p>At each objective we take the last minute tick at least five seconds before scheduled spawn. Check once more at the next minute. ${sample.cue} of ${sample.eligible} spawns had all ten positions at the first tick. ${sample.both} were complete at both.</p>
    <h4>Reading the map</h4>
    <p>Blue circles and red-side diamonds show anonymous role slots. J is jungle, B is bot. A leader points to the measured position when labels crowd together. Fill means inside. The radius uses straight-line game units, including approaches across walls. The Riot layer uses the Data Dragon minimap, an approximate reference. The terrain layer illustrates sampled navigation cells and published building sites. Structures are landmarks and may have fallen by this point in the game. Neither determines distance, wall collision or terrain height. We use game coordinates directly for all measurements.</p>
    <p>The first and last frames use the release’s V5 minute anchors. An absent slot may be untracked for several reasons. We show every possible count, including the missing players. If four is still undecidable, the result stays open.</p>
    <h4>Inside the minute</h4>
    <p>The interior frames sample broadcast detector estimates every two seconds. A faint dot is an earlier estimate. The authors report about 7% gross detection identity errors. Gaps stay blank. These samples can depend on future frames and are excluded from scoring.</p>
    <p>A readout may be after the objective is gone. Broadcast links are approximate. Verify the HUD clock before drawing conclusions about a rotation.</p>
    <h4>Selection and credit</h4>
    <p>Both teaching examples were chosen after seeing the results. The first is the earliest all-rank reversal one minute before spawn with a later capture and only the initially farther team reaching four inside 3,000 units. The tie is the earliest upper-pit tie a minute from spawn with both sides represented and a complete, split outcome stable at all three boundaries. Blind sets exclude both.</p>
    <p>${ctx.esc(d.credits)}</p>
    <p>${link(d.source,'Gao et al. data')}　${link(d.license,'CC BY-SA 4.0')}　${link('https://lol.fandom.com/','Leaguepedia')}</p>
    ${ctx.button('mtStudy','Inspect model test '+ctx.icon('arrow',14),'textlink')}`
}

export function drillText(r,s){
  const t=60*r.minute
  const radius=s.order??s.radius
  const result=signature(r,radius),info=names(r)
  const selected=s.focus===null?'the farthest available lane':roles[s.focus%5].toLowerCase()+' on '+r.teams[+(s.focus>=5)]
  return [
   'MĒTIS   /   Fourth-player rehearsal',
   r.date+' · Worlds 2025 · '+r.teams.join(' vs ')+' G'+r.game+' · '+label(r),
   r.key, 'Observer exercise · 15 minutes · '+number(radius)+' units','',
   '00–03  Watch from '+clock(t)+'. Hide the ending.',
   'Initial blue / red count '+showBoth(result.cue)+'. Name the next wave to clear. Ask who can be fourth at '+clock(t+60)+'.',
   '03–08  Rebuild the situation in a scrim or on the board.',
   'Track '+selected+'. At 30 seconds from the cue, call join, hold or trade. Name the visible information for the call and who holds the wave.',
   '08–12  Replay with a delayed release. Force the caller to revise the call or name a safe exit.',
   '12–15  Review. Mark a rep incomplete if nobody calls by 30s, the call relies on observer-only information, or no one owns the next wave. Retry before using in series play.',
   '','READOUT • Keep folded during the first pass',
   'At '+clock(t+60)+' the count was '+showBoth(result.end)+'. '+info[result.label]+'.',
   s.answer?.label&&s.answer.label!=='pass'?'Your call at '+number(s.answer.radius)+' units was '+info[s.answer.label]+'.':'No call recorded.',
   orderText(r),capture(r),'A headcount does not establish an objective trade or a team’s intent.',
   r.vod?'Check HUD near '+clock(t)+' at https://www.youtube.com/watch?v='+r.vod[0]+'&t='+r.vod[1]+'s':'',
   '',s.data.credits,s.data.source,s.data.license].filter(x=>x!==null).join('\n')
}

export function rehearsal(ctx,r,s){
  const text=drillText(r,s).split('\n')
  return `<div class="eyebrow">Proposed practice　 /　15 minutes</div><h3>Who releases the fourth?</h3>
  <p>${ctx.esc(text[1])} · ${number(s.order??s.radius)} units</p>
  ${[5,7,9,10].map(i=>`<div class="bkTrial"><strong>${ctx.esc(text[i])}</strong>${i<9?`<p>${ctx.esc(text[i+1])}</p>`:''}</div>`).join('')}
  <p>Use only information the team could have seen in the scrim. The broadcast is an observer reference.</p>
  <div class="row">${ctx.button('mtSave','Save practice sheet','primary')}${source(r)}</div>`
}

export function results(ctx,s){
  const {results,ids}=s.quiz
  const correct=results.filter(x=>x.correct).length
  const naive=results.filter(x=>x.end==='neither').length
  return `<div class="eyebrow">Blind set　 /　${results.length} of ${ids.length} answered</div>
    <h3>${correct} of ${results.length} matched.</h3>
    <p>Calling neither side every time would have matched ${naive}. A small practice set can flatter any rule. Review the calls where your read changed.</p>
    ${results.map(x=>{
      const r=s.data.replay.records[x.id]
      const info=names(r)
      return `<div class="bkTrial"><strong>${teams(ctx,r)} · ${clock(r.minute*60)} · ${label(r)}</strong>
      <p>${x.correct?'Matched':'Missed'} · ${ctx.esc(info[x.call])} → ${ctx.esc(info[x.end])}</p>${ctx.button('mtReview','Review setup '+ctx.icon('arrow',14),'textlink',x.id)}</div>`
    }).join('')}
    <div class="row">${ctx.button('mtLeave','Finish exercise','primary')}${ctx.button('mtStart','Another set')}</div>`
}
