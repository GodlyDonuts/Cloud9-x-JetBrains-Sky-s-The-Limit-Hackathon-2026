import {videoLink} from './proof.js'
// Earlier player observations and independent attempts to refute the chosen lines.
const formats = new Intl.NumberFormat('en-US', {maximumFractionDigits:1})
const mid = values=>{
  if(!values.length) return null
  const sorted = [...values].sort((a,b)=>a-b)
  return (sorted[Math.floor((sorted.length-1)/2)] + sorted[Math.floor(sorted.length/2)])/2
}
const gain = (v,i)=>v[i+1]-v[i]
const fmt = x=>x===null?'—':formats.format(x)
const who = (scout,role)=>scout.lineup[role]||role
const load = (scout,role,champion)=>scout.games.filter(g=>{
  const r=g.players?.[role]
  return r && r[0]===who(scout,role) && (!champion||r[1]===champion)
})
const stats = (scout,role,champion)=>{
  const rows=load(scout,role,champion)
  const median=i=>mid(rows.map(g=>gain(g.players[role],i)))
  return {n:rows.length,cs:median(2),gold:median(4)}
}
const source=`<p class="note">Reported player roles and resources adapted from <a target="_blank" rel="noreferrer" href="https://chaincc.lol/free/data">ChainCC</a> · CC BY 4.0. A scoreboard cannot tell us the path a player took or why they moved.</p>`
export function roleLabel(D){
  return D.playerMinimum?`Player roles · ${D.playerMinimum}+`:'Role catalog'
}
export function lineup({D,M,button},mapping){
  const s=D.scouts.F
  const rows=M.roles.map(role=>{
    const c=mapping[role]
    return {role,c,player:who(s,role),on:stats(s,role,c),all:stats(s,role)}
  })
  const max=Math.max(...rows.flatMap(x=>[x.all.cs||0,x.on.cs||0]),1)*1.05
  return `<div class="lineupstats">
   <div class="laneHead"><span>Role / player</span><span>Champion</span><span>Games</span><span>CS gain · 10–15</span></div>
   ${rows.map(({role,player,c,on,all})=>button('observations',
     `<span>${player}<small>${role}</small></span><strong>${c}</strong>
     <span class="${on.n<2?'thin':''}">${on.n}<small>of ${all.n}</small></span>
     <span class="resource"><b>${fmt(on.cs)}</b><span><i style="width:${(on.cs||0)*100/max}%"></i>${all.n?`<u style="left:${all.cs*100/max}%"></u>`:''}</span></span>`,
     'plain',role+'|'+c)).join('')}
  </div>`
}
export function rosterReport(ctx){
  const {D,R,button}=ctx
  return `<div class="eyebrow">Earlier LCS games · before ${D.before} UTC</div>
  <h3>Who has played it?</h3>
  <p>${D.playerMinimum?'Require '+D.playerMinimum+' earlier game(s) on each player, champion and role, including the opening picks.':'The catalog assigns plausible lanes, including unplayed flexes.'} Use the last observed five unless you change the roster. Explicit pool edits take priority.</p>
  <p class="laneKey"><i></i>Median CS gained from 10 to 15 min on this pick <b></b> Same player across all picks in role</p>
  ${R.plans.map((p,i)=>`<h4>${i?'B · Side pressure':'A · River collapse'}</h4>${lineup(ctx,p.mapping)}`).join('')}
  <p>Open a player row for the underlying games. Small samples in amber. The bars describe past farm, with no adjustment for opponent, patch or game state.</p>
  <div class="row">${button('pools','Edit roster & roles','primary')}${D.before>='2026-06-13'?button('resources','Frozen resource study','', 'roster'):''}</div>${source}`
}
export function observations(ctx,value){
  const {D,button}=ctx
  const [role,c]=value.split('|')
  const s=D.scouts.F, player=who(s,role), rows=load(s,role,c)
  const a=stats(s,role,c),b=stats(s,role)
  return `<div class="eyebrow">Observed · Cloud9 · ${role}</div>
  <h3>${player} on ${c}</h3>
  <p>${a.n} of ${b.n} earlier ${role.toLowerCase()} games. ${a.n<2?'Too little evidence to infer a pattern.':'Includes different matchups and patches unless filtered.'}</p>
  <div class="facts"><div><strong>Median CS gained · 10–15</strong><b>${fmt(a.cs)} vs ${fmt(b.cs)}</b></div>
   <div><strong>Median gold gained · 10–15</strong><b>${fmt(a.gold)} vs ${fmt(b.gold)}</b></div></div>
  <p>On ${c} compared with all earlier ${player} games in this role, including ${c}.</p>
  ${[...rows].reverse().map(g=>{const v=g.players[role];return `<details><summary>${g.at.slice(0,10)} · ${g.vs} · G${g.game} · ${v[2]} → ${v[3]} CS</summary><p>Patch ${g.patch} · ${g.at} UTC<br>Gold ${fmt(v[4])} → ${fmt(v[5])} · CS ${v[2]} → ${v[3]}<br>${Object.values(g.players).map(x=>x[0]+' · '+x[1]).join(' / ')}</p><p>ChainCC game ${g.reference}</p>${videoLink(g)}</details>`}).join('')}
    <div class="row studyBack">${D.defense?'':button('roster','All roles')} ${button('pools','Review approval')}</div>${source}`
}

// A legal fourth pick may kill a named pair, yet leave its tactical job achievable.
export function escapeRoute(R, focus){
  if (!R?.plans) return null
  const rows=focus?[focus]:R.responses
  const matches=rows.flatMap(r=>r.details.flatMap((d,i)=>{
    const rescue=d.rescue
    if (!rescue?.shifted.length||rescue.count===0) return []
    const [role,champion]=rescue.shifted[0]
    return [{r,i,d,rescue,role,champion}]
  }))
  return matches.sort((a,b)=>Number(b.d.denied)-Number(a.d.denied)||b.r.count-a.r.count)[0]
}
export function escapePanel(ctx, name){
  const {D,R,button,routes}=ctx
  const {r,d,i,rescue,role,champion}=escapeRoute(R,R.responses.find(r=>r.name===name))
  const s=D.scouts.F, prior=load(s,role,champion)
  const player=who(s,role)
  return `<div class="eyebrow">Turn 17 · ${r.name} · ${routes[i]}</div>
    <h3>${champion} changes lanes.</h3>
    <p>${d.denied?r.name+' denies '+R.plans[i].pair.join(' + ')+'.':'The original pair falls short.'} ${rescue.count} other ${routes[i].toLowerCase()} finish${rescue.count===1?'':'es'} reach at least ${r.floor} checks. Every one requires <strong>${champion} ${role.toLowerCase()}</strong> within these pools.</p>
    <div class="escapeLine">
      <span>${R.plans[i].pair.join(' + ')}<b>${d.denied?'Denied':d.score+' / 5'}</b></span>
      <span>${rescue.pair.join(' + ')}<b>${rescue.score} / 5</b></span>
    </div>
    <p>${player} · ${champion} ${role.toLowerCase()} in <strong>${prior.length} of ${load(s,role).length}</strong> earlier games. ${prior.length?`Last seen against ${prior.at(-1).vs} on ${prior.at(-1).at.slice(0,10)}, Game ${prior.at(-1).game}.`:'No previous appearance. Verify with the player.'}</p>
    ${prior.some(g=>g.at==='2026-05-23 21:50'&&g.vs==='FlyQuest'&&g.game===3)&&champion==='Twisted Fate'&&role==='Top'?'<p>Cloud9 lost that game. The <a href="https://gol.gg/game/stats/78678/page-fullstats/" target="_blank" rel="noreferrer">player record</a> confirms the role. The <a href="https://gol.gg/game/stats/78678/page-game/" target="_blank" rel="noreferrer">result</a> gives us no reason to assume the matchup works.</p>':''}
    <div class="row">${button('veto','Test without '+champion+' '+role.toLowerCase(),'primary',r.name)}
     ${button('takeRescue','Play substitute','',r.name)}</div>
    <h4>Alternative assignment · worst reply ${rescue.last}</h4>${lineup(ctx,rescue.mapping)}
    <p>${rescue.options.length<rescue.count?'First '+rescue.options.length+' of '+rescue.count:'All qualifying pairs'} · ${rescue.options.map(p=>p.join(' + ')).join(' / ')}</p>
    <p>The draft is legal in this model. Rehearse the matchup before trusting a rare assignment. Select a player row to inspect earlier games.</p>${source}`
}
export function scoutPanel({D,R,button},name){
  const {rows,priorS4Games,priorS4Series}=R.scouting
  const row=rows.find(r=>r.champion===name)||rows[0]
  const {champion:c,factors:f}=row
  const s=D.scouts.S
  const explain=(k,title,none)=>{
    const x=row.examples[k]
    const shared=x?[...x.sharedOpens,...x.sharedOpposingOpens]:[]
    return `<div><strong>${title}</strong>${x?`<b>${x.picked}</b><p>${x.at.slice(0,10)} · G${x.game} against ${x.against} · ${x.patch}<br>${shared.length?'Shared picks · '+shared.join(' + '):'No opening picks in common.'} ${x.sameDepth?'Same first-game or later-game group.':''}</p>`:`<p>${none}</p>`}</div>`
  }
  const positions=Object.entries(s.played).filter(([,counts])=>counts[c]).map(([role,counts])=>who(s,role)+' · '+role.toLowerCase()+' × '+counts[c])
  return `<div class="eyebrow">Observed · ${s.team} · ${priorS4Games} fourth picks across ${priorS4Series} series</div>
  <h3>Would they take ${c}?</h3>
  <p>${f.clubS4Open?`<strong>${f.clubS4Picks} of ${f.clubS4Open}</strong> earlier fourth picks when open.`:'No earlier opportunities at this turn.'} ${positions.join(' / ')||'No earlier starts for the selected five.'} All slots included in the player counts.</p>
  <div class="facts">${explain('support','Took it','No earlier selection on this turn.')}${explain('counterexample','Passed while open','No earlier pass on record.')}</div>
  <p>Availability excludes bans, prior picks and shared locks. Examples maximize overlap with the six opening picks. The same lanes may not have been open.</p>
  <div class="row">${button('choose','Test '+c,'primary',c)} ${button('all','All replies')}</div>
  <h4>Scouting order · exploratory</h4>
  <p>${c} ranks ${row.rank} of ${rows.length} by a recency and lineup similarity model. Other LCS teams took it in ${f.otherS4Picks} of ${f.otherS4Open} available turns. Use this order to review tape. Predictive validation failed.</p>
  <div class="scoutnames">${rows.map(r=>button('scout',r.rank+'　'+r.champion,r===row?'active':'',r.champion)).join('')}</div>
  ${button('rankReport','Why the prediction failed →','textlink')}`
}
export function rankReport(report){
  const p=report.primary
  const r=p.ranking['conditional-s4']
  const pct=x=>Math.round(x*100)+'%'
  return `<div class="eyebrow">LCS replay · June–August 2026</div><h3>${report.success?'Review the ranking':'Use for review only.'}</h3>
  <p>Each replay used earlier whole series. The experiment used the frozen lane catalog and a two-pick team minimum. Your live player pools can give a different list.</p>
  <div class="facts"><div><strong>Actual S4 in the menu</strong><b>${p.supported} / ${p.games}</b><p>Across ${p.series} series. The 95% series bootstrap interval for coverage is ${p.intervals.coverage.map(pct).join('–')}. The minimum was 70%.</p></div>
  <div><strong>Top three when supported</strong><b>${r.top3} / ${p.supported}</b><p>The model adjusts for shared picks, open roles, recency, game depth, prior team use and league frequency. The simpler version without context placed the actual pick in its top three ${p.ranking['context-free-s4'].top3} times.</p></div></div>
  <h4>Mean reciprocal rank · within the menu</h4>
  ${Object.entries({'conditional-s4':'With context','context-free-s4':'Without context','club-use':'Team picks','league-s4':'League fourth picks','recent-league-s4':'Recent fourth picks'}).map(([k,v])=>`<div class="facts"><div>${v}<b>${p.ranking[k].withinMrr.toFixed(3)}</b></div></div>`).join('')}
  <p>One for first, half for second, a third for third and so on. Higher is better. The differences from all three simple baselines include zero in their 95% paired intervals. The protocol and errors are in docs/REPLIES.md.</p>`
}

// Two intentionally different games. In the committed game the opponent can
// sometimes see the plan, in the waiting game it does not exist until S4.
export function beliefPlot(R, weight, leak){
  const win=(row,x)=>row.details[0].score*x+row.details[1].score*(1-x)
  const worst=x=>Math.min(...R.responses.map(r=>win(r,x)))
  const concealed=worst(weight)
  const shown=weight*R.plans[0].floor+(1-weight)*R.plans[1].floor
  const score=(1-leak)*concealed+leak*shown
  const best=R.responses.filter(r=>Math.abs(win(r,weight)-concealed)<1e-7)
  const X=x=>35+x*464,Y=y=>208-y*37
  const point=[X(weight),Y(concealed)]
  const outcome=R.plans.map((p,i)=>R.responses.find(r=>r.details[i].score===p.floor).name)
  return `<div class="readOut"><span>Best denial if hidden</span><strong>${best.map(r=>r.name).join(' · ')}</strong></div>
  <svg class="envelope" viewBox="0 0 525 244" role="img" aria-label="The lowest expected check count against any fourth pick at each assumed river frequency.">
  <g stroke="#364147" stroke-width="1">${[0,1,2,3,4,5].map(y=>`<path d="M35 ${Y(y)} H499"/>`).join('')}</g>
  <g fill="#aebebe" font-family="Plex, monospace" font-size="11">
   ${[0,1,2,3,4,5].map(y=>`<text x="12" y="${Y(y)+4}">${y}</text>`).join('')}
   <text x="35" y="231">Always B</text><text x="260" y="231" text-anchor="middle">50 / 50</text><text x="499" y="231" text-anchor="end">Always A</text>
  </g>
  ${R.responses.map(r=>`<path d="M35 ${Y(win(r,0))} L499 ${Y(win(r,1))}" stroke="${best.includes(r)?'#cfe6e6':'#546164'}" opacity="${best.includes(r)?1:.6}" fill="none"/>`).join('')}
  <path d="M35 ${Y(R.floor)}H499" stroke="var(--river)" stroke-width="2" stroke-dasharray="3 5"/>
  <path d="M${Array.from({length:201},(_,i)=>X(i/200)+','+Y(worst(i/200))).join(' L')}" fill="none" stroke="var(--accent)" stroke-width="3.5"/>
  <path d="M${point} V208" stroke="var(--ink)" stroke-dasharray="3 4"/>
  <circle cx="${point[0]}" cy="${point[1]}" r="6" fill="var(--accent)" stroke="#142125" stroke-width="2"/>
  </svg><div class="readKey"><span>Minimum if hidden</span><span>Wait for S4</span></div>
  <div class="readMini"><div>Private mix<strong>${concealed.toFixed(2)}</strong></div><div>With leaks<strong>${score.toFixed(2)}</strong></div><div>Wait for S4<strong>${R.floor.toFixed(2)}</strong></div></div>
  <p>With a perfect read, the opponent can choose ${outcome[0]} against A or ${outcome[1]} against B. Revealing the plan in ${Math.round(leak*100)}% of trials costs ${(concealed-score).toFixed(2)} checks on average. All other trials use the shared opening.</p>`
}
export function beliefPanel({D,R,button}){
  return `<div class="eyebrow">Thought experiment · given the same public opening</div>
  <h3>What if they read you?</h3>
  <p>Commit to A or B in private. ${D.scouts.S.team} knows the mix and chooses a fourth pick to minimize your checks. Each thin line is one legal reply. Change the mix to see their best answer.</p>
  <div class="readKnobs"><label>A · River frequency <output id="shareRead">50%</output><input type="range" id="share" min="0" max="100" step="1" value="50"></label>
    <label>Chance the plan leaks <output id="leakRead">0%</output><input type="range" id="leak" min="0" max="100" step="1" value="0"></label></div>
    <div id="beliefPlot">${beliefPlot(R,.5,0)}</div>
    ${button('useMix','Try best hidden mix · '+Math.round(100*R.mixed.river)+'% A','primary')}
    <p>Best hidden guarantee for these two pairs · ${R.mixed.value.toFixed(2)} / 5. If you wait instead, you can choose after the opponent acts and keep at least ${R.floor} / 5. Every score includes their worst final pick. Frequencies and leakage are hypothetical. The archive contains no private reads.</p>`
}
