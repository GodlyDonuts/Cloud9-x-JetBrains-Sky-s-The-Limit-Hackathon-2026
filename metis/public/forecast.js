import {studies} from './riot/studies.js'
import {link} from './proof.js'
// No result or later pick is sent to this view until the user opens the evaluation.
const list=xs=>xs.join(' · ')
const shortRole=name=>({sup:'support',jng:'jungle'})[name]||name
const day=value=>Date.parse(value.slice(0,10)+'T00:00:00Z')/86400000
const moment=value=>new Date(day(value)*86400000).toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'})
const outcomes={hit:'Picked',false_alarm:'False alarm',unresolved:'Unresolved',miss:'Missed'}
const count=(n,label)=>n+' '+label+(n===1?'':'s')
const patch=v=>v.startsWith('16.')?'26.'+v.slice(3):v

function timePlot(x,y,cutoff){
  const first='2026-01-01',end='2026-11-01'
  const scale=v=>26+735*(day(v)-day(first))/(day(end)-day(first))
  const start=scale(cutoff),empty=scale(end)-start
  const last=x.own_last_date,shown=last?scale(last):null
  const recent=start-56*735/(day(end)-day(first))
  const weekly=Array.from({length:44},(_,i)=>`<path d="M${26+735*i*7/(day(end)-day(first))} 117v6" stroke="#51605F"/>`).join('')
  const month=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct'].map((s,i)=>{
    const h=scale('2026-'+String(i+1).padStart(2,'0')+'-01')
    return `<path d="M${h} 117v11" stroke="#6A7577"/><text x="${h}" y="146">${s}</text>`
  }).join('')
  return `<svg viewBox="0 0 790 160" class="seasonPlot" role="img" aria-label="${last?'Last player use '+last+'. ':''}Foreign evidence window of 56 days before ${cutoff}. ${y?y.pick_maps+' later picks.':'Later picks hidden.'}">
    <defs><pattern id="blinds" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(40)"><path d="M0 0v7" stroke="#29363a" stroke-width="2"/></pattern></defs>
    <rect x="${recent}" y="25" width="${start-recent}" height="90" fill="#20383d"/>
    <text x="${recent+9}" y="46" class="windowLabel">56 DAYS</text>
    <rect x="${start}" y="25" width="${empty}" height="90" fill="${y?'#203227':'url(#blinds)'}"/>
    <path d="M26 88H761" stroke="#587073"/><path d="M${start} 16V118" stroke="#c1efba" stroke-dasharray="3 3"/>
    ${last?`<path d="M${shown} 80V24" stroke="#76def2"/><circle cx="${shown}" cy="88" r="6" fill="#76def2"/>
      <text x="${shown}" y="18" class="playerDate" text-anchor="${shown<250?'start':'end'}">${moment(last)}</text>`:''}
    ${y?`<text x="${start+12}" y="47" class="futureLabel">${count(y.pick_maps,'PICK')}</text>${y.examples.map(m=>`<circle cx="${scale(m.date)}" cy="88" r="5" stroke="#192522" fill="#c1efba"/>`).join('')}`:
     `<text x="${start+empty/2}" text-anchor="middle" y="65">SEALED</text>`}
    ${weekly}${month}</svg>`
}

function abroad(x){
  const limit=Math.max(...Object.values(x.regional_leagues),x.local_organizations,1)
  return `<div class="signals">${['LCK','LPL','LEC','LCS'].map(l=>{
    const n=l==='LCS'?x.local_organizations:x.regional_leagues[l]||0
    return `<div class="${l==='LCS'?'domestic':''}"><span>${l}</span><span style="--n:${limit}">${Array.from({length:limit},(_,j)=>`<i class="${j<n?'solid':''}"></i>`).join('')}</span><b>${n}</b></div>`
  }).join('')}</div>`
}

function resultSummary(x,base,button,replication){
  const p=x.primary.methods,regional=p.regional_player
  const one=x.sensitivity.game_one.methods,scope=x.holdout_coverage.LCS
  const rows=[['Player + regional','regional_player'],['Domestic priority','domestic_priority'],['Last one-off','one_off_recency']]
  const h=x.headline_cases
  return `<section class="scoutAudit"><div class="eyebrow">Historical replay · ${scope.valid_games} games / ${scope.valid_series} series</div>
  <div class="roomtop"><div><h2>${regional.hit} of ${regional.queued} calls appeared.</h2>
  <p>The two registered baselines each found ${p.domestic_priority.hit} at the same budget. ${regional.repeat_hits} regional calls appeared in multiple series. ${regional.miss} of ${x.primary.positive_candidates} observed candidates were missed. All later games were on ${Object.keys(x.holdout_audit.patch_games).map(patch).join(', ')}.</p></div>
  ${button('reserveMethods','Methods & exclusions ↗')}</div>
  <div class="tablewrap"><table><thead><tr><th>Queue</th><th>Hits</th><th>False alarms</th><th>Unresolved</th><th>Misses</th><th>Game 1 hits</th></tr></thead>
    <tbody>${rows.map(([label,k])=>`<tr><td>${label}</td><td>${p[k].hit} / ${p[k].queued}</td><td>${p[k].false_alarm}</td><td>${p[k].queued_unresolved}</td><td>${p[k].miss}</td><td>${one[k].hit}</td></tr>`).join('')}</tbody></table></div>
  <div class="studygrid"><div><h3>Test the simpler rule.</h3><p>Every regional call was a one-off. Restrict domestic ranking to one-offs too and it finds ${base.matched}. That comparison was added after the reveal. A uniform draw of four one-offs per team averages ${base.expected.toFixed(2)} hits.</p>
  ${button('reserveControl','Compare all eight teams →','textlink')}</div>
  <div><h3>One place outside the queue.</h3><p>${h.miss.team}’s ${h.miss.before.player} on ${h.miss.before.champion} ${shortRole(h.miss.before.role)} ranked ${h.miss.regional_rank}. The player used it in ${h.miss.reveal.pick_series} of ${h.miss.reveal.opportunity_series} eligible series. ${x.outside_prior_universe.length} other recorded use fell outside the candidate universe.</p>
  ${button('openFailure','Inspect a false alarm →','textlink')}</div></div>
  ${transport(replication)}</section>`
}

export function forecastRoom(ctx,study){
  const {button,choices,icon}=ctx
  const {slate:a,team,index,results,control}=study
  if(!a)return '<p class="load">Opening the prior scouting queue…</p>'
  const card=a.cards.find(t=>t.team===team)
  const x=card.queue[index], y=results?.scout_cards.find(t=>t.team===team).queue[index].reveal
  const check=x.prior.at(-1)
  const history=check?`${check.player} played ${x.champion} ${x.lane.toLowerCase()} against ${check.vs} on ${moment(check.at)}, Game ${check.game}.`:'No earlier player start in the matched draft archive.'
  const close=check?.seat==='F'&&check.order.slice(3).includes(x.champion)?check.order.slice(3):null
  const gap=x.own_last_date?Math.round(day(a.cutoff)-day(x.own_last_date)):null
  const n=results?.primary.teams.find(t=>t.team===team)
  return `<div class="mast forecastMast">
    <div><div class="eyebrow"><span class="dot"></span>Historical test　/　1 Sep 2026　/　LCS</div><h1>Four picks to <em>review.</em></h1></div>
    <div class="row"><a class="rtPortal" href="#returns">Worlds · Read the bans ${icon('arrow',15)}</a><label>Scout team<select id="scoutTeam">${choices(a.cards.map(t=>t.team),team)}</select></label>
    ${button('reserveMethods','Study design '+icon('book',15))}</div></div>
   <section class="board scoutBoard"><aside class="nominees"><div class="eyebrow">${team} · Frozen list</div>
    <p>One earlier team pick each. Check the player’s history before adding a reply.</p>
    ${card.queue.map((c,i)=>{
      const actual=results?.scout_cards.find(t=>t.team===team).queue[i].reveal
      return button('nominee',`<span>0${i+1}</span><span><b>${c.champion}</b><small>${c.handle} · ${c.lane}</small></span>${actual?`<em class="${actual.status}">${outcomes[actual.status]}</em>`:icon('arrow',17)}`,'plain nominee '+(i===index?'here':''),i)
    }).join('')}
    <div class="stamp"><span>${n?n.hits.regional_player+' hits · '+n.series+' later series':'Forecast fingerprint'}</span>${button('reserveMethods',a.digest.slice(0,14)+'…','textlink')}</div>
   </aside>
   <div class="studyPlate"><img alt="" width="308" height="560" src="riot/${studies[x.champion]}"></div>
   <div class="signal">
    <div class="eyebrow">0${index+1} / 04　·　${x.handle}　/　${x.lane}</div>
    <div class="signalHead"><h2>${x.champion}</h2>${gap!=null?`<p><b>${gap} days</b> <span>since last LCS start</span></p>`:''}</div>
    ${timePlot(x,y,a.cutoff)}
    <div class="signalEvidence"><div><h3>Earlier draft · ${x.player_role_games} start${x.player_role_games===1?'':'s'}</h3><p>${history}</p>
      ${close?`<small>Previous closing pair</small><strong>${close.join(' + ')}</strong>`:check?`<small>Earlier teammates</small><strong>${list(check.order.filter(c=>c!==x.champion))}</strong>`:''}
      ${button('reserveSources','Check the draft →','textlink')}</div>
      <div><h3>Same role · Last 56 days</h3>${abroad(x)}
      <p>${x.regional_organizations} teams outside LCS. ${x.regional_organizations_on_prior_patches} played it on ${team}’s last two patches.</p></div></div>
    </div></section>
    <div class="forecastDecision"><div><div class="eyebrow">${y?'Observed · September & October':'Pre-cutoff recommendation'}</div>
      <h3>${y?y.status==='unresolved'?'Too few eligible series.':y.pick_series+' / '+y.opportunity_series+' eligible series.':'Put '+x.handle+'’s '+x.champion+' on watch.'}</h3>
      <p>${y?y.examples.map(m=>moment(m.date)+' vs '+m.opponent+' · G'+m.game).join('　 /　 ')||(y.opportunity_series?'No pick in '+y.opportunity_series+' eligible series.':'No eligible series.'):
        'The forecast covers the player, champion and role only. The partner and draft turn remain open.'}</p></div>
      <div class="row">${button('scoutGames','Test in draft '+icon('arrow',16))}${button('openReserve',y?'Close the reveal':'Reveal later picks',y?'':'primary')}</div></div>
    ${results?`<div class="filmInvite"><div><div class="eyebrow">After the test · 27 Sep · C9 vs Team Liquid</div><h3>Camille showed up. What did she do?</h3><p>Pause two plays from Game 2. Make a call, see what followed and turn the alternative into a practice block.</p></div>${button('film','Open film room '+icon('arrow',16),'primary')}</div>`:''}
    ${results?resultSummary(results,control,button,study.replication):`<p class="recordNote">Prior evidence only. The rule ranked ${a.registered.toLocaleString('en-US')} candidates. The forecast list was fixed before scoring later picks in this retrospective study.</p>`}`
}

export function reserveSources(study){
  const x=study.slate.cards.find(t=>t.team===study.team).queue[study.index]
  const y=study.results?.scout_cards.find(t=>t.team===study.team).queue[study.index].reveal
  return `<div class="eyebrow">Observed before 1 September</div><h3>${x.handle} on ${x.champion}</h3>
    <p>${count(x.team_games,'team start')}. ${x.player_role_games} for this player in role. The draft model normally requires at least two team picks and one player start.</p>
    ${x.prior.map(g=>`<h4>${g.at.slice(0,10)} vs ${g.vs} · G${g.game}</h4><p>${g.order.join(' → ')}<br>${g.seat==='F'?'First':'Second'} selection · Patch ${g.patch} · ${g.reference}</p>`).join('')}
    ${x.prior.some(g=>g.reference==='LOLTMNT03_351308')?`<p>In the ${link('https://gol.gg/game/stats/74855/page-fullstats/','February lineup')}, Morgan took Camille top and Quid took Galio mid. ${link('https://gol.gg/game/stats/74855/page-game/','Liquid lost')}. The ranking ignores game outcomes.</p>`:''}
    <h4>Foreign evidence · ${x.regional_series} series</h4><p>Recent examples at the same role, one per team.</p>
    ${x.regional_examples.map(e=>`<p>${e.date} · ${e.league} · ${e.team} · ${patch(e.patch)}</p>`).join('')}
    ${y?`<h4>Later opportunity audit</h4><p>Eligible in ${y.opportunity_maps} maps, ${y.opportunity_series} series. ${y.same_patch_opportunity_series} series share a patch with foreign observations. Excluded maps · ${Object.entries(y.excluded_maps).map(([k,v])=>k.replaceAll('_',' ')+' '+v).join(', ')||'none'}.</p>`:''}
    <p class="note">ChainCC 2026 exports · <a href="https://chaincc.lol/free/data" target="_blank" rel="noreferrer">CC BY 4.0 ↗</a>. Draft order from the matched LoL-Draft archive. The exact teammate pairing is historical context, outside the frozen target.</p>`
}

export function reserveMethods(study){
  const x=study.slate
  return `<div class="eyebrow">Protocol · 1 Sep 2026 UTC</div><h3>One review queue per team.</h3>
   <p>The regular pool requires two previous club picks and one recorded start for this player in role. Freeze the last observed lineup and rank ${x.registered.toLocaleString('en-US')} player–champion combinations outside the pool. Take the top four per organization.</p>
   <h4>Ranking rule</h4>
   <p>Prefer at least two recent LCK, LPL or LEC teams in the same role. Then prefer a prior start for the player, foreign use on the team’s last two patches, wider foreign use and domestic priority. Recent means 56 days.</p>
   <h4>What counts?</h4>
   <p>One later pick by that player for that club in role counts once. Exclude games where the player changed, the champion was banned or an earlier game locked it. An opponent taking it in the current game can still count as an opportunity. Zero picks with two or more eligible series is a false alarm. With fewer it stays unresolved.</p>
   <h4>Pass rule</h4><p>Require at least two more hits than each baseline, lead both on at least two teams and never trail either when dropping one team. This could support a manual review queue. It cannot establish strategic value, transfer between regions or a team’s private intent.</p>
   ${study.results?`<p>${study.results.promotion.promoted?'Passed':'Missed'} the all-games rule. The game-one comparison alone would fail it. A single retrospective cutoff on one later patch needs replication. The league-wide number of later games was known before the freeze.</p>`:''}
   <h4>Reproduce</h4><p>The protocol and forecast digest were recorded in separate local Git commits before scoring. The December snapshot can include backfills. There was no external timestamp. The reveal is an interaction over a published study.</p>
   <code class="digest">${x.digest}</code><p>See docs/RESERVE_PROTOCOL.md, RESERVE_LOCK.md and RESERVE_FORECAST.md. The scouting study uses the linked ChainCC tables with 213 earlier LCS games. The draft lab has 210 dual-source games.</p>
   <p>Adapted from <a href="https://chaincc.lol/free/data" target="_blank" rel="noreferrer">ChainCC League of Legends esports match dataset</a>, 17 Dec 2026, CC BY 4.0.</p>`
}
export function reserveComparison(study){
  const x=study.results,p=x.primary,c=study.control
  return `<div class="eyebrow">All teams · hits in four checks</div><h3>Where did it fail?</h3>
  <div class="tablewrap"><table><thead><tr><th>Team</th><th>Regional</th><th>Local</th><th>Recency</th><th>Local*</th></tr></thead>
  <tbody>${p.teams.map(t=>`<tr><td>${t.team}</td><td>${t.hits.regional_player}</td><td>${t.hits.domestic_priority}</td><td>${t.hits.one_off_recency}</td><td>${c.teams.find(v=>v.team===t.team).domestic}</td></tr>`).join('')}</tbody></table></div>
  <p>* Domestic priority restricted to one-offs after the reveal. The three preregistered queues rank the full universe. LYON and FlyQuest illustrate how uneven the result is.</p>
  <h4>If a coach chose at random</h4>
  <div class="nullBars" role="img" aria-label="Distribution of hits from random four-pick queues within team one-offs">${c.probabilities.slice(0,18).map((n,i)=>`<div class="${i===c.regional?'actual':''}"><i style="height:${n*100/Math.max(...c.probabilities)}%"></i><span>${i}</span></div>`).join('')}</div>
  <p>Choose four one-offs uniformly without replacement per club. The exact average is ${c.expected.toFixed(2)} later hits. ${(100*c.tail).toFixed(2)}% of possible queues meet or exceed ${c.regional}. The chart shows 0–17 hits. The tail count includes every possibility.</p>
  <p>These fixed outcomes describe the published sample. This post-reveal comparison gives no probability of success on a new patch. Dropping any one team preserves a lead of ${x.promotion.leave_one_team_out_difference.domestic_priority.join('–')} over the original domestic baseline. Only ${p.methods.regional_player.distinct_hit_series} series contained any regional hit.</p>`
}

export function scoutGames({M,button},study){
  const games=M.playoffs.filter(g=>study.team==='Cloud9'||g.opponent===study.team)
  const x=study.slate.cards.find(t=>t.team===study.team).queue[study.index]
  return `<div class="eyebrow">Frozen 1 September · ${study.team}</div>
    <h3>Watch ${x.handle}’s ${x.champion}.</h3>
    <p>${games.length?'Open an observed Cloud9 draft through turn 16. Earlier picks in that series carry over. Player history stays frozen at the forecast cutoff. The last four picks stay hidden in the draft until you reveal them.':'No later Cloud9 meeting in the replay track. Use a fresh draft with this opponent.'}</p>
    ${button('scoutGame','Start a fresh series','',-1)}
    <div class="caseList">${games.map(g=>button('scoutGame',`<span>${moment(g.at)}</span><strong>vs ${g.opponent}</strong><span>G${g.game} · C9 ${g.first==='Cloud9'?'first':'second'}</span>`,'',g.id)).join('')}</div>
    <p>These are later games selected by matchup. The forecast did not predict an exact series, turn or teammate.</p>`
}

export function approvalBanner(ctx,watch,showingRoles=false){
  const {D,button,R}=ctx,suggestions=D.approvals||[]
  const hint=suggestions.length&&!showingRoles?`<div class="watchBanner"><div><div class="eyebrow">${D.historical?'Observed picks':'Hypothetical picks'} · Inferred roles</div>
    <h3>The opening exceeds the player record.</h3>
    <p>${suggestions.map(x=>x.player||D.scouts[x.seat].team).map((n,i)=>n+' on '+suggestions[i].champion+' '+suggestions[i].role.toLowerCase()).join(' · ')}.</p>
    <p>Allow these roles only for champions already shown. Keep ties open. No final lineup is used.</p></div>
    ${button('acknowledge','Allow visible roles','primary')}</div>`:''
  if(!watch||(!D.holdout&&!D.prospective)||D.before!=='2026-09-01')return hint
  const seat=watch.team==='Cloud9'?'F':'S'
  const {pick:x}=watch
  const team=D.scouts[seat]
  if(team.team!==watch.team || team.lineup[x.lane]?.toLowerCase()!==x.player)return hint
  const shown=[...D.locked,...D.games.at(-1)].includes(x.champion)
  const live=D.pools[seat][x.lane].includes(x.champion)
  const prior=x.prior.at(-1)
  const priorPair=prior?.seat==='F'&&prior.order.slice(3).includes(x.champion)?prior.order.slice(3):null
  const pair=priorPair&&seat==='S'?D.defense?.replies.find(r=>r.pair.every(c=>priorPair.includes(c))):null
  const s4=seat==='S'&&R?.responses?.find(r=>r.name===x.champion)
  const count=seat==='S'&&D.defense?D.defense.replies.filter(r=>r.pair.includes(x.champion)).length:null
  return hint+`<div class="watchBanner"><div><div class="eyebrow">Frozen review · ${team.team}　/　0${watch.index+1}</div>
    <h3>${x.handle} · ${x.champion} ${x.lane.toLowerCase()}</h3>
    <p>${shown?'Already committed, banned or locked.':live?'Allowed as a hypothesis.':'Outside the current role pool.'} ${priorPair?'Prior close · '+priorPair.join(' + ')+'. ':''}${count!=null&&D.defense.selected?count+' compatible pairs with '+x.champion+' after '+D.defense.selected+'.':''}</p>
    </div><div class="row">${!shown?button('approveWatch',live?'Remove approval':'Include '+x.champion,live?'':'primary',seat):''}
    ${pair?button('defensePair','Test '+priorPair.join(' + ')+' →','primary',pair.pair.join('|')):s4?button('choose','Test their fourth pick','primary',x.champion):''}
    ${button('forecast','Scout report ↗','textlink')}</div></div>`
}

function transport(test) {
  const keys=[['Regional + player','regional_player'],['Domestic priority','domestic_priority'],['Last one-off','one_off_recency'],['Domestic one-offs','domestic_one_off'],['Foreign only','foreign_only']]
  const m=test.pooled.methods,ours=m.regional_player
  const t=test.transport
  return `<article class="transport"><div class="eyebrow">Replication · Korea + China · 2025</div>
   <h3>${t.passed?'The rule passed a second test.':'The lead did not repeat.'}</h3>
   <p>Four 45-day windows across ${test.pooled.valid_series} series. The same ranking found ${ours.hit} later uses in ${ours.queued} checks. Foreign evidence alone found ${m.foreign_only.hit} and domestic priority found ${m.domestic_priority.hit}. The combined rule beat every alternative in ${t.strict_period_wins.length} windows. Keep the LCS result specific to its setting.</p>
   <details><summary>Inspect the four windows and the roster test</summary>
   <div class="tablewrap"><table><thead><tr><th>Later hits</th>${test.periods.map(p=>`<th>${moment(p.cutoff)}</th>`).join('')}<th>All</th><th>G1</th><th>Same five</th></tr></thead>
   <tbody>${keys.map(([label,k])=>`<tr><td>${label}</td>${test.periods.map(p=>`<td>${p.methods[k].hit} / ${p.methods[k].queued}</td>`).join('')}<td>${m[k].hit}</td><td>${test.sensitivity.game_one[k]}</td><td>${test.sensitivity.exact_lineup[k]}</td></tr>`).join('')}</tbody></table></div>
   <p>Freeze each queue before scoring. Keep the picks fixed when checking only game one or only games with the exact same five. ${ours.false_alarm} false alarms, ${ours.queued_unresolved} unresolved and ${ours.miss} missed. Dropping a date moves the lead over domestic priority from ${t.leave_one_date_out_difference.domestic_priority.join(' to ')}.</p>
   <p>Require two additional hits over each comparator, a lead in each league, three outright wins across four windows and no losses after dropping a date or team. Earlier research had used foreign evidence from this 2025 snapshot. See docs/REPLICATION.md for the protocol, digest and exclusions.</p>
   </details></article>`
}
