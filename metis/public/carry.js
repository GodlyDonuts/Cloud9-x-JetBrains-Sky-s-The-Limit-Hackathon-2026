// Bound the next first rotation. This view never reads the actual subsequent draft.
const crew=(D,s)=>D.scouts[s].team
const other=s=>s==='F'?'S':'F'
const list=xs=>xs.join(' · ')
const slots=n=>n===null?'Unresolved':n+' approval'+(n===1?'':'s')
const remaining=r=>r.min===r.max?String(r.min):r.min+'–'+r.max
const minimum=r=>r.low>r.budget?0:r.repair?.minimum??null
const roleNames=x=>x.join(' + ')
const additions=xs=>xs.map(x=>x.champion+' '+x.role.toLowerCase()).join(', ')
const four=a=>a.slice(-4).join(' → ')
const anchor=a=>a.picks?`${a.bans.length?'Ban '+a.bans.join(', ')+'. ':''}Take ${a.picks} first.`:`Ban ${a.bans.join(', ')}.`
function lowerBound(button,report){
  const rows=report.rolesTested
  return `<div class="carryRoles"><div class="carryKey"><span>Role</span><span>Options left</span><span>Need</span></div>
   ${rows.map((r,i)=>{
     const text=`<span>${r.role}</span><span class="carryMeter">${Array.from({length:Math.min(12,Math.max(6,...rows.map(x=>x.max)))},(_,k)=>`<i class="${k<r.min?'certain':k<r.max?'possible':''}"></i>`).join('')}<b>${remaining(r)}</b></span><span>${r.need?'+'+r.need:'—'}${r.verified?' ↗':''}</span>`
     return r.verified?button('carryProof',text,'plain needy',i):`<div class="${r.need?'needy':''}">${text}</div>`
   }).join('')}</div>
   <p class="mininote">Numbers span the compatible finishes. Each role needs at least ${report.budget+1} options to outlast ${report.budget} removals. Open a marked row to try a legal attack.</p>`
}

function attackMarkup({D,button,icon},attack,tag='carryPlay',value='main'){
  if(!attack)return ''
  return `<div class="carryAttack">
    <div class="eyebrow">Example draft · ${attack.first} first</div>
    <h3>${anchor(attack)}</h3>
    <p>${roleNames(attack.roles)} loses the required options. Other bans are examples drawn from earlier games. The attacking team can still field ${list(Object.values(attack.lineup))}.</p>
    ${button(tag,'Play the sequence '+icon('arrow',14),'',value)}
    <details><summary>Check the two games</summary>
      <p>Game ${D.games.length} finish · ${four(attack.current)}<br>Next six bans · ${attack.next.slice(0,6).join(' → ')}${attack.picks?'<br>First pick · '+attack.picks:''}</p></details>
  </div>`
}
export function carryProof(ctx,r,index){
  const x=r.rolesTested[index],team=ctx.D.scouts[r.targetSeat]
  return `<div class="eyebrow">${team.team} · ${team.lineup[x.role]||x.role} · ${x.role}</div>
    <h3>Why at least ${slots(x.need)}?</h3>
    <p>One legal finish is ${list(x.ending)}. This leaves ${x.min} eligible ${x.role.toLowerCase()} champion(s) for ${team.team}. Test every set of ${x.need-1} extra approvals with prior player evidence. Smaller sets also fail the same attack.</p>
    ${x.witnesses.map((w,i)=>`<h4>${w.add.length?'Even with '+list(w.add):'Current role pool'}</h4>${w.attack?attackMarkup(ctx,w.attack,'carryPlay',index+'|'+i):'<p>This role is already empty.</p>'}`).join('')}
    ${ctx.button('carryBack','Back to the comparison','textlink')}`
}

export function carryRoom(ctx,comparisons,start,index){
  const {D,R,button,icon}=ctx,r=comparisons[start]
  const from=r.targetSeat,to=other(from)
  const team=crew(D,from),attacker=crew(D,to),g=D.games.length
  if(r.reason)return `<p>${r.reason}</p>${button('pools','Edit assumptions','primary')}`
  const fix=r.repair,low=minimum(r)
  const label=seat=>crew(D,seat)
  const scopes=R?.plans?[['all','All finishes'],['river','A · River'],['side','B · Side']]:[]
  const first=label(start)
  const choices=fix?.options[index]||fix?.options[0]||[]
  const threat=r.low===0?'Already short a role':r.low>r.budget?'The opening holds':r.roles.length===1?`${r.roles[0]} can run out`:'A role group can run out'
  return `<div class="eyebrow">Conditional · If there’s a Game ${g+1}</div>
   <h3>Who gets first selection?</h3>
   <p>Test ${team}’s next draft against ${attacker}’s three opening bans${r.attackerFirst?' and first pick':''}. Count the fewest extra player–champion approvals that protect a full five before ${team}’s first pick.</p>
   <div class="selectionGrid">${['F','S'].map(seat=>button('carryFirst',
      `<span>${label(seat)} first</span><b>${slots(minimum(comparisons[seat]))}</b>`,seat===start?'active':'',seat)).join('')}</div>
   ${scopes.length?`<div class="row tabs carryTabs">${scopes.map(([id,title])=>button('carryScope',title,r.scope===id?'active':'',id)).join('')}</div>`:''}
   <p class="mininote">${r.pair?`Hold ${r.pair.join(' + ')} fixed in Game ${g}. ${r.branches} compatible enemy pairs remain. Only branches where this finish survives count.`:g&&D.games.at(-1).length===20?'Use the completed draft.':`All ${r.branches.toLocaleString('en-US')} combinations of role-legal closing pairs in Game ${g}. Each pair is unordered.`}</p>
   <div class="carryFocus"><div class="eyebrow">${first} first · ${r.budget} removals</div><h3>${threat}.</h3>
   <p>${r.low===0?'Some completions leave no role assignment even before new bans.':`It takes ${r.low===r.high?r.low:r.low+' to '+r.high} loss${r.high===1?'':'es'} to break ${team}’s pool${r.low===r.high?'':' depending on the finish'}.`}
   ${r.fixed?'The same options remain for this group across all finishes shown.':'Here is a limiting finish. Other endings can leave different champions.'}</p>
   <div class="stock">${r.spent.map((a,i)=>`<div><span>G${i+1} spent</span><span>${list(a)||'—'}</span></div>`).join('')}
    <div><span>${roleNames(r.roles)} left</span><span>${list(r.remaining)||'None'}</span></div></div></div>
   ${r.attack?attackMarkup(ctx,r.attack):low===null||low>0?'<p>The loss count is an unrestricted bound. No additional legal attack is shown for this finish.</p>':''}
   <h4>What changes the requirement?</h4>${lowerBound(button,r)}
   ${low===0?'<h3>No new approvals required.</h3><p>All role combinations can survive these removals. Later picks and bans can still break the draft.</p>':fix.exhausted?'<p>The search limit was reached. Reduce the player pool to certify a repair.</p>':
    !fix.count?`<p>No guaranteed repair with up to ${fix.cap} earlier player–role additions. Review the players or prepare an unobserved role.</p>`:
    `<div class="carryFix"><div class="eyebrow">${r.legalLower===low?'Verified minimum':'Conservative bound'} · ${fix.count} solution${fix.count===1?'':'s'}</div>
    <h3>Review ${slots(low)}.</h3><p>${r.legalLower===low?'Legal sequences prove fewer approvals can fail. ':''}These additions cover every set of up to ${r.budget} losses for all ${r.branches.toLocaleString('en-US')} finishes. They change next game’s pool only.</p>
    ${fix.options.length>1?`<label>Review a minimum set ${fix.count>fix.options.length?'· first '+fix.options.length+' shown':''}<select id="carryChoice">${fix.options.map((alt,j)=>`<option value="${j}" ${j===index?'selected':''}>${additions(alt)}</option>`).join('')}</select></label>`:''}
    ${choices.map(x=>`<div class="carryCandidate"><div><strong>${x.champion}</strong> · ${x.player} ${x.role.toLowerCase()}</div><small>${x.n} prior · ${x.at.slice(0,10)} vs ${x.vs} G${x.game}</small></div>`).join('')}
    <p>Use one draft repetition per addition. Reject any pick the player cannot use in the proposed matchup. Recheck after editing the pools.</p></div>`}
   <div class="row">${button('carryDownload','Download review '+icon('arrow',15),'primary')}
      ${button('carryTarget','Test '+attacker+' instead','',to)}${button('pools','Edit pools','quiet')}</div>
   <details><summary>Assumptions and proof</summary><p>Only picks carry. Bans expire. For every finish and every nonempty group of roles, count distinct champions among those roles. A full assignment after any k losses needs at least group size + k options in each group. We check all 31 groups.</p>
    <p>The guarantee allows any removals. In an example attack, the other team’s bans are neutral and the attacking side retains its own playable five. This is a possible preparation scenario, never a claim that an opponent can force it through all counterplay. We assume no extra event disables or self-bans of protected options.</p>
    <p>Only earlier champion starts by the same player in role are offered as additions. A manual veto excludes a candidate. Jobs, lane quality, later bans and picks and joint end-of-game availability require separate review.</p></details>`
}

export function carryText(D,comparisons,start,index){
  const r=comparisons[start]
  return [`MĒTIS · Game ${D.games.length+1} if played · ${crew(D,r.targetSeat)} role review`,
    `Earlier evidence before ${D.before} UTC. Game ${D.games.length} · ${r.scope} · ${r.branches} finishes.`,
    ...['F','S'].map(s=>crew(D,s)+' first · '+slots(minimum(comparisons[s]))),
    crew(D,start)+' drafts first. Protect against '+r.budget+' losses before our first pick.',
    ...r.rolesTested.map(x=>`${x.role} · ${remaining(x)} left · add at least ${x.need}`),
    r.attack?`Possible attack after ${four(r.attack.current)}. ${anchor(r.attack)}`:'',
    ...r.rolesTested.flatMap(x=>x.witnesses.map(w=>x.role+' · '+(w.add.length?'with '+list(w.add):'current pool')+' · '+(w.attack?four(w.attack.current)+' then '+anchor(w.attack):'Empty role'))),
    'Review the following possible additions. Approve only after a role and matchup test.',
    ...(r.repair?.options[index]||[]).map(x=>`${x.player} · ${x.champion} ${x.role} · ${x.n} prior · ${x.at.slice(0,10)} vs ${x.vs} G${x.game}`),
    'The bound only concerns assigned roles before the tested team picks. It assumes no self-bans of protected options. Later picks, bans and execution remain open.',
    'Drafts adapted from LoL-Draft via Leaguepedia CC BY-SA 4.0 · https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08',
    'Player facts adapted from ChainCC CC BY 4.0 · https://chaincc.lol/free/data'].filter(Boolean).join('\n')
}
