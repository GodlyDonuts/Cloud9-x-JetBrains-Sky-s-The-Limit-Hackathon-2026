import {lineup} from './scout.js'
import {sheet} from './print.js'

const pair=p=>p.join(' + ')
const code=(row,last)=>[...row.pair,...(last?[last]:[])].join('|')
const list=xs=>xs.join(' · ')
const route=k=>k==='river'?'River collapse':'Side pressure'
const grade=n=>n==null?'—':n+'/5'
const pairLabel=row=>row.roleGap?'No last pick':row.hidden==null?'No map plan':row.plans.length===2?'Both routes':route(row.plans[0])
const scoreBand=n=>`<span class="pressure">${Array.from({length:5},(_,i)=>`<i class="${i<n?'on':''}"></i>`).join('')}<b>${n??'—'}</b></span>`
const current=d=>d.fourths.find(f=>f.name===d.selected)
const penaltyPairs=d=>d.replies.filter(x=>x.ambiguity>0)
const scoreTies=(d,f)=>d.fourths.filter(x=>x.viable&&x.hidden===f.hidden).length

function defenseOverview({button,D,icon},f){
  const d=D.defense,changes=penaltyPairs(d),x=changes[0]
  const threat=d.worst
  const paired=changes.length
  const tied=scoreTies(d,f)
  return `<div class="defenseHead"><div><div class="eyebrow">C9 second · Turn 17</div>
    <h2>${f.name} on fourth pick.</h2><p>${f.roleGaps?`${f.roleGaps} pair(s) leave Cloud9 without a role-complete last pick.`:
      f.viable?`${f.scored} of ${f.replies} opposing pairs scored. ${f.twoPlan} support both map plans. ${tied>1?tied+' fourth picks tie at this score.':''}`:d.reason||'No scored reply after this pick.'}</p></div>
    <div class="quants"><div><span>Plan hidden</span><b>${grade(f.hidden)}</b></div><div><span>Plan known</span><b>${grade(f.informed)}</b></div></div></div>
    <div class="defenseFind">
    ${x?`<div><div class="eyebrow">Price of uncertainty · ${paired} ${paired===1?'pair':'pairs'}</div><h3>${pair(x.pair)}</h3>
      <p>They can keep ${x.hidden} checks if you guess. Knowing their tactic cuts it to ${x.informed}. ${f.informed===f.hidden?'The overall worst case stays the same.':''}</p>
      ${button('defensePair','Compare last picks '+icon('arrow',16),'primary',code(x))}</div>`:`<div><div class="eyebrow">${f.roleGaps?'Role shortage':'Blind defense'}</div>
      <h3>${f.roleGaps?'They can block the fifth.':!f.viable?'No supported defense.':f.twoPlan?'No worst-case penalty.':'No two-plan replies.'}</h3>
      <p>${f.roleGaps?pair(f.gap)+' takes away every eligible last pick.':!f.viable?'Check the role assignments or change the opening.':f.twoPlan?'No scored pair improves for Cloud9 when their tactic is known in advance.':'The pools support at most one map plan per scored opposing pair.'}</p>
      ${f.gap?button('defensePair','Inspect the gap '+icon('arrow',16),'primary',f.gap.join('|')):button('pools','Review assumptions '+icon('arrow',16))}</div>`}
    <div><div class="eyebrow">${threat?'Worst scored pair':'Coverage'}</div>
      <h3>${threat?pair(threat.pair):'No score available'}</h3><p>${threat?`Even with ${threat.bestLast} as last pick, ${D.scouts.S.team} keep ${grade(threat.hidden)}. ${threat.optimalLast.length>1?threat.optimalLast.length+' answers tie.':''}`:'A legal lineup alone does not establish a map plan.'}</p>
      ${threat?button('defensePair','Inspect the threat '+icon('arrow',16),'textlink',code(threat)):button('series','Edit draft','textlink')}</div></div>
    ${f.unscored?`<p class="warning">${f.unscored} legal pairs have no scored tactic. Their danger is unknown. ${button('defensePair','See an example →','textlink',f.coverageGap.join('|'))}</p>`:''}`
}

function responseList({D,button,icon},sort){
  const d=D.defense,changes=penaltyPairs(d)
  const rows=d.replies.slice().sort((a,b)=>Number(b.roleGap)-Number(a.roleGap)||(b.hidden??-1)-(a.hidden??-1)||b.ambiguity-a.ambiguity||a.answers-b.answers)
  const shown=sort==='change'?changes:rows
  return `<div class="defenseRows">
    <div class="roomtop"><h3>After ${d.selected}</h3><div class="row tabs">
      ${button('defenseSort','All pairs · '+rows.length,sort==='worst'?'active':'','worst')}
      ${changes.length?button('defenseSort','Costly guesses · '+changes.length,sort==='change'?'active':'','change'):''}</div></div>
    <div class="matrixBox"><div class="opponentRow key"><span>${D.scouts.S.team} · picks 4 + 5</span><span>Possible tactic</span><span>C9 last pick</span><span>Hidden</span><span>Known</span><span></span></div>
    ${shown.map(r=>button('defensePair',`<b>${pair(r.pair)}</b><span>${pairLabel(r)}</span><span>${r.bestLast||'—'}</span>
      <span class="${r.ambiguity?'costly':''}">${grade(r.hidden)}</span><span>${grade(r.informed)}</span>${icon('arrow',14)}`,'opponentRow plain',code(r))).join('')}</div></div>`
}

export function defenseRoom(ctx,opening,sort){
  const {button,D,icon,budget}=ctx,d=D.defense,f=current(d)
  const handoff=`<div class="row">${button('defenseAudit','Audit all '+ctx.M.defenseCases.length+' games','textlink',D.playerMinimum)}${D.historical?button('reveal','Reveal actual finish '+icon('arrow',14),'textlink'):''}</div>`
  if(!f||!d.search.theirPairs)return `<section class="board">${opening}<div class="empty"><div class="eyebrow">C9 second · Turn 17</div><h2>No supported defense</h2>
    <p>${d.reason} Cloud9 have ${d.search.ourPairs} eligible pairs. ${D.scouts.S.team} have ${d.search.theirPairs}.</p>
    <div class="row">${button('pools','Edit assumptions','primary')}${D.playerMinimum?button('catalog','Try catalog roles'):''}${button('series','Series room')}${button('reset','Restore example')}</div>${handoff}</div></section>`
  const menu=d.practice[budget/15-1]
  return `<section class="board">${opening}
    <div class="defenseLayout"><aside class="fourthRail"><div class="eyebrow">Our fourth · ${d.fourths.length} choices</div><p>Their checks · lower is better</p>
    <div class="pickList">${d.fourths.map(x=>button('defend',`<span>${x.name}</span>${x.roleGaps?'<small>Role gap</small>':scoreBand(x.hidden)}`,'plain guardPick '+(x.name===f.name?'here':''),x.name)).join('')}</div>
    ${d.selected!==d.recommended&&d.recommended?button('defend','Return to '+d.recommended,'textlink',d.recommended):''}</aside>
    <section class="defenseBody">${defenseOverview(ctx,f)}
      <div class="defenseNote">${menu&&f.viable?`<div><div class="eyebrow">Practice · ${menu.menu.length*15} min</div><strong>${list(menu.menu)}</strong><p>Match the best answer against ${menu.covered} of ${menu.total} scored pairs.</p></div>${button('practice','Plan the block '+icon('arrow',16))}`:`<p>Verify role coverage before rehearsing a response.</p>${button('pools','Review pools')}`}</div>
    </section></div></section>
    <div class="defenseFoot"><p>We pick once, they pick twice, then we answer. Scores count their tactical checks. Lower is better for Cloud9.</p>${handoff}</div>
    <details><summary>Scoring and ties</summary><p>Each S4 faces the worst supported enemy pair. Choose a final pick that minimizes their strongest possible map plan. “Known” lets you see the tactic before your last pick. Each column takes its own worst case, which may be a different pair. Scores are model checks, with no game outcomes.</p><p>Role gaps disqualify a fourth pick. Among viable options prefer fewer checks, then fewer unscored pairs, lower known score, more prior team picks and alphabetical order. Opposing pairs without a modeled tactic are excluded from scores. Hidden and known share the same player pools.</p></details>
    ${responseList(ctx,sort)}`
}

function checkBlock(ctx,k,d){
  const {M,D}=ctx
  const assignments=M.roles.map(role=>role+' · '+d.mapping[role])
  const roleJobs=k==='side'?[d.solo+' side',d.holder?d.holder+' holds':'No clear',d.mover?d.mover+' rotates':'No rotation'].join(' · '):'Group five at lower river'
  return `<div class="defenseChecks ${k}"><div class="eyebrow">${D.scouts.S.team} · ${route(k)} · ${grade(d.score)}</div>
    <p>${roleJobs}</p>${d.tests.map((v,i)=>`<div><span>${v?'Pass':'Fail'}</span>${M.checks[k][i]}</div>`).join('')}
    <details><summary>Opponent lineup</summary><p>${assignments.join('<br>')}</p></details></div>`
}
export function defensePair(ctx,row,last){
  const {D,M,button}=ctx
  const pick=row.alternatives.find(x=>x.last===last)
  const header=`<div class="eyebrow">C9 took ${D.defense.selected} · their turn</div><h3>${pair(row.pair)}</h3>`
  if(row.roleGap)return `${header}<p>They remove ${list(row.blockedLast)}. No role-complete fifth remains for Cloud9. This is a gap in the current role pools.</p>${button('defenseLock','Inspect at turn 20','primary')} ${button('pools','Review pools')}`
  const informed=row.plans.map(k=>route(k)+' → '+row.informedLast[k]).join(' · ')
  return `${header}
  <p>${row.hidden==null?'No modeled tactic for this pair. These are role-legal choices only.':`Lower is better for Cloud9. Without the call, ${row.optimalLast.length} of ${row.answers} last picks hold ${D.scouts.S.team} to ${grade(row.hidden)}. Knowing the call allows ${grade(row.informed)}.`}</p>
  ${row.plans.length?`<div class="knownAnswer"><span>If the plan leaks</span>${informed}</div>`:''}
  <div class="answerGrid"><div class="answerBand key"><span>C9 last</span><span>River</span><span>Side</span><span>Worst</span></div>
  ${row.alternatives.map(a=>button('defenseLast',`<span>${a.last}</span>${['river','side'].map(k=>`<span class="${k}">${a.checks[k]?scoreBand(a.checks[k].score):'—'}</span>`).join('')}<strong>${grade(a.hidden)}</strong>`,'plain answerBand '+(a.last===last?'active':''),a.last)).join('')}</div>
  <p>${row.blockedLast.length?'Taken away · '+list(row.blockedLast)+'. ':''}${row.hidden!=null&&pick.hidden>row.hidden?'This option concedes '+(pick.hidden-row.hidden)+' extra check(s).':''}</p>
  <div class="roomtop"><h3>${pick.last} last</h3>${button('defenseLock','Take to Series room','primary')}</div>
  <div class="studygrid">${row.plans.map(k=>checkBlock(ctx,k,pick.checks[k])).join('')}</div>
  <h4>Cloud9 · one eligible lineup</h4>
  <p>${M.roles.map(r=>r+' · '+pick.cloud9[r]).join(' / ')}</p>
  <details><summary>Earlier assignments and farm</summary><p>Median CS gained between 10 and 15 minutes. The tick marks the player’s baseline in role.</p>${lineup(ctx,pick.cloud9)}</details>`
}

function training(ctx,minutes=ctx.budget){
  const d=ctx.D.defense,row=d.practice[minutes/15-1]
  if(!row)return {minutes:0,selected:[]}
  const selected=row.drills.map(r=>{
    const target=d.replies.find(x=>code(x)===code(r))
    return {...r,cost:15,name:r.champion+' last',
      setup:`Show ${d.selected}, then ${pair(r.pair)}.`,
      test:target.plans.length===2?'Conceal river or side until lock. Call the first job for both reads.':`Play into ${route(target.plans[0]).toLowerCase()}. Assign the first response before contact.`,
      fail:target.plans.length===2?'Reject if either read leaves the side wave or the first river entrance unassigned.':target.plans[0]==='river'?'Reject if the first engage catches both carries or cuts off the exit.':'Reject if the side tower falls before the other four can disengage.'}
  })
  return {...row,minutes:selected.length*15,selected}
}
export function defenseSheet(ctx){
  const {D}=ctx,d=D.defense,f=current(d)
  const t=training(ctx)
  if(!t.selected.length||!f?.viable)return ''
  const decision=`<div class="pageDecision"><div><small>Cloud9 second / Turn 17</small><h3>Start with ${d.selected}.</h3>
    <p>${f.scored} of ${f.replies} pairs scored. The worst of those permits ${grade(f.hidden)} enemy checks with their tactic hidden and ${grade(f.informed)} if known.</p></div>
    <div><small>Coverage / Scored pairs</small><p>These last picks match the best blind response to ${t.covered} of ${t.total}. ${t.miss?'An exception is '+pair(t.miss)+'.':'A smaller menu misses at least one.'}</p></div></div>`
  return sheet(ctx,t,training(ctx,ctx.budget-15),decision)
}
export function defenseText(ctx){
  const {D,match}=ctx,d=D.defense,f=current(d),t=training(ctx),shorter=training(ctx,ctx.budget-15)
  return [`MĒTIS / Cloud9 second vs ${D.scouts.S.team} / G${D.games.length} / ${D.patch} / ${D.side} side`,
    'Series locks · '+(list(D.locked)||'None'),
    'Turns 1–16 · '+list(match),
    `Take ${d.selected} fourth. Worst opposing checks among scored pairs ${grade(f.hidden)} with their plan hidden, ${grade(f.informed)} if revealed. Lower is better for C9.`,
    `${f.unscored} unscored. ${f.roleGaps} role gaps. Based on earlier drafts before ${D.before} UTC. C9 / opponent team minimum ${D.minimum} / ${D.opponentMinimum}. ${D.playerMinimum?D.playerMinimum+' game(s) per player on role.':'Catalog roles.'} Edits override.`,
    `${t.minutes} of ${ctx.budget} min · ${t.covered} of ${t.total} scored pairs at best blind defense.`,
    ...t.selected.map(r=>`15 min · ${r.name}. ${r.setup} ${r.test} ${r.fail}`),
    'Lose 15 minutes · '+(shorter.menu?.join(' / ')||'Review the draft only'),
    'Opposing pair → rehearsed answer / best bound with an unrestricted last pick. Recompute on any change.',
    ...d.replies.map(r=>pair(r.pair)+' → '+(r.roleGap?'No last pick':r.hidden==null?'Unscored':(t.menu.find(c=>r.optimalLast.includes(c))||'Outside practice menu')+' / '+grade(r.hidden))),
    'Prep hypothesis only. No win estimate. Drafts from LoL-Draft v2026.08 via Leaguepedia (CC BY-SA 4.0) and player roles from ChainCC (CC BY 4.0).',
    'https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08 · https://chaincc.lol/free/data'].join('\n')
}
export function defensePractice(ctx){
  const {D,button,choices,budget,icon}=ctx,d=D.defense,f=current(d)
  const t=training(ctx),shorter=training(ctx,budget-15)
  if(!f?.viable||!t.selected.length)return `<section class="empty"><h2>Check the defense first</h2><p>${d.reason||(!f?.viable?'An opponent pair can remove every last pick.':'This pool is too broad to certify practice coverage. Narrow the role pools.')}</p>
    ${button('lab','Back to draft','primary')} ${button('pools','Review pools')}</section>`
  return `<article class="study"><div class="roomtop"><div><div class="eyebrow">C9 second · ${d.selected} fourth</div>
    <h2>${t.covered} of ${t.total} pairs covered.</h2>
    <p>Rehearse ${list(t.menu)}. Use ${t.minutes} of ${budget} minutes. Each drill tests one last pick against a pair that needs it in this menu. ${f.unscored} pairs have no score.</p></div>
    <label>Minutes<select id="budget">${choices([15,30,45,60,75,90],budget)}</select></label></div>
    <div class="drillstrip">${t.selected.map(r=>`<span style="flex:15">${r.champion}</span>`).join('')}${budget>t.minutes?`<span style="flex:${budget-t.minutes}">Free</span>`:''}</div>
    <p>Cover as many scored pairs as possible with a last pick that matches the best blind response. Give each pair equal weight. Break ties with fewer picks, then more prior team games. Execution remains untested.</p>
    ${t.selected.map((r,i)=>`<section class="drill"><div><div class="eyebrow">0${i+1} · 15 min</div><h3>${r.name}</h3>
      <p>Only rehearsed answer for ${r.unique} ${r.unique===1?'pair':'pairs'} at the best score.</p>
      ${button('defensePair','Inspect drill '+icon('arrow',14),'textlink',code(r,r.champion))}</div>
      <div><p><strong>${r.setup}</strong> The opposing score is ${grade(r.hidden)}. ${r.test}</p><p class="failure">${r.fail}</p></div></section>`).join('')}
    ${t.miss?`<p>Outside this menu · ${button('defensePair',pair(t.miss)+' →','textlink',t.miss.join('|'))}</p>`:''}
    <div class="roomtop"><div><h3>If you lose 15 minutes</h3><p>${shorter.menu?list(shorter.menu)+' · '+shorter.covered+' of '+shorter.total+' covered.':'Review the legal sequence with staff.'}</p></div>
    <div class="row">${button('print','Print / PDF')}${button('save','Download all replies '+icon('arrow'),'primary')}</div></div></article>`
}
export function defenseStudy(a,button){
  return `<div class="eyebrow">Retrospective · ${a.series} series</div>
    <h3>${a.viable} of ${a.cases} support a defense.</h3><p>Answering without knowing their plan costs a check on at least one pair in ${a.casesWithLocalPenalty} of ${a.viable} supported games at the preferred fourth pick. The worst-pair comparison changes in ${a.casesWithWorstPenalty}. ${a.casesWithUnscoredPairs} have legal pairs with no tactic score.</p>
    <div class="row tabs">${['Catalog','1+ game','2+ games','3+ games'].map((v,i)=>button('defenseAudit',v,a.playerMinimum===i?'active':'',i)).join('')}</div>
    <p>Two prior team picks outside the opening. ${a.playerMinimum?'Require '+a.playerMinimum+' earlier player game(s) per role.':'Unobserved roles allowed.'} No current edits. Use earlier series only. ${a.noCloud9Menu} games lack a Cloud9 finish and ${a.noOpponentMenu} lack an opposing finish. These groups overlap.</p>
    <h4>After opening the sealed finishes</h4>
    <p>In ${a.cases} games we covered ${a.observed.fourthCovered} actual fourth picks, ${a.observed.pairCovered} including the enemy pair and ${a.observed.lastCovered} full finishes. ${a.observedScored} could be scored. ${a.observedLocalPenalty} had a local penalty. Draft records cannot identify intent.</p>
    <div class="caseList">${a.records.slice().reverse().map(r=>button('defenseCase',`<span>${r.at.slice(0,10)}</span><strong>${r.opponent} · G${r.game}</strong><span>${r.recommended?.name||'No pick'} ${r.localPenaltyPairs?'· Δ':''}</span>`,'',r.id)).join('')}</div>
    <p>Δ marks a pair where information mattered to the model. These examples were selected retrospectively.</p>`
}
export function defenseScout({D,button,icon}){
  const s=D.scouts.S,d=D.defense
  const past=s.games.filter(g=>g.seat==='F').reverse()
  return `<article class="study"><div class="roomtop"><div><div class="eyebrow">Observed · Before ${D.before} UTC</div><h2>${s.team} with first selection</h2>
    <p>${past.length} of ${s.games.length} earlier games. The final two picks are visible before Cloud9 answers. Player roles and the intended map plan can remain unclear.</p></div>${D.historical?button('reveal','Reveal actual finish','primary'):''}</div>
    <div class="row">${button('defenseAudit','Audit Cloud9 defenses '+icon('arrow',14),'textlink',D.playerMinimum)}${button('pools','Review assumptions','textlink')}</div>
    <div class="tablewrap"><table><thead><tr><th>Date / game</th><th>Opponent</th><th>First three</th><th>Last two</th><th>After ${d?.selected||'turn 16'}</th></tr></thead>
    <tbody>${past.map(g=>{
      const row=d?.replies.find(r=>r.pair.every(c=>g.picks.slice(3).includes(c)))
      return `<tr><td>${g.at.slice(0,10)} · G${g.game}</td><td>${g.vs}</td><td>${list(g.picks.slice(0,3))}</td><td>${pair(g.picks.slice(3))}</td><td>${row?button('defensePair','Test pair →','textlink',code(row)):d?'Outside search':'—'}</td></tr>`
    }).join('')}</tbody></table></div></article>`
}
