import {portrait} from './map.js'
import {studies} from './riot/studies.js'
import {videoLink} from './proof.js'

const methods={strict:'Player record',catalog:'Role catalog',league:'Earlier LCS'}
const describe=p=>p.mode==='river'?'River collapse':'Side pressure'
const join=p=>p.pair.join(' + ')
const starts=n=>n+' start'+(n===1?'':'s')
const permissions=method=>[...method.F.permissions,...method.S.permissions]
const short=(ctx,p)=>ctx.esc(p.player||ctx.D.scouts[p.seat].team)
const table=(head,rows)=>`<div class="tablewrap"><table><thead><tr>${head.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
const pickButtons=(ctx,menu,value)=>menu.map(([key,label])=>`<button type="button" data-do="vsRead" data-val="${key}" aria-pressed="${value===key}">${label}</button>`).join('')

// The upper and lower registers share one row of S4 champions. Each arc
// joins two legal partners. Ordering keeps the shared picks in the middle.
function strings(ctx,split,pick){
  const {branches,common}=split
  const unique=branches.map(b=>b.names.filter(n=>!common.includes(n)).sort())
  const names=[...unique[0],...common,...unique[1]]
  const x=n=>(names.indexOf(n)+.5)*600/names.length
  function arcs(b,i){
    const edges=[]
    for(const a of names){
      for(const c of (b.lasts[a]||[])){
        if(x(a)>=x(c))continue
        const high=Math.sqrt((x(c)-x(a))/600)*94
        const y=i?121:79
        const emphasis=pick===a||pick===c
        edges.push(`<path class="${emphasis?'live':''}" d="M${x(a)},${y} A${(x(c)-x(a))/2},${high} 0 0 ${1-i} ${x(c)},${y}"/>`)
      }
    }
    return `<g class="vLine${i}">${edges.join('')}</g>`
  }
  const connected=new Set(branches.flatMap(b=>b.lasts[pick]||[]))
  return `<div class="vsStrings ${pick?'vsSelected':''}">
    <svg viewBox="0 0 600 200" preserveAspectRatio="none" aria-hidden="true">${branches.map(arcs).join('')}</svg>
    <div class="vsKeys" role="group" aria-label="Try an opposing fourth pick">
    ${names.map(n=>{
      const roles=branches.filter(b=>b.lasts[n]).map(b=>b.permission.role.toLowerCase()).join(' or ')
      const title=ctx.esc(n+' · '+split.champion+' '+roles)
      return `<button class="plain ${connected.has(n)?'linked':''}" data-do="vsPick" data-val="${ctx.esc(n)}" title="${title}" aria-label="${title}" aria-pressed="${n===pick}">${portrait(n)}</button>`
    }).join('')}</div>
  </div>`
}

function register(ctx,b,i,pick){
  const e=b.permission
  const partners=b.lasts[pick]||[]
  const label=`${e.support} LCS series ${ctx.icon('arrow',14)}`
  return `<div class="vsRegister vLine${i}">
    <div class="vsIdentity"><strong>${e.role}</strong><span>${short(ctx,e)} · ${starts(e.prior)}</span>${ctx.button('vsSource',label,'plain',i)}</div>
    <div class="vsCount">${pick?`<span>${partners.length?'last picks':'no finish'}</span><b>${partners.length}</b>`:`<span>pairs</span><b>${b.pairs}</b>`}</div>
  </div>`
}

function movement(ctx,split,pick,mode){
  const {button,D,icon}=ctx
  const {branches,champion,policy}=split
  const together=D.visible.methods[policy]
  const branch=mode==='both'?null:branches[+mode]
  const now=branch||together
  const best=now.best
  const fragile=branches.find(b=>b.denials.length)
  const test=fragile?.denials[0]
  const other=branches.find(b=>b!==fragile)
  const hidden=branches.filter(b=>b.lasts[pick])
  let head,copy
  if(pick){
    head=`${portrait(pick)} ${pick} fourth`
    copy=`<div class="vsPartners">${branches.map(b=>`<div><small>${champion} ${b.permission.role.toLowerCase()} · last pick</small><span>${b.lasts[pick]?.join(' · ')||'No finish in this pool'}</span></div>`).join('')}</div>
    <p>${hidden.length===2?'Both roles stay open.':champion+' must go '+hidden[0].permission.role.toLowerCase()+' in these pools.'} Counted before Cloud9 takes its two picks.</p>`
  }else if(fragile){
    head=`They can take <em>${test}.</em>`
    copy=`<p>With ${champion} ${fragile.permission.role.toLowerCase()}, <strong>${join(fragile.best)}</strong> holds ${fragile.best.value} of 5 checks. Shift ${champion} to ${other.permission.role.toLowerCase()} and ${test} can go fourth, denying that pair.</p>
    ${button('vsPick','Try '+test+' fourth '+icon('arrow',15),'textlink',test)}`
  }else{
    head='What survives?'
    copy=`<p>Change the role to see which Cloud9 pair holds up against every modeled fourth and fifth pick.</p>`
  }
  return `<aside class="vsPaper">
    <div class="vsIntro" aria-live="polite"><div class="eyebrow">${pick?'Test pick · turn 17':'The counterpick'}</div>
      <h3>${head}</h3>${copy}</div>
    <div class="vsCall">
      <div class="vsChoice" role="group" aria-label="Roles to allow">${pickButtons(ctx,[...branches.map((b,i)=>[String(i),b.permission.role+' only']),['both','Both roles']],mode)}</div>
      <div class="vsSafety" aria-live="polite">
      <div class="eyebrow">Best fixed pair · all fourth picks</div>
      <strong>${join(best)}</strong>
      <p>${describe(best)} · ${best.value}/5 minimum ${best.value===now.floor?'· ties two plans':'· two plans hold '+now.floor+'/5'}</p>
      </div>
      ${button('vsApply',pick?'Play against '+pick+' '+icon('arrow',17):'Allow '+(branch?branch.permission.role.toLowerCase():'both roles')+' '+icon('arrow',17),'primary',mode)}
    </div>
  </aside>`
}

function spread(ctx,s){
  const {D,button}=ctx
  const {split,methods}=D.visible
  const {branches,champion,policy,common}=split
  const proposed=methods[policy]
  const art=studies[champion]
  const shared=proposed.S.common
  return `<section class="vsSpread ${art?'':'noPlate'}">
    ${art?`<div class="vsArt"><img width="308" height="560" src="riot/${art}" alt="${champion}"></div>`:''}
    <div class="vsInstrument">
      <div class="eyebrow">Role study　/　${policy==='league'?'Earlier LCS':'Catalog'} hypotheses</div>
      <h2>Where does <em>${champion}</em> go?</h2>
      <p>${common.length} of ${proposed.names.length} fourth picks fit either role. ${shared===0?'No closing pair does.':shared+' closing pairs do.'}</p>
      <div class="vsScore">
        ${register(ctx,branches[0],0,s.pick)}
        ${strings(ctx,split,s.pick)}
        ${register(ctx,branches[1],1,s.pick)}
      </div>
      <div class="vsKey">${s.pick?button('vsPick','Clear '+s.pick+' · show all pairs','textlink',''):'One arc per closing pair. Select a portrait to test pick four.'}</div>
    </div>
    ${movement(ctx,split,s.pick,s.mode)}
  </section>
  <div class="vsLower">
    <span>Starts in role before ${ctx.date(D.before)}. Both assignments require approval.</span>
    ${button('vsQuiz','Blind role test →','textlink')}
    ${D.historical?button('vsReveal','Reveal the recorded roles →','textlink'):''}
    ${button('vsAudit','Review all 43 openings →','textlink')}
  </div>`
}

function exceptions(ctx){
  const {D,button,R}=ctx
  const views=D.visible.methods
  return `<section class="vsReview">
    <header><div class="eyebrow">Draft lab　/　Visible roles</div><h2>No supported fork</h2>
    <p>${R.reason}</p>
    <p>Keep the six champions on stage. Allow only the fewest missing roles that let each side finish. The current player pools stay in force until you approve a change.</p>
    <div class="row">${button('pools','Edit pools')}${button('series','Series room')}${button('reset','Restore example')}</div></header>
    <div class="vsSources">${Object.entries(views).map(([key,m])=>{
      const edges=permissions(m)
      const ties=['F','S'].some(k=>m[k].options.length>1)
      return `<article><div class="eyebrow">${key==='league'?'Observed elsewhere':'Manual rules'}</div>
      <h3>${methods[key]}</h3>
      ${edges.length?edges.map(e=>`<div class="vsEdge">${portrait(e.champion)}<div><b>${e.champion} · ${e.role}</b><span>${short(ctx,e)} · ${starts(e.prior)} · ${e.support} LCS series</span></div></div>`).join(''):'<p>No eligible role to add.</p>'}
      ${ties?'<p>Includes tied alternatives. The roles may be mutually exclusive.</p>':''}
      <div class="vsResult">
        <p>${m.F.menu} Cloud9 pairs · ${m.S.menu} opposing pairs</p>
        ${m.supported?`<strong>${m.floor}/5 minimum · ${m.names.length} replies</strong>`:`<p>${m.reason}</p>`}
        ${edges.length?button('vsApply',m.supported?'Allow these roles →':'Apply partial change',m.supported?'primary':'',key):''}
      </div></article>`
    }).join('')}</div></section>
    <div class="vsLower"><span>Selected player starts and LCS series in role before ${ctx.date(D.before)}.</span>
    ${D.historical?button('vsReveal','Reveal recorded roles →','textlink'):''}${button('vsAudit','Review all 43 openings →','textlink')}</div>`
}

function findings(ctx,split,i){
  const b=split.branches[+i],e=b.permission
  const players=new Set(b.history.map(g=>g.actor))
  return `<div class="eyebrow">Prior series · before ${ctx.date(ctx.D.before)}</div>
  <h3>${split.champion} ${e.role.toLowerCase()}</h3>
  <p>${short(ctx,e)} has ${starts(e.prior)} in this role in the selected team history. Across the LCS, ${b.history.length} verified games in ${e.support} series involve ${players.size===1?'one player, '+ctx.esc(b.history[0].actor):players.size+' players'}. This gives staff a role to check. Player comfort is unknown.</p>
  ${table(['Date','Player','Match','Game','Patch'],b.history.map(g=>[ctx.date(g.date),ctx.esc(g.actor),g.team+' vs '+g.rival,g.game,g.patch]))}
  <p class="mininote">Counts follow your patch and cutoff filters. Roles come from scoreboard records. No later game in this series contributes.</p>`
}

function paper(ctx,data,key,filter){
  const totals=data.totals[key]
  const names=Object.keys(methods)
  const rows=data.rows.filter(r=>(key==='all'||r.playoffs===(key==='playoffs'))&&
    (filter==='all'||filter==='miss'&&r.results.league.supported&&!r.results.league.pairHit||
      filter==='ties'&&names.some(k=>r.results[k].ties)))
  const {button}=ctx
  const status=x=>x.supported?x.pairHit?'Both':x.fourthHit?'Fourth':'Miss':'No plan'
  return `<div class="vsAudit">
    <div class="row tabs">${[['all','All games'],['regular','Regular archive'],['playoffs','Playoffs']].map(([k,label])=>button('vsPeriod',label,key===k?'active':'',k)).join('')}</div>
    <h3>${totals.strict.windows} openings · ${totals.strict.series} series</h3>
    <p>Allow missing roles only on visible picks. Each row starts from the same frozen player pools. A fourth pick counts only when Cloud9 has two plans. Compare coverage with the number of replies admitted.</p>
    ${table(['Source','Two plans','Series','Replies','Fourth hit','Pair hit'],names.map(k=>{
        const x=totals[k]
        return [methods[k],x.supported+' / '+x.windows,x.supportedSeries,x.candidates,x.fourthHits,x.pairHits]
      }))}
    <p>Pair hit means their two actual closing champions could fit together before Cloud9’s intervening picks. A larger menu alone can cover more picks.</p>
    <h3>Did the suggested roles occur?</h3>
    ${table(['Source','Allowed','Matched','Wrong','Unknown','Tied cases'],names.slice(1).map(k=>{
      const x=totals[k]
      return [methods[k],x.approvals,x.correct,x.approvals-x.correct-x.unlabeled,x.unlabeled,x.ties]
    }))}
    <p>One count per added champion and role, including partial changes and ties. An unknown role has no matching scoreboard. The player may differ from the assumed roster. These retrospective examples cannot establish player comfort.</p>
    <div class="row tabs">${[['all','All'],['miss','Earlier LCS pair misses'],['ties','Tied roles']].map(([k,label])=>button('vsFilter',label,filter===k?'active':'',k)).join('')}</div>
    <p>Open a game to restore the strict pools. “Fourth” means only their first closing pick was covered.</p>
    ${rows.length?table(['Game','Recorded picks',...names.map(k=>methods[k])],rows.map(r=>[
       button('vsInspect',ctx.date(r.date)+' · '+r.opponent+' G'+r.game+' →','textlink',r.id),
       r.actual.join(' → '),...names.map(k=>status(r.results[k]))])):'<p>No games match this filter.</p>'}
  </div>`
}

function actual(ctx,result){
  const {D}=ctx
  const team=D.scouts.S.team
  const [fourth,a,b,last]=result.actions
  const split=D.visible.split
  const roles=result.roles[team]
  const cards=Object.entries(result.roles).map(([name,record])=>`<h3>${name}</h3>${Object.keys(record).length?
    `<div class="vsActual">${Object.entries(record).map(([role,[actor,c]])=>`<div><small>${role}</small>${portrait(c)}<b>${c}</b>${ctx.esc(actor)}</div>`).join('')}</div>`:'<p>No matched role labels for this team.</p>'}`)
  const lane=split&&Object.keys(roles).find(r=>roles[r][1]===split.champion)
  const both=split?.branches.filter(x=>x.names.includes(fourth))
  const pair=both?.some(x=>x.lasts[fourth].includes(last))
  return `<div class="eyebrow">Observed · turn 17 through 20</div>
  <h3>${team} took ${fourth}.</h3>
  <p>Cloud9 closed with <strong>${a} + ${b}</strong>. ${team} last-picked <strong>${last}</strong>.</p>
  ${split?`<p>${lane?`${ctx.esc(roles[lane][0])} played ${split.champion} ${lane.toLowerCase()}. `:''}${both.length===2?'Both placements admitted '+fourth+'.':both.length===1?'Only '+both[0].permission.role.toLowerCase()+' admitted '+fourth+'.':'Neither placement admitted '+fourth+'.'} ${pair?'The recorded pair fit the combined pool.':'The recorded pair fell outside the combined pool.'}</p>`:''}
  ${cards.join('')}
  <p>The opening and role study used only the six public picks, bans, locks and earlier records. The historical lineup cannot tell us what the teams planned.</p>
  ${videoLink(ctx.game)}
  ${ctx.button('actual','Take to Series room','primary')}`
}

const fresh=()=>({mode:'both',pick:'',back:null,quiz:null})

function probe(split){
  if(!split||!split.common.length)return
  const branch=split.branches.find(b=>b.denials.length)
  if(!branch)return
  const fourth=branch.denials[0]
  const survivor=split.branches.find(b=>b.lasts[fourth])
  if(!survivor)return
  return {
    champion:split.champion,shared:split.common[0],fourth,
    role:survivor.permission.role,denied:join(branch.best)
  }
}

// Stable quiz order. Derive it solely from public candidate names so the
// sequence gives no information about the role behind the next card.
function series(split,round){
  const names=[...new Set(split.branches.flatMap(b=>b.names))].sort()
  const key=name=>[...name].reduce((h,c)=>Math.imul(h^c.charCodeAt(0),16777619),2166136261+round)>>>0
  names.sort((a,b)=>key(a)-key(b))
  return {names,round,attempts:[]}
}

function question(ctx,split,quiz){
  const {names,attempts}=quiz
  const {button,esc}=ctx
  const n=attempts.length
  const answered=!!quiz.last
  const c=names[answered?n-1:n]
  const correct=attempts.filter(a=>a.right).length
  const valid=split.branches.filter(b=>b.lasts[c])
  const options=split.branches.map(b=>b.permission.role).concat(['Both roles'])
  const target=valid.length===2?'Both roles':valid[0].permission.role
  const ends=valid.map(b=>`<li><strong>${b.permission.role}</strong> · ${b.lasts[c].join(' / ')}</li>`).join('')
  return `<div class="eyebrow vsBlind">Pool exercise · ${n+Number(!answered)} / ${names.length}</div>
    <h3>${portrait(c)} ${c} fourth</h3>
    ${!answered?`<p>Where can ${split.champion} still play before Cloud9 locks its pair? Use only these two modeled placements.</p>
    <div class="row">${options.map(option=>button('vsAnswer',option,'',option)).join('')}</div>`:
    `<p><strong>${quiz.last.right?'Correct.':'You called '+esc(quiz.last.choice)+'.'} ${target}.</strong> Possible last picks</p>
    <ul>${ends}</ul>
    <div class="row">${n===names.length?button('vsQuiz','Repeat test','primary'):button('vsNext','Next pick →','primary')}
    ${button('vsTrace','See these partners','',c)}</div>`}
    <p class="mininote">${correct} correct in ${n} calls. Counts reflect the chosen pools. No historical role or result enters the key.</p>`
}
export function roleStudy({api,context,show,close,render,update,action}){
  let s=fresh(),records=null,period='all',filter='all'
  return {
    reset(){s=fresh()},
    approved(){return s.back?.label||''},
    probe(){return s.back?.probe},
    room(ctx){return ctx.D.visible.split?spread(ctx,s):exceptions(ctx)},
    banner({button,R}){
      return s.back?`<div class="vsBack"><span>Role assumption · ${s.back.label}</span>${R?.bestFixed?.value?button('practiceFixed','Rehearse '+join(R.bestFixed)+' · fixed →','textlink'):''}${button('vsBack','Revisit roles →','textlink')}</div>`:''
    },
    async act(key,value){
      const ctx=context()
      const {C,D}=ctx
      const split=D.visible?.split
      switch(key){
        case 'vsTrace':close();s.pick=value;s.mode='both';render();break
        case 'vsQuiz':case 'vsNext':case 'vsAnswer':{
          if(key==='vsQuiz')s.quiz=series(split,(s.quiz?.round||0)+1)
          if(key==='vsNext')s.quiz.last=null
          if(key==='vsAnswer'&&!s.quiz.last){
            const c=s.quiz.names[s.quiz.attempts.length]
            const allowed=split.branches.filter(b=>b.lasts[c])
            const answer=allowed.length===2?'Both roles':allowed[0].permission.role
            s.quiz.last={choice:value,right:value===answer}
            s.quiz.attempts.push(s.quiz.last)
          }
          show('Blind role test',question(ctx,split,s.quiz))
          break
        }
        case 'vsSource':show('Earlier evidence',findings(ctx,split,value),true);break
        case 'vsReveal':{
          const game=await api('reveal',C)
          if(D===context().D)show('The recorded lineup',actual(ctx,game),true)
          break
        }
        case 'vsPick':
          s.pick=s.pick===value?'':value
          if(s.pick&&s.mode!=='both'&&!split.branches[+s.mode].lasts[s.pick])s.mode='both'
          render();break
        case 'vsRead':
          s.mode=value
          if(s.pick&&s.mode!=='both'&&!split.branches[+s.mode].lasts[s.pick])s.pick=''
          render();break
        case 'vsApply':{
          const changes=split&&value!=='both'?[split.branches[+value].permission]:
            permissions(D.visible.methods[split?.policy||value])
          const proposed=structuredClone(C)
          proposed.edits??={}
          for(const e of changes){
            proposed.edits[e.seat]??={}
            proposed.edits[e.seat][e.role]??={}
            proposed.edits[e.seat][e.role][e.champion]=true
          }
          const previous=s
          const label=changes.map(e=>e.champion+' '+e.role.toLowerCase()).join(' · ')
          await update(proposed,'lab')
          if(context().C!==proposed)break
          s.back={label,config:C,previous,probe:value==='both'?probe(split):null}
          if(previous.pick&&context().R?.responses?.some(r=>r.name===previous.pick))await action('choose',previous.pick)
          else{render();window.scrollTo(0,0)}
          break
        }
        case 'vsBack':{
          const old=s.back
          await update(old.config,'lab')
          s=old.previous
          render();window.scrollTo(0,0);break
        }
        case 'vsInspect': await action('case',value);window.scrollTo(0,0);break
        case 'vsPeriod':
        case 'vsFilter':
        case 'vsAudit':
          if(key==='vsPeriod')period=value
          if(key==='vsFilter')filter=value
          if(key==='vsAudit'){period='all';filter='all'}
          records??=await api('visible-audit')
          if(D===context().D)show('Role coverage',paper(ctx,records,period,filter),true)
          break
        default:throw Error('Unknown role action.')
      }
    }
  }
}
