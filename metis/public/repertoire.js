import {portrait} from './map.js'
import {link,video} from './proof.js'

// The selected evidence page is ephemeral. Draft changes reset both the
// comparison group and the virtual availability experiment.
const job={
  side:'Press side',move:'Rotate',clear:'Clear wave',reset:'Disengage',
  start:'Engage',reach:'Dive',anchor:'Hold front',zone:'Zone'
}
const roles=['Top','Jungle','Mid','Bot','Support']
const labels=['River collapse','Side pressure']
const filters=[
  ['all','Every earlier five'],['other','Neither closer¹'],
  ['eligible','Both were open'],['strict','Open & neither¹']
]
const group=(r,key)=>r.rows.filter(x=>(!['eligible','strict'].includes(key)||x.eligible)&&
  (!['other','strict'].includes(key)||x.separate))
const initial=()=>({active:0,script:0,ix:null,filter:'all',data:null,frame:0})

function chosen(ctx,s){
  const d=s.data||ctx.D.repertoire,r=d.routes[s.active],p=ctx.R.plans[s.active],u=ctx.R.unseen[s.active]
  if(!r.evaluable)return {d,r,p,u,rows:[]}
  const rows=group(r,s.filter)
  const pick=rows.find(row=>row.index===s.ix)||[...rows].sort((a,b)=>
    b.passed-a.passed||Number(b.separate)-Number(a.separate)||b.index-a.index)[0]
  if(!pick)return {d,r,p,u,rows}
  const game=ctx.D.scouts.S.games[pick.index],test=r.scripts[s.script]||r.scripts[0]
  const comparison=test.tests[pick.index]
  return {d,r,p,u,rows,pick,game,test,comparison}
}

const fieldCount=(r,key)=>r.evaluable?group(r,key).filter(x=>x.full).length:null
const heldName=(p,d)=>d.held?p.mapping[d.held]:null
const bridge=(x,game)=>x?.ref==='LOLTMNT02_349426'&&game?.vs==='Dignitas'

function chartLabels({esc},title,sub){
  return `<div><h3>${esc(title)}</h3><span>${esc(sub)}</span></div>`
}

function crew(ctx,mapping,assignment,reverse,held){
  const lines=roles.map(role=>{
    const c=mapping[role],used=assignment.find(a=>a[1]===c)
    const inactive=role===held
    return `<div class="rpCrewRow ${used?'on':''} ${inactive?'absent':''}">
      <div class="rpName"><span>${ctx.esc(c)}</span><small>${inactive?'Held out':role}</small></div>${portrait(c)}
    </div>`
  }).join('')
  return `<div class="rpCrew ${reverse?'old':''}">${lines}</div>`
}

// One edge for each occupied position on this specific test. Rows remain in
// role order, including when the same duty moves from top to jungle.
function routes(mapping,assignment,slots,reverse){
  const entries=assignment.slice()
  const wires=slots.map((key,j)=>{
    const index=entries.findIndex(pair=>pair[0]===key)
    if(index<0)return ''
    const [_,c]=entries.splice(index,1)[0]
    const role=roles.findIndex(k=>mapping[k]===c)
    const a=(role+.5)*20,b=100*(j+.5)/slots.length
    return `<path vector-effect="non-scaling-stroke" d="M0 ${a}C45 ${a} 55 ${b} 100 ${b}"/>`
  })
  return `<svg viewBox="0 0 100 100" preserveAspectRatio="none" class="rpWires ${reverse?'old':''}" aria-hidden="true">${wires.join('')}</svg>`
}

const names=(a)=>a.map(([j,c])=>c+' '+job[j].toLowerCase()).join(', ')

function proof(ctx,x){
  const {comparison,game,pick}=x
  if(!comparison.gap)return `<p class="rpProof">${ctx.esc(game.vs)} can staff this test with <strong>${ctx.esc(names(comparison.assignment))}</strong>. ${pick.full?'Every tested assignment has an answer.':'Select a missing test to see where the comparison fails.'}</p>`
  if(!comparison.gap.length)return `<p class="rpProof">${ctx.esc(game.vs)} has no top or mid with side-pressure credit under the current tags.</p>`
  return `<p class="rpProof">${comparison.gap.map(g=>`${g.solo?'With '+ctx.esc(g.solo)+' on side, ':''}${g.jobs.map(j=>job[j].toLowerCase()).join(' and ')} ${g.need>1?'need':'needs'} <strong>${g.need} ${g.need>1?'people':'person'}</strong>. ${g.people.length?'Available here — '+ctx.esc(g.people.join(', '))+'.':'No eligible player remains.'}`).join(' ')}</p>`
}

function matching(ctx,x,s){
  const {d,p,r,game,pick,rows,test,comparison}=x
  const slots=test.assignment.map(a=>a[0])
  const alternative=comparison.assignment||[]
  const failures=r.scripts.map((t,i)=>t.tests[pick.index].gap?i:-1).filter(i=>i!==-1)
  const id='rpOld'
  const picks=rows.map(row=>{
    const g=ctx.D.scouts.S.games[row.index]
    return `<option value="${row.index}" ${pick===row?'selected':''}>${ctx.esc(g.vs)} · ${ctx.date(g.at).slice(0,-5)} · G${g.game} · ${row.passed}/${r.requests}</option>`
  }).join('')
  const tests=r.scripts.map((t,i)=>{
    const desc=t.assignment.map(([key])=>job[key]).join(' + ')
    return `<option value="${i}" ${test===t?'selected':''}>${i<r.probes?'✦ ':''}${desc}${t.tests[pick.index].gap?' · missing':''}</option>`
  }).join('')
  return `<section class="rpView">
    <div class="rpTeams">
      ${chartLabels(ctx,'Cloud9',d.held?'Model · '+d.held+' held out':'Proposed five')}
      <div><span>${pick.passed} of ${r.requests} ${r.requests===1?'test':'tests'}</span><strong>${pick.full?'All covered':'Job gap'}</strong></div>
      ${chartLabels(ctx,game.vs,ctx.date(game.at)+' · G'+game.game+' · '+game.patch)}
    </div>
    <div class="rpScore" role="img" aria-label="${ctx.esc('Cloud9. '+names(test.assignment)+'. '+game.vs+'. '+(alternative.length?names(alternative):'Cannot staff the requested jobs.'))}">
      ${crew(ctx,p.mapping,test.assignment,false,d.held)}
      ${routes(p.mapping,test.assignment,slots,false)}
      <div class="rpTasks">${slots.map(j=>`<b>${job[j]}</b>`).join('')}</div>
      ${routes(pick.mapping,alternative,slots,true)}
      ${crew(ctx,pick.mapping,alternative,true,null)}
    </div>
    <div class="rpReview">
       <label>Choose jobs · ${test.matches} of ${r.available} pass this test<select id="rpScript">${tests}</select></label>
       <label>Lineup faced by ${ctx.esc(d.team)}<select id="${id}">${picks}</select></label>
    </div>
    ${proof(ctx,x)}
    <div class="rpFoot">
      <span>${ctx.esc(pick.ref)}　/　${pick.eligible?'Pair open at turn 17':game.seat==='F'?ctx.esc(d.team)+' picked first':'Pair unavailable'}</span>
      ${failures.length?ctx.button('rpMiss','Show missing test '+ctx.icon('arrow',15),'textlink',failures.find(v=>v>s.script)??failures[0]):''}
      ${bridge(pick,game)?ctx.button('rpFilm','Review the bot wave '+ctx.icon('arrow',15),'textlink'):''}
    </div>
   </section>`
}

function summary(ctx,s,x){
  const {esc,button,icon,D,R}=ctx
  const {d,p,r,u,rows}=x
  const matches=rows.filter(row=>row.full),games=matches.length
  const result=r.evaluable?games+' <em>of</em> '+rows.length:'—'
  const variants=R.plans.map((plan,i)=>{
    const open=R.unseen[i],v=d.routes[i],n=fieldCount(v,s.filter)
    const count=v.evaluable?n+' / '+group(v,s.filter).length:'—'
    return `<button data-do="rpRoute" data-val="${i}" aria-pressed="${s.active===i}">
      <span>${labels[i]}<strong>${esc(plan.pair.join(' + '))}</strong></span>
      <span class="rpFraction">${count}</span></button>`
  }).join('')
  return `<aside class="rpPage">
    <div><div class="eyebrow">Earlier drafts　/　Modeled jobs</div>
    <h2>Under other <em>names.</em></h2>
    <p>How many lineups faced by ${esc(d.team)} could give separate players the same jobs as Cloud9?</p></div>
    <div class="rpVariants">${variants}</div>
    <div class="rpStory" aria-live="polite">
      ${r.evaluable&&rows.length?
       `<span>${result}</span><p>earlier lineups cover all <strong>${r.requests} ${r.requests===1?'test':'tests'}</strong> for ${labels[s.active].toLowerCase()}. ${d.held?esc(heldName(p,d))+' is busy elsewhere.':'Each test starts with all five available.'}</p>`:
       `<p>${esc(r.reason||'No earlier lineups meet these filters.')} ${d.held?'Restore all roles to retest.':''}</p>`}
    </div>
    <div><div class="rpObserved"><span>Exact finish faced</span>${button('exposure',(u.eligible?u.faced+' of '+u.eligible:'No cases')+' '+icon('arrow',14),'plain',s.active)}</div>
    <small>Both were open before ${esc(d.team)}’s fourth pick. Job coverage only measures options on paper.</small></div>
  </aside>`
}

export function evidence(ctx){
  const s=ctx.repertoire
  const x=chosen(ctx,s),{d,r,p,pick,rows}=x
  const {button,icon,esc}=ctx
  const rowFilter=filters.map(([key,label])=>`<option value="${key}" ${s.filter===key?'selected':''}>${label}</option>`).join('')
  return `<article class="rpStudy">
    <div class="rpSpread">${summary(ctx,s,x)}
      ${pick?matching(ctx,x,s):`<section class="rpBlank"><h3>${r.evaluable?'No comparable lineup.':'No comparison.'}</h3><p>${esc(r.reason||'Open the group to more earlier games.')}</p>${button('rpReset','Reset comparison')}</section>`}
    </div>
    <div class="rpTools">
      <div class="rpReview">
        <label>Prior games<select id="rpFilter">${rowFilter}</select></label>
        <label>Players per job<select id="rpCap">${[1,2,5].map(k=>`<option value="${k}" ${k===d.cap?'selected':''}>Up to ${k}</option>`).join('')}</select></label>
        <label>Busy for Cloud9<select id="rpHeld"><option value="">Nobody</option>${roles.map(role=>`<option value="${role}" ${d.held===role?'selected':''}>${esc(p.mapping[role])} · ${role}</option>`).join('')}</select></label>
      </div>
      <div class="row">${button('rpRules','How it works '+icon('book',15),'textlink')}${d.held||d.cap!==2||s.filter!=='all'?button('rpReset','Reset'):''}
      ${pick?button('rpPractice','Rehearse this test '+icon('arrow',15),'primary'):''}</div>
    </div>
    <p class="rpSmall">¹ Neither closing champion and at most two shared picks. Only lineups with published roles count. ${d.missing.length} of ${d.games} earlier games lack role evidence.</p>
    <div class="rpExact">
      <div><div class="eyebrow">Observed · ${esc(d.team)} · Before ${ctx.date(d.before)}</div>
      <h3>What did they face?</h3><p>Each mark represents an earlier game, oldest first. Lit marks show the games where both champions were open with ${esc(d.team)} picking second. A diamond marks the exact finish.</p></div>
      <div>${ctx.R.plans.map((a,i)=>{
        const v=ctx.R.unseen[i],faced=new Map(v.games.map(g=>[g.at+'-'+g.game+'-'+g.team,g]))
        const bars=ctx.D.scouts.S.games.map(g=>{
          const info=faced.get(g.at+'-'+g.game+'-'+g.vs)
          const hit=info&&a.pair.every(c=>info.pair.includes(c))
          return `<i class="${hit?'hit':info?'lit':''}"></i>`
        }).join('')
        return `<button data-do="exposure" data-val="${i}" class="rpOpens ${i?'warm':'cool'}">
        <span>${esc(a.pair.join(' + '))}</span><b>${v.eligible?v.faced+' / '+v.eligible:'No cases'} ${icon('arrow',14)}</b>
        <span aria-hidden="true" class="rpBars">${bars}</span></button>`
      }).join('')}</div>
    </div>
  </article>`
}

function rules(ctx,s,x){
  const {r,d,p,u}=x
  const counts=r.evaluable?`<div class="rpBreakdown">${filters.map(([key,label])=>{
     const rows=group(r,key)
     return `<div><span>${label}</span><strong>${rows.filter(z=>z.full).length} / ${rows.length}</strong><small>${new Set(rows.filter(z=>z.full).map(z=>z.series)).size} matched series</small></div>`
  }).join('')}</div>
    <p>${r.same} of the ${r.available} earlier lineups have exactly the same menu of jobs. The broader comparison also accepts lineups that can cover more.</p>
    <h4>${r.probes} ${r.probes===1?'test separates':'tests separate'} all earlier lineups with a gap</h4>
    <p>✦ marks the smallest list of tests that catches every incomplete lineup among all earlier games. Prefer fewer assigned duties on ties. Historical players can change jobs between tests. Select any request to see one legal assignment or why the team runs out of people.</p>`:''
  return `<div class="eyebrow">Proposed jobs　/　Earlier draft records</div>
    <h3>Different five, same jobs?</h3>
    <div class="row">${ctx.button('rpAudit','Audit all first-seat drafts '+ctx.icon('arrow',16),'textlink')}</div>
    <p>${ctx.esc(d.team)} faced this exact closing pair in ${u.faced} of ${u.eligible} earlier opportunities. We also compare all five proposed champions against the entire lineup they faced in ${d.games} earlier games. Lock roles to the published record for each earlier game. Apply the current ability tags to both teams.</p>
    <h4>One simultaneous job per player</h4>
    <p>${s.active?'Keep a tagged top or mid on side. The other four can rotate, clear or disengage. Require at least one rotator. Each older team can choose its side player again on each test.':'Require one engage. Players can engage, dive, hold the front or threaten an area.'} Ask up to ${d.cap} ${d.cap===1?'person':'people'} to do each job and try every combination that Cloud9 can staff. A test can use fewer than five. Unused players stay dim.</p>
    ${counts}
    <h4>Changing the assumptions</h4>
    <p>¹ Neither closer means the prior team shared neither closing champion and at most two of the five picks overall. “Open” requires both picks available at turn 17, before ${ctx.esc(d.team)}’s fourth pick. A blank group gives no evidence.</p>
    <p>Busy for Cloud9 removes one role from the proposed tests. Earlier lineups keep their full credit. It can become easier to find a match because the proposed lineup now has fewer options. The same assignment cannot give a champion two jobs even if the draft model allows staggered timing.</p>
    <p>These are modeled capabilities. Only the drafts and earlier roles were observed. Patches, cooldowns, travel, intent and execution can all break the comparison. See REPERTOIRE.md in the build.</p>
    <div class="row">${ctx.button('exposure','Review exact opportunities','',s.active)}${ctx.button('why','Inspect the model','textlink')}</div>`
}

// Hand-observed timestamps, checked against the HUD and published event log.
// No in-game positioning is inferred from the role graph.
const film=[
  [618,'The carry channels.','FBI has low health and is channeling in bottom lane. Can the other four still commit to a river call?'],
  [621,'Who takes the wave?','eXyu’s Pantheon is under the bottom outer turret. Yeon, CoreJJ and Josedeodo are nearby. Name who can leave first.'],
  [627,'Top stays separate.','Photon and Morgan are still facing each other in top lane. Check the state of the wave before calling this pressure.'],
  [632,'Liquid reaches dragon.','Josedeodo and Yeon are at the pit. CoreJJ is in the river. Count committed players again.'],
  [635,'A fourth appears.','Quid is visible on the river approach. Yeon is now channeling by the pit. Four in view can still mean fewer fighting.'],
  [642,'Liquid takes the drake.','The event log records the Chemtech Drake for Josedeodo. The broadcast confirms the take by 10:43. Check what Dignitas could see before judging the call.']
]
const clock=t=>Math.floor(t/60)+':'+String(t%60).padStart(2,'0')
function clip(ctx,s,x){
  const {esc,button}=ctx, [t,title,note]=film[s.frame]
  return `<div class="eyebrow">Earlier broadcast　/　9 Feb 2026 UTC　/　G1</div>
     <h3>Dignitas <em>vs</em> Team Liquid</h3>
     <p>In the earlier draft, Dignitas had Pantheon and Taliyah. A model can count two fast rotations before either player has a wave to cover.</p>
     <div class="rpTake">
       <div class="rpHud">${clock(t)}</div>
       <div><h4>${title}</h4><p>${note}</p></div>
     </div>
     <div class="rpFrames">${film.map(([time],i)=>`<button data-do="rpFrame" data-val="${i}" aria-pressed="${s.frame===i}">${clock(time)}</button>`).join('')}</div>
     <div class="row">${link(video('pLKTXdN6a2Y',t+343),'Watch near '+clock(t))}${link('https://gol.gg/game/stats/74232/page-timeline/','Event timeline')}</div>
     <h4>Reopen the Cloud9 decision</h4>
     <p>Keep ${esc(x.p.mapping.Jungle)} on bot cover. Recompute which jobs the other four can fill and how many earlier lineups could do the same. Then run a pair of repetitions with and without that delay.</p>
     <div class="row">${button('rpDelay',s.data?.held==='Jungle'?'Restore all five':'Hold out the jungler','primary')}${button('rpPractice','Add a 15-minute test','textlink')}</div>
     <p class="rpSmall">Hand-checked broadcast notes. The timestamps use the in-game clock. They establish positions at those moments only. No claim of causation.</p>`
}

function drill(ctx,s,x){
  const {p,r,pick,game,d,test}=x
  const duties=names(test.assignment)
  const onFilm=bridge(pick,game)
  const runner=d.held|| (s.active?'Jungle':'Top')
  const held=p.mapping[runner]
  const lifting=d.held?`${held} is occupied in the selected test. Restore that player on the second run.`:`On the second run, require ${held} to cover a wave and call a replacement or abort.`
  return {
    name:onFilm?'Who covers bottom?':'Test the assignment',cost:15,risks:['comparison'],pinned:true,
    setup:`Draft ${p.pair.join(' + ')}. Call these jobs at once — ${duties}.`,
    test:`Set the same wave and vision twice. ${lifting} Record the first enemy commitment and the first time every job is filled.`,
    fail:'Reject the call if a player takes two simultaneous jobs, the wave has no owner, or someone is late without a trade call.',
    reason:`${game.vs} vs ${d.team}, ${game.at.slice(0,10)} G${game.game}. ${pick.passed} of ${r.requests} modeled tests covered. ${onFilm?'Review Pantheon at the bot tower at 10:21.':'Use this draft as a comparison, then verify execution in the scrim.'}`,
    source:onFilm?'https://www.youtube.com/watch?v=pLKTXdN6a2Y&t=962s':'',
    lineup:p.mapping,route:s.active,cases:r.requests,
  }
}

export function assignmentDesk({api,show,close,render,context,open,practice,inspect,present}){
  let s=initial(),trial=null,revision=0,archive=null
  const reset=()=>{revision++;s=initial();trial=null}
  async function fields({held,cap,ix=null}){
    const token=++revision
    const ctx=context()
    const data=!held&&cap===2?null:await api('repertoire',{config:ctx.C,cap,held})
    if(token!==revision)return
    Object.assign(s,{data,script:0,ix})
    render()
  }
  function loadRow(value){
    s.ix=+value
    const row=chosen(context(),s)
    const n=row.r.scripts.findIndex(script=>script.tests[s.ix].gap)
    if(n>=0)s.script=n
  }
  function action(k,v){
    const ctx=context(),x=chosen(ctx,s)
    if(k==='rpGo'){revision++;s={...initial(),active:+v};return open()}
    if(k==='rpReset'){revision++;s={...initial(),active:s.active};return render()}
    if(k==='rpRoute'){Object.assign(s,{active:+v,script:0,ix:null});return render()}
    if(k==='rpFilter'){Object.assign(s,{filter:v,ix:null,script:0});return render()}
    if(k==='rpOld'){loadRow(v);return render()}
    if(k==='rpMiss'||k==='rpScript'){s.script=+v;return render()}
    if(k==='rpCap')return fields({held:x.d.held,cap:+v,ix:x.pick?.index})
    if(k==='rpHeld')return fields({held:v||null,cap:x.d.cap,ix:x.pick?.index})
    if(k==='rpRules')return show('The job comparison',rules(ctx,s,x),true)
    if(k==='rpAudit'){
      show('Earlier alternatives','<p>Checking all first-seat drafts…</p>',true)
      const token=revision
      return (archive?Promise.resolve(archive):api('repertoire-audit')).then(value=>{
        archive=value
        if(revision===token&&present('Earlier alternatives'))show('Earlier alternatives',audit(ctx,archive),true)
      })
    }
    if(k==='rpInspect'){
      const [id,route]=v.split('|').map(Number)
      return inspect(id).then(ok=>{
        if(!ok)return
        s={...initial(),active:route,filter:'other'}
        open()
        window.scrollTo(0,0)
      })
    }
    if(k==='rpFilm'||k==='rpFrame'){
      s.frame=+(v||0)
      return show('Pressure on bot',clip(ctx,s,x),true)
    }
    if(k==='rpDelay'){
      close()
      return fields({held:x.d.held==='Jungle'?null:'Jungle',cap:x.d.cap,ix:x.pick.index})
    }
    if(k==='rpPractice'&&x.test){
      trial=drill(ctx,s,x)
      close()
      return practice()
    }
    if(k==='rpClear'){trial=null;return render()}
    throw Error('Unknown job comparison action.')
  }
  return {action,reset,state:()=>s,trial:()=>trial}
}

function audit(ctx,a){
  const t=a.summary[2],cohort=a.records[2].filter(r=>r.unseen)
  const joined=t.counterexamples
  const col=n=>`<b>${n}</b>`
  return `<div class="eyebrow">Historical replay　/　No staff edits</div>
   <h3>Do fresh picks give away a familiar job?</h3>
   <p>Of ${a.windows} Cloud9 first-seat games across ${a.series} series, only ${a.supported} had two modeled routes. The remainder lacked a complete finish in the default player pools. ${t.unseen.routes} proposed routes never appeared together against the opponent in any slot, despite at least five chances to face that exact closing pair.</p>
   <p>${t.unseen.routes-t.scored.routes} lacked a qualifying assignment. Among the other ${t.scored.routes}, <strong>${joined.routes} had an earlier lineup with all the same options</strong> despite sharing neither closing champion and at most two picks total. These cases span ${joined.games} games in ${joined.series} series. A match can have additional options.</p>
   <div class="rpAudit">
    <div><strong>Job limit</strong><strong>Covered</strong><strong>Same menu</strong><strong>Open too</strong></div>
    ${[1,2,5].map(cap=>{
      const stats=a.summary[cap]
      return `<div class="${cap===2?'central':''}"><span>Up to ${cap}</span>${[stats.counterexamples,stats.withSameOptions,stats.withOpportunity].map(x=>col(x.routes+' / '+stats.scored.routes)).join('')}</div>`
    }).join('')}
   </div>
   <p>“Same menu” requires no additional options. “Open too” requires an earlier matching lineup when the original two closers were both available at turn 17. All columns require different champions as above. Two people per job is the primary test.</p>
   <h4>Every qualifying proposal</h4>
   <p>Select a row to replace your working draft with that replay’s default pools. Counts are matching earlier fives over eligible fives after excluding shared closing champions and more than two total shared picks. Unscored means no qualifying mover.</p>
   <div class="rpSamples">${cohort.map(r=>`<button data-do="rpInspect" data-val="${r.id}|${Number(r.mode==='side')}">
   <span>${ctx.date(r.at).slice(0,-5)} · G${r.game} <strong>${ctx.esc(r.opponent)}</strong></span>
   <span>${ctx.esc(r.pair.join(' + '))}<small>${r.mode} · 0 of ${r.open} exact</small></span>
   <b>${r.evaluable?r.independent+' / '+r.distinct:'Unscored'} ${ctx.icon('arrow',14)}</b>
   </button>`).join('')}</div>
   <p>The six playoff first seats use the fixed earlier archive. Earlier teams, games and series recur across comparisons. The subset is small and selected. The tag rules are assumptions. No executed strategy, win or staff knowledge was measured.</p>`
}
