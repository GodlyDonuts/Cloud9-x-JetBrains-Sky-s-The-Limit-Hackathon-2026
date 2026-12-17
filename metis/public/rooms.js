import {portrait} from './map.js'
import {evidence} from './repertoire.js'
import {defenseScout} from './defense.js'
import {sheet} from './print.js'
import {fixedDrills} from './cuts.js'
import {protocol,verdict,drillSetup} from './timing.js'
import {escapeRoute} from './scout.js'
const grid=(head,rows)=>`<div class="tablewrap"><table><thead><tr>${head.map(x=>'<th>'+x+'</th>').join('')}</tr></thead><tbody>${rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`
const title=(eyebrow,headline,copy)=>`<div class="eyebrow">${eyebrow}</div><h2>${headline}</h2><p>${copy}</p>`
const interval=arr=>arr?arr.map(x=>Math.round(x*100)+'%').join('–'):'unavailable'
const unit=(a,b)=>`<strong>${a}</strong> / ${b}`
export function seriesRoom({D,M,match,button,icon,horizon,choices,R}){
  const i=match.length, locked=new Set(D.locked), used=new Set(match)
  const seat=M.seats[i],isPick=M.picks.includes(i)
  const bans=match.filter((_,j)=>!M.picks.includes(j))
  const available=M.champions.filter(c=>!locked.has(c)&&!used.has(c))
  const turn=(j)=>`${M.seats[j]}${M.picks.filter(x=>x<=j&&M.seats[x]===M.seats[j]).length}`
  const actor=seat=>seat==='F'?D.first:(D.first==='Cloud9'?D.scouts.S.team:'Cloud9')
  const strip=items=>`<div class="bench">${items.map(c=>`<span title="${c}" role="img" aria-label="${c}">${portrait(c)}</span>`).join('')}</div>`
  const team=seat=>`<div class="lineup"><div class="eyebrow">${actor(seat)+(seat==='F'?' · First':' · Second')}</div>
    ${M.picks.filter(j=>M.seats[j]===seat).map(j=>`<div class="slot ${i===j?'due':''}"><span>${turn(j)}</span>${match[j]?portrait(match[j])+match[j]:i===j?'Your turn':'—'}</div>`).join('')}</div>`
  return `<section class="room series"><div class="roomtop"><div>${title('Hard Fearless · Game '+D.games.length,i===20?'Draft complete':`${actor(seat)} to ${isPick?'pick':'ban'}`,i===20?'Both teams lose all ten picks for later games. Bans expire.':'Turn '+(i+1)+' of 20 · Cloud9 on '+D.side+' side · Draft order is independent of map side.')}</div>
    <div class="row">${D.prospective?`<label>Opponent<select id="newOpponent">${choices(M.teams,D.scouts.S.team)}</select></label>`:''}<label>First selection<select id="first">${choices(['Cloud9',D.scouts.S.team],D.first)}</select></label><label>Cloud9 side<select id="mapSide">${choices(['red','blue'],D.side)}</select></label>${i||D.games.length>1?button('undo',icon('back')+' Undo'):''}${button('clear','New series')}${button('restore',D.prospective?'Return to replay':'Restore replay')}</div></div>
    <div class="boardroom"><div><div class="lineups">${team('F')}${team('S')}</div>
    <div class="bans"><h3 class="subhead">Current bans · ${bans.length} / 10</h3>${bans.length?strip(bans):'<p>No bans yet</p>'}
    <h3 class="subhead">Shared series locks · ${locked.size}</h3>${D.locked.length?strip(D.locked):'<p>No earlier games</p>'}
    <div class="row">${button('history','View turn order '+icon('arrow',14),'textlink')}${i>=12&&D.first==='Cloud9'?button('book','Test the second bans '+icon('arrow',14),i===12?'primary':''):''}</div></div></div>
    <div class="picker">${i===20?`<h3>What’s left?</h3>
      ${D.games.length<5?`<p>Try to fill every role on both teams without repeating a champion. This checks current pool depth before future bans.</p>
      <label>Additional games<select id="horizon">${choices(Array.from({length:5-D.games.length},(_,i)=>i+1),horizon)}</select></label>
      <div class="row">${button('reserve','Test reserves','primary')}${button('advance','Next game '+icon('arrow'))}</div>`:'<p>End of a five-game planning window. Start a new series to release all picks.</p>'}
      ${button('rewind','Revisit turn 17','textlink')}`:`
      ${i===16?`<div class="forkprompt">${R?.plans||D.defense?button('lab','Analyze this opening '+icon('arrow'),'primary'):`<p>${R?.reason}</p>`}</div>`:''}
      <label for="draftSearch">${available.length} available · manual draft permits off-role picks</label>
      <input id="draftSearch" type="search" placeholder="Find a champion">
      <div class="champions">${available.map(c=>button('draft',portrait(c)+'<span>'+c+'</span>','',c)).join('')}</div>`}
    </div></div><div class="row savebar">${button('exportCase','Save series')}${button('loadCase','Load series')}<input type="file" id="loadCase" hidden accept=".json,application/json"><p>Draft, player labels and assumptions only. Private reports stay out.</p></div></section>`
}
function roleTransfer(x,button,opened){
  if(!x)return '<p>Reading the second study…</p>'
  const m=x.totals.recent_regional
  const labels={local_priority:'Local priority',no_checks:'No checks',recent_regional:'Recent regional roles',season_regional:'Full season'}
  const role=r=>({jng:'jungle',sup:'support'})[r]||r
  const rows=x.examples.filter(e=>e.ranks.recent_regional)
  const statuses={hit:'Recurred',false_alarm:'False alarm',unresolved:'Too few opportunities'}
  const total=m.hit+m.false_alarm+m.correct_rejection+m.miss+m.unresolved
  return `<article class="study">
    <div class="roomtop"><div>${title('Study 02 · 2025 · three 45-day holdouts','Which role would you scout?',`Flag up to three unfamiliar roles per league before each block. We found ${m.queued} nominations in ${x.primary.budget_per_method} slots across LTA North and the LEC. Only game one counts.`)}</div>
    ${button('flexReveal',opened?'Rewind study':'Reveal later roles',opened?'':'primary')}</div>
    <p>Require at least two LCK or LPL series in the new role in the past 56 days. A hit needs two later series with that role in the target league and at least six series where the champion was unbanned.</p>
    <div class="flexNominees">${rows.map(r=>`<div class="flexNominee">
      <div><div class="eyebrow">${r.target} · ${r.cutoff}</div><h3>${r.champion} <em>${role(r.anchor)} → ${role(r.role)}</em></h3>
      <p>${r.recent_series} recent LCK/LPL series in the new role across ${r.recent_teams} clubs. ${r.anchor_series} earlier series in the original role at home.</p></div>
      ${opened?`<div class="result ${r.status}"><div class="eyebrow">${statuses[r.status]}</div><h3>${r.holdout.picks} / ${r.holdout.opportunities}</h3>
      <p>95% Wilson interval ${interval(r.holdout.interval95)} · ${r.holdout.organizations} clubs. ${r.holdout.picks?'First appearance '+r.holdout.first_date+'.':''}</p></div>`:`<div class="eyebrow">Holdout sealed</div>`}
      </div>`).join('')}</div>
    ${opened?`<h3>${x.primary.delta===0?'A tie with both baselines.':'Compare the decision rules.'}</h3>
    <p>${total.toLocaleString('en-US')} candidate decisions, ${m.unresolved} unresolved. The rule needed two extra hits and a lead in two blocks. Both Corki picks came from one previously seen lineup. No recent nomination had an unbanned target series on a matching source patch.</p>
    ${grid(['Rule','Queued','Hits','False alerts','Unresolved alerts','Unused slots'],Object.entries(labels).map(([k,label])=>{const r=x.totals[k];return [label,r.queued,r.hit,r.false_alarm,r.queued_unresolved,r.blank]}))}
    <p>The new assignment recurred in a draft. Its path across regions and any impact on performance remain unknown. The study counts unbanned series even when a particular lineup could not field the pick.</p>`:''}
    <p class="note">Retrospective replay · <a href="https://chaincc.lol/free/data" target="_blank" rel="noreferrer">ChainCC 2025 player and team records</a> · CC BY 4.0 · Frozen protocol in docs/FLEX_PROTOCOL.md.</p>
  </article>`
}

function transferStudy(t,button,unseal){
  if(!t)return '<p>Reading local study…</p>'
  const b=t.baselines.regional_transfer, thresholds=t.protocol.thresholds
  return `<article class="study">
    ${title('Observed study · 01 Aug 2026 cutoff','Does a draft travel?','Freeze the first double pick by the second team in Game 1. Can recent LCK and LPL openings anticipate adoption in the August LCS?')}
    <div class="studygrid"><div><h3>${t.families.holdout_rate.family_size.toLocaleString('en-US')} frozen pairs</h3><p>Require both champions to be open after seven turns and previously played by the club. Forecast a pair with at least two appearances in eight or more source opportunities, a source rate of at least 10% and at most 10% in five or more earlier LCS opportunities.</p></div>
    <div><h3>${b.tp+b.fp+b.unresolved_alerts} transfer alerts</h3><p>Count an adoption at ${thresholds.adoption_min_series} or more series and a rate of at least 10% over ${thresholds.holdout_min_opportunities} or more qualified opportunities. Grade the full frozen set. Ignore wins.</p></div></div>
    ${!unseal?button('unseal','Reveal August holdout','primary'):`
      <div class="roomtop"><div><div class="eyebrow">Observed · Holdout through 31 Aug 2026</div><h3>${b.tp} hits · ${b.fn} miss · ${b.unresolved.toLocaleString('en-US')} unresolved</h3></div>${button('unseal','Hide holdout')}</div>
      ${grid(['Rule','Hits','False alerts','Misses','Correct rejections','Unresolved'],Object.entries(t.baselines).map(([k,x])=>[k.replaceAll('_',' '),x.tp,x.fp,x.fn,x.tn,x.unresolved]))}
      <h3>Where the rule failed</h3>
      ${t.candidates.filter(c=>c.status==='miss').map(c=>`<p><strong>${c.label}</strong> appeared in ${c.target_holdout.adoptions} of ${c.target_holdout.opportunities} eligible LCS series (95% Wilson interval ${interval(c.target_holdout.interval)}). ${c.reasons.join('. ')}.</p>
      <div class="patches">${[['Source',c.source],['LCS before',c.target_history],...Object.entries(c.target_holdout.patches)].map(([k,x])=>`<div><small>${k}</small><b>${x.adoptions} / ${x.opportunities}</b><div class="measure"><i style="width:${100*x.adoptions/(x.opportunities||1)}%"></i></div></div>`).join('')}</div>`).join('')}
      <p>No source patch overlapped the holdout. Dropping the club-experience filter raises the miss count to ${t.legality_only_baselines.regional_transfer.fn}. No adoption rate cleared the Holm-adjusted test. Later use says nothing about whether a strategy wins.</p>
      <details><summary>Inspect registered examples</summary>${grid(['Opening','Source','LCS prior','Holdout','Status'],t.candidates.map(c=>[c.label,...[c.source,c.target_history,c.target_holdout].map(x=>unit(x.adoptions,x.opportunities)),c.status.replaceAll('_',' ')]))}</details>`}
    <p class="note">Retrospective open-data replay · LoL-Draft v2026.08 / Leaguepedia · CC BY-SA 4.0 · Club experience is a proxy. The archive cannot certify when each draft was published.</p>
    </article>`
}
function evidenceFeed({report:r,button,esc,choices,privateReport}){
  if(!r)return '<p>Reading analysis…</p>'
  const d=r.macro.dragon_setup,dr=r.macro.first_dragon,obs=r.source==='observed'
  const windowList=[...d.examples,...d.counterexamples]
  return `<article class="study">
    <div class="roomtop"><div>${title((obs?'Observed · Local report':'Synthetic · Separate fixture')+' · '+esc(r.query.team_name||r.query.team_id),'First dragon setup',`${r.quality.eligible_games} games / ${r.quality.eligible_series} series before ${esc(r.query.cutoff.slice(0,10))}. This cohort is separate from the LCS draft model.`)}</div>
    <div class="row">${privateReport?button('fixture','Unload report'):`<label>Cutoff<select id="fixtureDate">${choices(['2026-10-13','2026-10-20','2026-10-26','2026-11-01'],r.query.cutoff.slice(0,10))}</select></label>`}
    ${button('import','Load local report')}<input hidden id="report" type="file" accept=".json,application/json"></div></div>
    <div class="studygrid"><div><h3>${d.supports} / ${d.observed_series} converged</h3><p>95% Wilson interval ${interval(d.interval_95)} · ${d.eligible_series-d.observed_series} missing. Require at least three near the lower river at −10s and a gain of two since −30s. First eligible game per series.</p></div><div><h3>${dr.captures_by_team[r.query.team_id]||0} / ${dr.games_with_timed_capture} first dragons</h3><p>First timed capture credited to the team. Positions are proximity estimates. Check the exceptions before assuming they will group.</p></div></div>
    <h3>Setup windows</h3><p>Open a series to compare the two position samples. A team already in place may fail the convergence test.</p>
    <div class="caseList">${windowList.map((x,i)=>button('window',`<span>${esc(x.series_id)}</span><strong>${x.supports?'Converged':'Counterexample'}</strong><span>${x.lower_river_before} → ${x.lower_river_after} near pit</span>`,'',i)).join('')||'<p>No complete windows.</p>'}</div>
    <h3>Player evidence</h3>${grid(['Player','Games','Picks in this cohort'],r.pools.map(p=>[esc(p.player_name||p.player_id),p.eligible_games,p.picks.map(c=>esc(c.champion_name||c.champion_id)+' × '+c.observed_games).join(' · ')]))}
    <p class="note">Reports stay in this browser tab. Load an output from python3 -m metis.evidence. Do not share private extracts.</p>
  </article>`
}
import {tacticStudy} from './proof.js'
export function evidenceRoom(ctx){
  const {D,R,tab,button,transfer,unseal}=ctx
  const s=D.scouts.S
  const base=`<div class="tabs evidenceTabs">${[['archive','Opponent'],['audit','All openings'],['tactics','Model check'],['transfer','Foresight'],['feed','Macro evidence']].map(([k,v])=>button('tab',v,tab===k?'active':'',k)).join('')}</div>`
  if(tab==='tactics')return base+tacticStudy(ctx)
  if(tab==='audit'){
    const a=ctx.audit
    if(!a)return base+'<p class="load">Solving all first-seat openings…</p>'
    return base+`<article class="study">
    ${title('Retrospective · All LCS patches','Is a second plan worth it?',`Across ${a.cases} Cloud9 first-seat games from ${a.series} series, ${a.supported} openings allowed two distinct routes. Only ${a.strict} had replies favoring both directions. Each search freezes team pools before the replay date, requiring two earlier team picks outside the opening. ${a.playerMinimum?'Every assignment requires '+a.playerMinimum+' prior player game(s) in role.':'The catalog permits unobserved roles.'} Current edits do not affect this comparison.`)}
    <div class="row">${button('defenseAudit','Compare C9 second →','textlink',a.playerMinimum)}</div>
    <div class="row tabs">${['Catalog','1+ game in role','2+ games in role'].map((label,i)=>button('auditDepth',label,i===a.playerMinimum?'active':'',i)).join('')}</div>
    <div class="studygrid"><div><h3>${a.gains.fixed} / ${a.supported} beat a fixed pair</h3><p>Give the same map plan two interchangeable finishes and only ${a.gains.same} still beat it. In ${a.losses.same} openings one map plan actually scores higher. These are model comparisons.</p></div>
    <div><h3>${a.coverage} / ${a.supported} covered their actual S4</h3><p>Among those games, ${a.observed_switch} observed fourth picks favored one route strictly. An exact proposed pair appeared in ${a.pair_seen} supported game(s). These counts do not measure wins.</p></div></div>
    <h3>${a.irreducible} cannot be matched reply by reply</h3>
    <p>A floor can tie while individual replies differ. For each opening, let one tactic use any eligible replacements. These are the cases where neither tactic alone matches every score of the two-route policy.</p>
    <div class="row auditlinks">${a.records.filter(r=>r.irreducible).map(r=>button('auditCase',r.opponent+' · G'+r.game+' →','',r.id)).join('')}</div>
    <p>Opening cases are selected after inspection. This is a diagnostic, not an independent validation. Select any row to restore its historical draft using this comparison’s pools.</p>
    ${grid(['Date','Opponent','Game','Fixed','Same plan','Two plans',''],[...a.records].reverse().map(r=>[r.at.slice(0,10),r.opponent,r.game,r.fixed??'—',r.same??'—',r.delayed??'No fork',button('auditCase','Open →','textlink',r.id)]))}
    </article>`
  }
  if(tab==='transfer')return base+`<div class="row studyBack">${button('foresightPage','01　Opening pairs',!ctx.rolePage?'active':'','pairs')}${button('foresightPage','02　Unexpected roles',ctx.rolePage?'active':'','roles')}</div>`+(ctx.rolePage?roleTransfer(ctx.flexStudy,button,ctx.flexReveal):transferStudy(transfer,button,unseal))
  if(tab==='feed')return base+evidenceFeed(ctx)
  if(D.first!=='Cloud9')return base+defenseScout(ctx)
  const fourth=Object.keys(s.fourth).sort((a,b)=>s.fourth[b]-s.fourth[a]||a.localeCompare(b))
  const n=s.games.filter(g=>g.seat==='S').length
  const matched=R?.plans&&D.repertoire
  return base+(matched?evidence(ctx):'')+`<article class="study opponentDetail">
  <div class="roomtop"><div>${title('Observed · Through prior series only',s.team+' on fourth pick',`${s.games.length} games in ${new Set(s.games.map(g=>g.series)).size} series before ${D.before}. ${n} games with second selection. A pick alone tells us little about intent.`)}</div>${D.historical?button('reveal','Reveal actual finish','primary'):''}</div>
  ${!matched&&R?.plans?`<div class="studygrid">${R.plans.map((p,i)=>`<div><div class="eyebrow">Modeled ${i?'B':'A'} · ${p.pair.join(' + ')}</div><h3>${R.unseen[i].faced} / ${R.unseen[i].eligible} closing pairs</h3><p>Both available at turn 17 against ${s.team} in second seat. Across all ${s.games.length} games they faced the pair anywhere in ${p.exposure.length} drafts. Cloud9 picked both in ${D.scouts.F.games.filter(g=>p.pair.every(c=>g.picks.includes(c))).length} of ${D.scouts.F.games.length} games.</p>${button('exposure','Review opportunities','textlink',i)}</div>`).join('')}</div>`:''}
  <div class="roomtop"><div><h3>What was actually open?</h3><p>Prior S4 picks divided by times open after bans, locks and the first six picks. Roles may differ.</p></div>${button('pools','Change cutoff')}</div>
  ${grid(['Champion','Selected / open','S4 frequency','All team picks','Current reply'],fourth.map(c=>[portrait(c)+c,unit(s.fourth[c],s.opportunities[c]),`<div class="measure"><i style="width:${100*s.fourth[c]/s.opportunities[c]}%"></i></div>`,s.counts[c],R?.responses?.some(r=>r.name===c)?button('test','Test pick →','textlink',c):'Outside search']))}
  <details><summary>All earlier drafts · ${s.games.length}</summary>${grid(['Date','Vs','Patch','Game','Seat','Team picks in order'],[...s.games].reverse().map(g=>[g.at.slice(0,10),g.vs,g.patch,g.game,g.seat,g.picks.join(' · ')]))}</details>
  </article>`
}

// Enumerate all subsets of the proposed drills. Credit each uncertainty only once.
export function schedule({R,reply,answer,view,budget,drillPriority,D,assignment},limit=budget){
  if(!R?.plans)return null
  const drills=assignment?[assignment]:[], weights=assignment?{comparison:0}:{}
  const matching=R.certificate.findIndex(c=>c.replacements.length>0)
  R.plans.forEach((p,i)=>{
    const response=reply&&!reply.details[i].denied&&view===i?reply:
      R.responses.filter(r=>!r.details[i].denied).sort((a,b)=>
        Number(b.details[i].score>b.details[1-i].score)-Number(a.details[i].score>a.details[1-i].score)||b.count-a.count||a.details[i].score-b.details[i].score)[0]
    if(!response)return
    if(matching!==-1&&matching!==i&&drillPriority==='balance'&&view!==i)return
    const d=answer&&view===i&&response===reply?answer:response.details[i],critical=R.responses.filter(r=>r.details[i].score>r.details[1-i].score)
    const route=i?'side':'river',loss=R.floor-R.plans[1-i].floor,expected=1+loss
    if(!loss&&!critical.length&&!(reply===response&&view===i)&&drillPriority!==route)return
    weights[route]=expected*(drillPriority===route?3:1)+(reply===response&&view===i?3:0)
    const opener=`Give them ${response.name} on S4. Lock ${p.pair.join(' + ')}. Ask for ${d.last} on S5.`
    const test=i?`Send ${p.solo} top before dragon. Hold four outside the lower choke. Call off the contest if their match arrives first.`:
      'Push mid, enter lower river as five and name the first engage target. Keep the second entry tool for the flank.'
    const fail=i?'Fail if the four lose a player before the top wave reaches tower, or the solo laner has no exit.':'Fail if fewer than four reach river ten seconds before the objective or both entry tools hit the same frontliner.'
    drills.push({name:i?'Hold four, push one':'Chain the river entry',cost:30,risks:[route],setup:opener,test,fail,
      reason:`Within the displayed two finishes, dropping ${p.pair.join(' + ')} costs ${loss} checks in the worst case. ${critical.length} replies strictly favor it. ${response.available?response.name+' was S4 in '+response.count+' of '+response.available+' earlier games when open.':'No earlier opportunities for '+response.name+' at S4.'}`})
  })
  const trial=protocol({D,R,view,reply,answer})
  if(trial){
    weights.sequence=D.sequential?5:2
    drills.push({name:'Race the wave',cost:15,risks:['sequence'],
      setup:drillSetup(trial),
      test:'Measure wave death, departure, arrival and first enemy commitment from the same cue. Record both runs.',
      fail:'Reject the shortcut if the wave survives until contact or the rotator arrives after the enemy commits.',
      reason:'The timing determines whether one player can cover both jobs.'})
  }
  const rescue=escapeRoute(R,reply)||escapeRoute(R)
  if(rescue&&matching===-1){
    const {r,rescue:alt,role,champion}=rescue
    const player=D.scouts.F.lineup[role]||role
    const n=D.scouts.F.played[role][champion]||0
    weights.escape=reply?.name===r.name?4:2
    drills.push({name:'Verify the substitute',cost:15,risks:['escape'],
      setup:`Take ${r.name} on S4. Try ${alt.pair.join(' + ')} into ${alt.last}. Move ${champion} to ${role.toLowerCase()}.`,
      test:`Review ${player}’s ${n} earlier start(s) in this role on ${champion}. Ask the player to call the lane matchup, first two waves and first recall.`,
      fail:'Veto the flex if the player declines or cannot name an exit from lane. Re-run the search without it.',
      reason:`All ${alt.count} substitutes that match the target depend on this assignment.`})
  }
  const h=R.hinge
  if(h){
    weights.review=3
    drills.push({name:'Verify the flex',cost:15,risks:['review'],
      setup:`Review ${h.champion} ${h.role.toLowerCase()} in ${h.records.length} earlier team drafts. Check the role against match footage or an independent lane record.`,
      test:'Ask the scout to defend the assignment. If they cannot, run the draft with that role removed and compare the two guarantees.',
      fail:'Do not commit a map scrim to an unverified flex without coach approval.',
      reason:`${h.counts.forced||0} prior lineups require this assignment under the role model. The pivot depends on it.`})
  }
  if(R.attack){
    const a=R.attack
    weights.denial=2
    drills.push({name:'Draft out of the denial',cost:15,risks:['denial'],setup:a.changes.map(c=>`Ban ${c.new} instead of ${c.old} on turn ${c.turn}.`).join(' ')+` Take ${a.fourth} on S4.`,
      test:`In 30 seconds, assign a replacement pair to two roles. Test ${a.backup.join(' + ')} as a legality witness and have the coach approve or veto the jobs.`,
      fail:'Fail if either player vetoes the assignment or the shotcaller cannot name the next objective.',reason:'This legal sequence removes both prepared endings.'})
  }
  const decisions=R.responses.filter(r=>r.details[0].score!==r.details[1].score)
  if(decisions.length&&matching===-1){
    weights.call=1
    drills.push({name:'Blind fourth-pick call',cost:15,risks:['call'],setup:`Shuffle these S4 calls: ${decisions.slice(0,5).map(r=>r.name).join(', ')}.`,
      test:'Hide the map plans. Have the drafter call the better-scoring pair for each reply within ten seconds. Verify each choice in Draft lab.',
      fail:'Fail on a denied pick, a missed call or a lower score.',reason:'A delayed choice has value only if the team can recognize the switch.'})
  }
  return allocate(drills, weights, limit)
}
function allocate(drills, weights, limit){
  let best={score:-1,minutes:0}
  for(let mask=0;mask<2**drills.length;mask++){
    const selected=drills.filter((_,i)=>mask&(1<<i))
    if(limit>=15&&drills.some(d=>d.pinned&&!selected.includes(d)))continue
    const minutes=selected.reduce((x,y)=>x+y.cost,0)
    const score=[...new Set(selected.flatMap(d=>d.risks))].reduce((n,r)=>n+weights[r],0)
    if(minutes<=limit&&(score>best.score||score===best.score&&minutes<best.minutes))best={score,minutes,selected}
  }
  return {...best,total:Object.values(weights).reduce((a,b)=>a+b,0),drills,weights}
}
function fixedSchedule(ctx,budget=ctx.budget){
  const drills=fixedDrills(ctx.fixedMemo,ctx.D.scouts.F)
  const weights={approval:6,execution:3}
  if(drills.some(d=>d.risks.includes('denial')))weights.denial=1
  if(drills.some(d=>d.risks.includes('sequence')))weights.sequence=4
  return allocate(drills,weights,budget)
}
function fixedRoom(ctx){
  const {button,D,fixedMemo,budget,choices}=ctx
  const {row,current}=fixedMemo
  const plan=fixedSchedule(ctx)
  const fallback=fixedSchedule(ctx,budget-15)
  return `<article class="study">
    <div class="roomtop"><div>${title('Turn 16 · fixed finish · staff approval','One pair to rehearse.',`Ban ${row.ban}${current===row.ban?'':' instead of '+current}. Lock ${row.pair.join(' + ')} after their fourth pick. The model keeps ${row.value} checks across ${row.opposingPairs} opposing finishes. Other replies can get worse.`)}</div>
    <label>Minutes<select id="budget">${choices([15,30,45,60,75,90],budget)}</select></label></div>
    ${fixedMemo.spell?`<p><strong>Test ${fixedMemo.spell} · ${fixedMemo.credit} ${fixedMemo.available?'available':'unavailable'}</strong></p>`:''}
    <p>${plan.minutes} of ${budget} minutes · ${D.minimum} prior team picks for Cloud9, ${D.opponentMinimum} for ${D.scouts.S.team}. ${D.playerMinimum?D.playerMinimum+' earlier game(s) per player in role.':'Catalog roles include unobserved assignments.'} Edits override the gates.</p>
    <div class="drillstrip">${plan.selected.map(d=>`<span style="flex:${d.cost}">${d.cost} min</span>`).join('')}${budget>plan.minutes?`<span style="flex:${budget-plan.minutes}">Free</span>`:''}</div>
    ${plan.selected.map((d,i)=>`<section class="drill"><div><div class="eyebrow">0${i+1} · ${d.cost} min</div><h3>${d.name}</h3><p>${d.reason}</p></div><div><p><strong>${d.setup}</strong></p><p>${d.test}</p><p class="failure">${d.fail}</p></div></section>`).join('')}
    ${protocol(ctx)?`<div class="timingLink"><div><div class="eyebrow">Paired scrim · ${protocol(ctx).runner}</div><p>${verdict(protocol(ctx))}</p></div>${button('waves','Rotation notebook')}</div>`:''}
    <div class="roomtop"><div><h3>If you lose 15 minutes</h3><p>${fallback.selected.map(d=>d.name).join(' · ')||'Review the assignment offline.'}</p></div><div class="row">${button('print','Print / PDF')}${button('save','Download brief','primary')}</div></div>
    <p>The allocation checks all subsets and covers player approval (6 points), wave timing if applicable (4), execution (3) and denial if applicable (1). Estimates assume a practice reset between runs. Reopening the draft compares alternatives under the changed ban.</p>
    <div class="row studyBack">${button('restoreCut','Restore original setup')}${button('clearMemo','Prepare the new fork instead')}</div>
  </article>`
}
export function practiceText(ctx){
  const plan=ctx.fixedMemo?fixedSchedule(ctx):schedule(ctx)
  const {D,match,budget}=ctx
  return [`MĒTIS • Cloud9 vs ${D.scouts.S.team} • Game ${D.games.length} • Patch ${D.patch}`,
    `Model exercise • ${plan.minutes} / ${budget} minutes • Prior games before ${D.before} UTC • Team thresholds ${D.minimum} C9 and ${D.opponentMinimum} opponent before edits`,
    D.playerMinimum?`Earlier player appearances required in role — ${D.playerMinimum}, subject to staff overrides`:'Catalog roles include unplayed assignments',
    ...(ctx.fixedMemo?[`Ban ${ctx.fixedMemo.row.ban} on turn 16, then lock ${ctx.fixedMemo.row.pair.join(' + ')}. Guaranteed ${ctx.fixedMemo.row.value} checks across ${ctx.fixedMemo.row.opposingPairs} modeled enemy finishes.`]:[]),
    ...(ctx.fixedMemo?.spell?[ctx.fixedMemo.spell+' · '+ctx.fixedMemo.credit+' '+(ctx.fixedMemo.available?'available':'unavailable')]:[]),
    ...(protocol(ctx)?[verdict(protocol(ctx))]:[]),
    `Wave and rotation — ${D.sequential?'may be staggered':'must be simultaneous'}`,
    `Timing assumption — ${D.rejoin?'solo rejoins before contact':'only four can disengage'}`,
    ...(ctx.fixedMemo?[]:ctx.R.certificate).flatMap((c,i)=>c.gaps.length?[]:[`Single-tactic alternative — ${i?'side':'river'} with ${c.replacements.map(p=>p.join(' + ')).join(' / ')}`]),
    ...(!ctx.fixedMemo&&ctx.R.hinge?[`Review before committing — ${ctx.R.hinge.champion} ${ctx.R.hinge.role} is required for the pivot, with ${ctx.R.hinge.counts.forced||0} forced assignments in ${ctx.R.hinge.records.length} earlier lineups under the lane model.`]:[]),
    ...(ctx.fixedMemo?[ctx.fixedMemo.row]:ctx.R.plans).map(p=>p.mode+' — '+Object.keys(D.pools.F).map((role,i)=>{
       const custom=ctx.customRoster?.[i]
       const name=custom&&custom!==role?custom:D.scouts.F.lineup[role]||role
       return name+' · '+p.mapping[role]
    }).join(' / ')),
    'First 16 turns — '+match.join(' / '),'Earlier locks — '+(D.locked.join(', ')||'none'),
    ...plan.selected.map((d,i)=>[i+1+'. '+d.name+' · '+d.cost+' min',d.setup,d.test,d.fail,d.reason,...(d.source?[d.source]:[]),'Coach verdict ___________________'].join('\n')),
    'Shorter block — '+( (ctx.fixedMemo?fixedSchedule(ctx,budget-15):schedule(ctx,budget-15)).selected.map(d=>d.name).join(', ')||'No drill fits.'),
    'Coach approval required. Tactical checks are assumptions, not win estimates.'].join('\n\n')
}
export function coachSheet(ctx){
  if(!ctx.fixedMemo&&!ctx.R?.plans)return ''
  const select=ctx.fixedMemo?fixedSchedule:schedule
  return sheet(ctx,select(ctx),select(ctx,ctx.budget-15))
}
export function practiceRoom(ctx){
  if(ctx.fixedMemo)return fixedRoom(ctx)
  const {button,budget,choices,drillPriority,icon}=ctx
  const plan=schedule(ctx)
  if(!plan)return `<section class="empty">${title('Practice','Select an opening first.','Practice blocks require two supported routes at turn 17.')}
   ${ctx.match.length>=16?button('rewind','Revisit turn 17','primary'):button('series','Open Series room','primary')} ${button('restore','Restore replay')}</section>`
  const shorter=schedule(ctx,budget-15)
  return `<article class="study">
    <div class="roomtop"><div>${title('Model · Coach approval required','One block left.',`Use ${plan.minutes} of ${budget} minutes. Cover ${plan.score} of ${plan.total} priority points. These are practice weights, not predicted improvement.`)}</div>
    <div class="row"><label>Minutes<select id="budget">${choices([15,30,45,60,75,90],budget)}</select></label>
    <label>Emphasis<select id="priority">${[['balance','Balanced'],['river','River ×3'],['side','Side ×3']].map(([k,v])=>`<option value="${k}" ${drillPriority===k?'selected':''}>${v}</option>`).join('')}</select></label></div></div>
    ${ctx.assignment?`<div class="rpPinned"><p>15 minutes reserved for the lineup test from Evidence.</p>${button('rpClear','Release the slot','textlink')}</div>`:''}
    <p>With two different pairs for one tactic, ${ctx.R.same.mode==='river'?'river collapse':'side pressure'} protects ${ctx.R.same.value}/5. The two routes protect ${ctx.R.floor}/5.</p>
    <p>${ctx.R.certificate.some(c=>c.replacements.length)?'One tactic can match these replies. Check the substitute pairs before rehearsing both routes.':'Each tactic falls short on at least one individual reply. The worst case can still tie.'}</p>
    ${ctx.R.certificate.map((c,i)=>c.replacements.length?`<p><strong>${ctx.routes[i]} only</strong> · ${c.replacements.map(p=>p.join(' + ')).join(' / ')}</p>`:'').join('')}
    <div class="drillstrip">${plan.selected.map(d=>`<span style="flex:${d.cost}">${d.cost} min</span>`).join('')}${budget>plan.minutes?`<span style="flex:${budget-plan.minutes}">Free</span>`:''}</div>
    ${plan.selected.map((d,i)=>`<section class="drill"><div><div class="eyebrow">0${i+1} · ${d.cost} min</div><h3>${d.name}</h3><p>${d.reason}</p></div><div><p><strong>${d.setup}</strong></p><p>${d.test}</p><p class="failure">${d.fail}</p></div></section>`).join('')}
    ${protocol(ctx)?`<div class="timingLink"><div><div class="eyebrow">Paired scrim · ${protocol(ctx).runner}</div><p>${verdict(protocol(ctx))}</p></div>${button('waves','Rotation notebook '+icon('arrow',15))}</div>`:''}
    <div class="roomtop"><div><h3>If you lose 15 minutes</h3><p>${shorter.selected.map(d=>d.name).join(' · ')||'No full drill fits. Review the legal draft offline.'}</p></div><div class="row">${button('print','Print / PDF')}${button('save','Download brief '+icon('arrow'),'primary')}</div></div>
    <details><summary>How the block is selected</summary><p>Reserve the selected evidence drill first, if any. Test all ${2**plan.drills.length} subsets, maximize covered priority points and prefer shorter blocks on ties. Route priority is one plus the drop in worst-case checks when restricted to the other displayed finish, multiplied by the chosen emphasis. Add three for the selected live route, three for a flex review, two for timing (five if staggered), two for a ban-denial drill, two for a substitute review (four for the selected reply) and one for a blind call. Counts treat modeled replies equally. Scrim times are planning estimates.</p>
    ${grid(['Drill','Minutes','Priority','In block'],plan.drills.map(d=>[d.name,d.cost,plan.weights[d.risks[0]],plan.selected.includes(d)?'Yes':'No']))}</details>
    </article>`
}
