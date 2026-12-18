import {portrait} from './map.js'

const names=['Ambessa','Jax']
const rules=['sequential','ambessa_start','jax_start','both_top_starts']
const spell=['Public Execution','Counter Strike']
const action=(p)=>p.pair.join(' + ')

export function testable(a){
  return a.mode==='side'&&a.works&&a.assignments[0].mover==='Twisted Fate'
}

// Re-run the opponent tools without letting Cloud9 change its last two
// picks in response to the enemy fifth. Restrict to the original passes.
// Adding an engage cannot improve a side plan's peel, so every such
// survivor must also be in the baseline set.
export async function checkTops(s,bits,query){
  const changed=names.filter((_,i)=>bits&(1<<i))
  const variant=s.method==='yunara_clear'?(bits?'yunara_'+rules[bits]:'yunara_clear'):rules[bits]
  const data=await query(variant,s.first,s.second,s.fourth)
  const plans=s.data.line.answers.filter(testable).map(base=>{
    const ref=data.line.answers.find(result=>result.mode===base.mode&&action(result)===action(base))
    if(!ref)throw Error('Cannot match the last pick across assumptions.')
    // A Yunara clear has a distinct assignment. Only compare the same
    // roster, solo player, reset tools and set of legal final picks.
    const job=base.assignments[0]
    const same=ref.assignments.some(p=>p.solo===job.solo&&Object.keys(p.mapping).every(r=>p.mapping[r]===job.mapping[r]))
    if(!same||base.tools.reset.join()!==ref.tools.reset.join()||ref.trials.length!==base.trials.length)
      throw Error('The lineup changed. Review the assignment.')
    const trials=base.trials.map(trial=>{
      const alternate=ref.trials.find(t=>t.last===trial.last)
      const tools=new Set([...trial.tools.start,...changed.filter(c=>Object.values(trial.enemy).includes(c))])
      const failed=tools.size>base.tools.reset.length
      if(!alternate||failed!==Boolean(alternate.reasons.length)||alternate.tools.start.length!==tools.size)
        throw Error('The independent peel check disagrees with the draft search.')
      return {...trial,failed,tools:[...tools]}
    })
    return {base,trials,miss:trials.find(t=>t.failed)}
  })
  const holds=plans.filter(p=>!p.miss)
  const shortlist=new Set(plans.flatMap(p=>p.trials.filter(t=>t.failed).map(t=>t.last)))
  const all=data.line.answers.filter(a=>a.works)
  return {variant,changed,plans,holds,shortlist,bits,all}
}

// Only promote the challenge if a proposed credit can actually change a
// terminal. The larger table remains available on the other matchups.
export function interactive(s,a){
  if(!a||s.fromPrep||!testable(a)||!['sequential','yunara_clear'].includes(s.method))return false
  const plans=s.data.line.answers.filter(testable)
  return names.every(c=>plans.some(p=>p.trials.some(t=>t.last===c)))
}

export function topSwitches(ctx,s){
  const bits=s.ruling?.bits||0
  return `<div class="wvObjection">
    <div class="wvChallengeTitle">
      <span>Who can force the fight?</span>
      ${ctx.button('wvDuel','Full test '+ctx.icon('arrow',15),'plain')}
    </div>
    <div class="wvCredit" role="group" aria-label="Count these top laners as engage">${names.map((c,i)=>{
      const chosen=Boolean(bits&(1<<i))
      return `<button data-do="wvCredit" data-val="${i}" aria-pressed="${chosen}">
        ${portrait(c)}<span>${c}</span><span class="srOnly"> can start with ${spell[i]}</span><b>${chosen?'On':'Off'}</b>
      </button>`
    }).join('')}</div>
  </div>`
}

export function topPanel(ctx,s,result){
  const {changed,plans,holds,shortlist,bits,all}=result
  const {icon,button}=ctx
  const lastNames=[...new Set(plans.flatMap(p=>p.trials.map(t=>t.last)))].sort((a,b)=>
    Number(shortlist.has(b))-Number(shortlist.has(a))||a.localeCompare(b))
  const common=plans[0].base.pair.filter(c=>plans.every(p=>p.base.pair.includes(c)))
  const rowName=p=>p.base.pair.filter(c=>!common.includes(c)).join(' + ')||action(p.base)
  const key=holds.length===1&&changed.find(c=>holds[0].base.pair.includes(c))
  const caption=!changed.length?'Select a spell to count it as another way for Liquid to start the fight.':key&&plans.length>1?
    `Taking ${key} removes that last pick from Liquid. The other finishes let Liquid start with ${plans.find(p=>p.miss).miss.tools.join(', ')}.`:
    holds.length===0?`${[...shortlist].join(' or ')} can force the four to fight. ${all.length?'The search finds '+all.length+' other finishes outside this timing test.':'The full search finds no other finish for this fourth pick.'}`:
    'Each remaining option has enough tagged peel for every available last pick.'
  return `<div class="eyebrow">Model challenge　/　${s.fourth} fourth</div>
    <p>Which top laners can reach the four before they disengage? Change the spell credit and check every last pick again.</p>
    <div class="wvSpellToggles">${names.map((c,i)=>`<button class="plain" data-do="wvToggleTop" data-val="${i}" aria-pressed="${changed.includes(c)}">
      ${portrait(c)}<span>${c}<small>${spell[i]}</small></span><b>${changed.includes(c)?'On':'Off'}</b></button>`).join('')}</div>
    <div class="wvPressure" role="status">
      <h3>${holds.length===0?'No finish holds.':holds.length===1?'One finish holds.':holds.length+' finishes hold.'}</h3>
      <p>${caption}</p>
    </div>
    <div class="eyebrow">Liquid’s last pick ${common.length===1?'　/　C9 with '+common[0]:''}</div>
    <div class="wvCrossWrap">
    <table class="wvCross" style="min-width:${90+lastNames.length*56}px">
     <thead><tr><th scope="col">Cloud9</th>${lastNames.map(name=>`<th scope="col">${portrait(name)}<span>${name}</span></th>`).join('')}</tr></thead>
     <tbody>${plans.map(p=>`<tr><th scope="row">${rowName(p)}</th>${lastNames.map(name=>{
       const t=p.trials.find(z=>z.last===name)
       const info=!t?'Unavailable':t.failed?'Short':'Holds'
       return `<td class="${!t?'taken':t.failed?'miss':'ok'}"><span aria-hidden="true">${!t?'–':t.failed?'×':'○'}</span><span class="srOnly">${info}</span></td>`
     }).join('')}</tr>`).join('')}</tbody>
    </table></div>
    <p class="wvCrossKey"><span>○ Holds</span><span>× Short on peel</span><span>– Already picked</span></p>
    ${holds.length?`<div class="wvPairs">${holds.map(p=>button('wvAdopt',`<span>${p.base.pair.map(portrait).join('')}<b>${action(p.base)}</b></span><small>Use pair ${icon('arrow',15)}</small>`,'plain side',p.base.id)).join('')}</div>`:''}
    ${!all.length&&(bits&2)&&s.first==='Annie'&&s.second==='Gragas'&&s.fourth==='Wukong'&&interactive(s,plans[0]?.base)?button('wvApplyTest','Show the forced finish '+icon('arrow'),'primary'):''}
    <p>Each row fixes a pair before Liquid reveals its last pick. Only side plans with Twisted Fate rotating are shown. ${all.length-holds.length>0?'Other plans may pass under the alternate tags.':''}</p>
    <div class="row">${bits?button('wvToggleTop','Reset both spells','plain','reset'):''}${button('wvChecks','Read the abilities','textlink')}${button('wvStress','All rule tests','textlink')}</div>`
}
