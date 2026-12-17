import {videoLink} from './proof.js'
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
    ${videoLink(row)}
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
      ${videoLink(g.seen?g.lastSeen.at(-1):record)}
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
  const previousQualifiers=report.rows.filter(x=>x.qualifying)
  const retained=new Set(options.map(x=>x.ban))
  const changes=expanded?previousQualifiers.filter(r=>!retained.has(r.ban)):[]
  const chips=options.slice(0,6).concat(changes.slice(0,3))
  const count=expanded?sensitivity.eligible:report.eligible
  const row=options.find(r=>r.ban===selected)||options[0]||report.rows.find(r=>r.ban===selected)||report.previous
  const current=report.previous
  const target=report.target
  const name=D.scouts.S.team
  return `<div class="eyebrow">Cloud9 · action 16 · prior 15 actions fixed</div>
    <h3>${expanded&&sensitivity.reason?'Comparison unavailable.':!candidates?'Keep the second finish.':candidates===1?'Only '+row.ban+' holds.':candidates+' of '+count+' bans hold.'}</h3>
    <p>With the ${report.current} ban, a fixed finish guarantees ${current.value??'no supported score'}${current.value!=null?' / 5':''}. Can one finish match the two-route minimum of <strong>${target} checks</strong> if we change that ban?</p>
    ${sensitivity.enabled?`<div class="row tabs cutTabs">${button('cutDepth','Current pools',expanded?'':'active','base')}${button('cutDepth','Allow their one-offs',expanded?'active':'','wide')}</div>`:''}
    <p class="cutContext">${expanded?`Hold Cloud9 fixed. Lower ${name}’s team minimum from ${D.opponentMinimum} to 1. Test ${sensitivity.pairs} possible opposing pairs before the ban instead of ${report.pairs}.`:`Test ${report.prepared} fixed finishes against ${report.pairs} opposing pairs before the ban. Include each available pool ban plus the current one.`}</p>
    ${expanded&&sensitivity.reason?`<p>${sensitivity.reason}</p>`:`<div class="banOptions">${chips.map(x=>{
      const old=report.rows.find(r=>r.ban===x.ban)
      const val=retained.has(x.ban)?x.value:x.expanded
      const safe=val>=target
      return `<button class="${x.ban===row.ban?'picked':''} ${safe?'':'failed'}" data-do="cutPick" data-val="${x.ban}" ${!safe?'disabled':''}><span>Ban ${x.ban}</span><strong>${expanded&&val!==old?.value?(old?.value??'—')+' → ':''}${val??'—'} / 5</strong></button>`
    }).join('')}</div>`}
    ${candidates>6?`<label>Inspect any qualifying ban<select id="cutPick">${options.map(x=>`<option ${x.ban===row.ban?'selected':''}>${x.ban}</option>`).join('')}</select></label>`:''}
    ${!candidates?`${experiments(ctx,row)}<p>Within the declared roles, no tested ban can protect a single finish at this level. Check the assignments or return to the draft.</p>${button('close','Back to draft') }`:
    `<div class="cutChoice"><span>${row.mode==='river'?'River collapse':'Side pressure'}</span><strong>${joined(row.pair)}</strong><span>${row.opposingPairs} enemy pairs remain</span></div>
    ${proof(ctx,row)}
    ${row.released?`<p><strong>${report.current} is back in play.</strong> Even ${joined(row.released.pair)} leaves ${row.released.score} / 5. Check the lane matchup separately.</p>`:''}
    ${experiments(ctx,row)}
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
  const opponent=row.challenge||row.released||row.worst
  const [fourth,last]=opponent.pair
  const caster=Object.keys(row.mapping).find(r=>row.mapping[r]===cut.spell)
  const assignment=Object.keys(s.lineup).map(role=>(s.lineup[role]||role)+' on '+row.mapping[role]).join(' · ')
  const uncommon=Object.entries(row.mapping).sort(([a,x],[b,y])=>(s.played[a][x]||0)-(s.played[b][y]||0))[0]
  const [role,c]=uncommon
  const drills=[{name:'Check the assignment',cost:15,risks:['approval'],
    setup:assignment+'.',test:caster?`Ask ${s.lineup[caster]||caster} when ${cut.spell} can commit the spell and how to recover if the setup fails.`:`Ask ${s.lineup[role]||role} to review the lane and name the reset or exit before the first objective.`,
    fail:'Veto the finish if a player declines. Revisit the original two routes.',
    reason:`${s.played[role][c]||0} previous games with ${c} in ${role.toLowerCase()} on this player.`},
    {name:row.challenge?'Answer '+fourth+' on fourth pick':row.released?'Test the released pick':'Test the hardest reply',cost:30,risks:['execution'],
      setup:`Ban ${row.ban} on turn 16. Give them ${fourth} on S4, lock ${joined(row.pair)}, then give them ${last}.${cut.visible?' Opposing roles · '+Object.entries(opponent.enemy).map(([r,c])=>c+' '+r.toLowerCase()).join(', ')+'.':''}`,
      test:row.mode==='river'?'Push mid and group before dragon. Save the second entry spell to stop a flank.':`Send ${row.solo} top while four delay. Call a retreat if they can force a fight before the wave arrives.`,
      fail:row.mode==='river'?'Fail if four cannot enter lower river ten seconds before spawn or both starts hit the same frontliner.':'Fail if the solo has no exit or the four lose a player before the wave connects.',
      reason:`${opponent.seen?fourth+' and '+last+' previously played together against '+opponent.lastSeen.at(-1).vs+'. ':''}${row.released?'Freeing '+current+' changes the answer set. ':''}Test a legal ${opponent.score}-check case against the fixed five.`}]
  if(cut.probe){
    const p=cut.probe
    drills.splice(1,0,{name:'Call the flex blind',cost:15,risks:['read'],
      setup:`Hide the chart. Randomize ${p.fourth} and ${p.shared} as fourth picks. Keep the opening frozen.`,
      test:`Give the drafter ten seconds to call every remaining ${p.champion} role and name a safe Cloud9 finish. Verify the partners in Draft lab.`,
      fail:`Fail on ${p.shared} if either role is ruled out. On ${p.fourth}, require ${p.champion} ${p.role.toLowerCase()} and reject ${p.denied}.`,
      reason:'The opening admits two placements under staff assumptions. These calls test the selected pool only.'})
  }
  if(row.breakers.length)drills.push({name:'Restore the threat',cost:15,risks:['denial'],
    setup:`Reset to turn 15. Leave ${joined(row.breakers[0].pair)} open and let the opponent take both.`,
    test:'Ask the drafter to name a different finish and the new map assignment. Verify it in Draft lab.',
    fail:'Fail if they repeat a denied pick or cannot call the change in ten seconds.',
    reason:`A ban protects this finish only when it removes all ${row.weak} failing pairs.`})
  if(cut.spell&&cut.credit==='clear'&&row.mode==='side'&&row.mover&&row.holder){
    drills.push({name:'Race the wave',cost:15,risks:['sequence'],
      setup:`Have ${row.holder} clear while ${row.mover} moves. Reset, then make ${row.mover} do both jobs.`,
      test:'Match the wave and first enemy commitment. Record both timings. Check whether spending the wave-clear spell weakens the fight.',
      fail:'Drop the shortcut if the wave survives to first contact or the rotator arrives late.',
      reason:cut.spell+' wave-clear credit changed the draft comparison. Verify the assumption on the map.'})
  }
  return drills
}

// These hypotheses are deliberately editable. A spell description alone cannot
// show it is ready, aimed correctly or available at the moment of contact.
const questions=[
  ['Yunara','clear','Cultivation of Spirit','clear mid','Empowered attacks spread. Test whether the stacks, wave size and time to river allow this without losing the next fight.'],
  ['Xin Zhao','reset','Crescent Guard','disengage','A challenged target can stay in the fight. Remove credit when the knockback cannot separate the entry threats.'],
  ["K'Sante",'reset','Path Maker','peel','Test whether the displacement is available in the intended form and position at first contact.'],
  ['Gragas','reset','Explosive Cask','disengage','Test the case where the cask has already been used to start the fight.'],
  ['Twisted Fate','move','Destiny','rotate','Check range, vision, cooldown and whether the channel can be interrupted.'],
  ['Pantheon','move','Grand Starfall','rotate','Check whether his landing exposes him after teammates have already given ground.'],
  ['Shen','move','Stand United','join','Check channel safety and whether a viable ally can survive until arrival.'],
  ['Galio','move','Hero’s Entrance','rotate','An ally needs to be in position. Check follow-up range and first contact.'],
]
export function experiments(ctx,row){
  const {D,button}=ctx
  const involved=new Set([...ctx.R.plans.flatMap(p=>Object.values(p.mapping)),
      ...(row.breakers||[]).flatMap(b=>Object.values(b.enemy)),...Object.values(row.mapping||{})])
  const options=questions.filter(([name])=>involved.has(name))
  if(!options.length)return ''
  return `<div class="kitReview"><h4>Which spell could change the call?</h4>
    <div class="row">${options.map(([champion,tag,,job])=>button('ability',
        (D.tags[champion].includes(tag)?'− ':'+ ')+champion+' · '+job,'',champion+'|'+tag)).join('')}</div></div>`
}
const recommendation=(result,enabled)=>`<div><small>${enabled?'Credit available':'No credit'}</small>
  <b>${result.successes} / ${result.eligible}</b><span>qualifying bans</span>
  <p>Keep ${result.row.ban}<br><strong>${result.row.value??'—'} / 5</strong> · ${joined(result.row.pair)}</p></div>`
export function abilitySheet(ctx,x){
  if(x.reason)return `<p>${x.reason}</p>`
  const {button}=ctx
  const [champion,tag,spell,job,hint]=questions.find(([name,t])=>name===x.champion&&t===x.tag)
  const row=x.alternate.row,prior=x.alternate.closest
  const threshold=ctx.D.opponentMinimum
  return `<div class="eyebrow">Single change · ${spell}</div>
  <h3>Can ${champion} ${job}?</h3>
  <p>${hint} We change only the <strong>${tag}</strong> credit. ${ctx.D.scouts.S.team}’s team minimum is ${threshold}. <a href="https://wiki.leagueoflegends.com/en-us/${encodeURIComponent(champion.replaceAll(' ','_'))}" target="_blank" rel="noreferrer">Kit reference ↗</a></p>
  <div class="kitComparison">${recommendation(x.baseline,x.before)}${recommendation(x.alternate,!x.before)}</div>
  <p>${x.alternate.successes===x.baseline.successes?'The number of ways to preserve the target stays the same.':'A qualifying ban protects one fixed finish at the original target. Different bans can protect different pairs.'}</p>
  ${row.value?`<h4>With the edit · keep the ${row.ban} ban</h4>
  <p>Lock <strong>${joined(row.pair)}</strong> against ${row.opposingPairs} enemy pairs. ${row.mode==='side'?`${row.solo} pressures top. ${row.holder||'No credited player'} holds mid. ${row.mover||'No credited player'} rotates.`:'Group five for the lower river.'}</p>
  ${prior?`<div class="cutDependency"><strong>Closest earlier five · ${prior.matched.length} / 5 roles</strong>
  <p>${prior.at.slice(0,10)} · Game ${prior.game} against ${prior.vs} · ${prior.patch}<br>${prior.matched.map(([r,c])=>ctx.D.scouts.F.lineup[r]+' on '+c).join(' · ')}</p>
  <p>Same players on those picks. The scoreboard cannot confirm their movement.</p>${videoLink(prior)}</div>`:''}`:''}
  <div class="row">${row.value&&row.qualifying?button('abilityRehearse','Test this five in practice','primary'):''}${button('abilityUse','Apply and re-solve')}${button('cutDepth','Back to bans','quiet',ctx.cutWide?'wide':'base')}</div>
  <p class="note">Neither branch is a claim about spell state in the recorded match. Changing the assumption reruns the full fixed-finish search over the same enemy and Cloud9 pools.</p>`
}
