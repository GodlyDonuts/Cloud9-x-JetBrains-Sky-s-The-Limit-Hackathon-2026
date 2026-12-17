import {lineup} from './scout.js'

const joined=pair=>pair?.join(' + ')||'Unsupported'
function pairHistory(g){
  if(!g.seen)return 'No earlier team appearance together.'
  const prev=g.lastSeen.at(-1)
  return `Seen together in ${g.seen} earlier game${g.seen===1?'':'s'}. Latest against ${prev.vs} on ${prev.at.slice(0,10)}, G${prev.game}, in pick slots ${prev.order.join(' and ')}.`
}
function dependency(ctx,report){
  const {button,D}=ctx
  const role=report.mandatory.find(x=>x.count<=1)
  if(!role)return ''
  const row=D.scouts.F.games.find(g=>g.players?.[role.role]?.[1]===role.champion && g.players[role.role][0]===role.player)
  return `<div class="cutDependency"><strong>${role.player||role.role} · ${role.champion} ${role.role.toLowerCase()}</strong>
    <p>Every qualifying solution requires this assignment. ${role.count} earlier appearance${role.count===1?'':'s'}${row?' · '+row.at.slice(0,10)+' vs '+row.vs+' G'+row.game:''}.</p>
    ${button('cutVeto','Veto '+role.champion+' '+role.role.toLowerCase()+' →','textlink',role.role+'|'+role.champion)}
  </div>`
}
function proof(ctx,row){
  const {M,D}=ctx
  const their=D.scouts.S.team
  if(!row?.value)return '<p>No fixed finish survives every modeled answer. The two-route search may still have an answer.</p>'
  const blockers=row.breakers
  const above=row.weak>blockers.length
  return `<h4>Why ${row.ban}?</h4>
    <p>Before the ban, ${row.weak} opposing pair${row.weak===1?'':'s'} hold this finish below the target. ${above?'Showing the first four.':''} ${row.weak===0?'This finish is safe even without the ban.':row.qualifying?'This ban removes all of them.':'This ban leaves a gap.'}</p>
    <div class="blockers">${blockers.map(g=>{
      const partner=g.pair.find(c=>c!==row.ban)
      const record=D.scouts.S.games.filter(x=>x.picks.includes(partner)).at(-1)
      const role=Object.keys(g.enemy).find(z=>g.enemy[z]===partner)
      const pick=record?.players?.[role]
      return `<details><summary><strong>${g.pair.map(c=>c===row.ban?'<s>'+c+'</s>':c).join(' + ')}</strong><span>${g.checks?g.score+' / 5':'Denial'}</span></summary>
      <p>${their} · ${pairHistory(g)} ${!g.seen&&pick&&pick[1]===partner?pick[0]+' played '+partner+' '+role.toLowerCase()+' on '+record.at.slice(0,10)+' vs '+record.vs+'.':''}</p>
      ${g.checks?`<div class="checks">${g.checks.map((passes,i)=>`<div class="${passes?'yes':'no'}"><span>${passes?'✓':'×'}</span>${M.checks[row.mode][i]}</div>`).join('')}</div>`:'<p>They can select a required champion at S4.</p>'}
      </details>`
    }).join('')}</div>`
}
export function cutSheet(ctx,report,expanded,selected){
  const {D,R,button}=ctx
  if(report.reason)return `<p>${report.reason}</p>`
  const sensitivity=report.wider
  const options=expanded?sensitivity.solutions:report.rows.filter(r=>r.qualifying)
  const candidates=options.length
  const count=expanded?sensitivity.eligible:report.eligible
  const row=options.find(r=>r.ban===selected)||options[0]||report.rows.find(r=>r.ban===selected)||report.previous
  const current=report.previous
  const target=report.target
  const name=D.scouts.S.team
  return `<div class="eyebrow">Cloud9 · action 16 · prior 15 actions fixed</div>
    <h3>${!candidates?'Keep the second finish.':candidates===1?'Only '+row.ban+' holds.':candidates+' of '+count+' bans hold.'}</h3>
    <p>With the ${report.current} ban, a fixed finish guarantees ${current.value??'no supported score'}${current.value!=null?' / 5':''}. Can one finish match the two-route minimum of <strong>${target} checks</strong> if we change that ban?</p>
    ${sensitivity.enabled?`<div class="row tabs cutTabs">${button('cutDepth','Current pools',expanded?'':'active','base')}${button('cutDepth','Allow their one-offs',expanded?'active':'','wide')}</div>`:''}
    <p class="cutContext">${expanded?`Hold Cloud9 fixed. Lower ${name}’s team minimum from ${D.opponentMinimum} to 1. Test ${sensitivity.pairs} possible opposing pairs before the ban instead of ${report.pairs}.`:`Test ${report.prepared} fixed finishes against ${report.pairs} opposing pairs before the ban. Include each available pool ban plus the current one.`}</p>
    ${expanded&&sensitivity.reason?`<p>${sensitivity.reason}</p>`:`<div class="banOptions">${report.rows.filter(x=>x.qualifying).slice(0,6).map(x=>{
      const val=expanded?x.expanded:x.value
      const safe=val>=target
      return `<button class="${x.ban===row.ban?'picked':''} ${safe?'':'failed'}" data-do="cutPick" data-val="${x.ban}" ${!safe?'disabled':''}><span>Ban ${x.ban}</span><strong>${expanded&&val!==x.value?x.value+' → ':''}${val??'—'} / 5</strong></button>`
    }).join('')}</div>`}
    ${candidates>6||options.some(x=>!report.rows.slice(0,6).find(r=>r.ban===x.ban))?`<label>Inspect any qualifying ban<select id="cutPick">${options.map(x=>`<option ${x.ban===row.ban?'selected':''}>${x.ban}</option>`).join('')}</select></label>`:''}
    ${!candidates?`<p>Within the declared roles, no tested ban can protect a single finish at this level. Check the assignments or return to the draft.</p>${button('close','Back to draft') }`:
    `<div class="cutChoice"><span>${row.mode==='river'?'River collapse':'Side pressure'}</span><strong>${joined(row.pair)}</strong><span>${row.opposingPairs} enemy pairs remain</span></div>
    ${proof(ctx,row)}
    ${row.released?`<p><strong>${report.current} is back in play.</strong> Even ${joined(row.released.pair)} leaves ${row.released.score} / 5. Check the lane matchup separately.</p>`:''}
    ${dependency(ctx,expanded?sensitivity:report)}
    <div class="row">${button('rehearseCut','Rehearse this finish','primary',row.ban)}${button('applyCut','Re-solve the draft','',row.ban)}</div>
    <h4>Proposed five · earlier player records</h4>${lineup(ctx,row.mapping)}
    <p>Median CS gained from 10 to 15 minutes on the champion. The white mark is the player’s median in role. These samples cannot establish readiness.</p>`}
    <details><summary>Every current candidate ban · ${report.eligible}</summary>
    <p>First column after the ban is the strongest fixed finish under current pools. Last columns compare its best guaranteed score with the best after widening the opponent’s pool. The optimal five may change.</p>
    ${report.rows.map(x=>`<div class="cutAll"><strong>${x.ban}</strong><span>${joined(x.pair)}</span><b>${x.value??'—'}</b><b>${x.expanded??'—'}</b></div>`).join('')}</details>
    <p class="note">Only the minimum must match. Individual replies can still get worse. We count a pick that denies our pair as zero. One ban must hit every losing pair while keeping our own pair legal. The model ignores patch balance, lane outcomes and player execution.</p>`
}
export function fixedDrills(cut,s){
  const {row,current}=cut
  const opponent=row.released||row.worst
  const [fourth,last]=opponent.pair
  const assignment=Object.entries(row.mapping).map(([role,c])=>(s.lineup[role]||role)+' on '+c).join(' · ')
  const uncommon=Object.entries(row.mapping).sort(([a,x],[b,y])=>(s.played[a][x]||0)-(s.played[b][y]||0))[0]
  const [role,c]=uncommon
  const drills=[{name:'Check the assignment',cost:15,risks:['approval'],
    setup:assignment+'.',test:`Ask ${s.lineup[role]||role} to review the lane and name the reset or exit before the first objective.`,
    fail:'Veto the finish if a player declines. Restore the original ban and prepare both routes.',
    reason:`${s.played[role][c]||0} previous games with ${c} in ${role.toLowerCase()} on this player.`},
    {name:'Test the released pick',cost:30,risks:['execution'],
      setup:`Ban ${row.ban} on turn 16. Give them ${fourth} on S4, lock ${joined(row.pair)}, then give them ${last}.`,
      test:row.mode==='river'?'Push mid and group before dragon. Save the second entry spell to stop a flank.':`Send ${row.solo} top while four delay. Call a retreat if they can force a fight before the wave arrives.`,
      fail:row.mode==='river'?'Fail if four cannot enter lower river ten seconds before spawn or both starts hit the same frontliner.':'Fail if the solo has no exit or the four lose a player before the wave connects.',
      reason:`Freeing ${current} changes the answer set. Test a legal ${opponent.score}-check case against the fixed five.`}]
  if(row.breakers.length)drills.push({name:'Restore the threat',cost:15,risks:['denial'],
    setup:`Reset to turn 15. Leave ${joined(row.breakers[0].pair)} open and let the opponent take both.`,
    test:'Ask the drafter to name a different finish and the new map assignment. Verify it in Draft lab.',
    fail:'Fail if they repeat a denied pick or cannot call the change in ten seconds.',
    reason:`A ban protects this finish only when it removes all ${row.weak} failing pairs.`})
  return drills
}
