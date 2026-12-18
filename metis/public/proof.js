// References are keyed by the public archive time and game. Only insert link
// markup on request. No auto-loading media and no video frames in the build.
const sources={
 '2026-04-12 23:30':{g:3,id:'z4pSsn9s5V8',series:true,log:76152,note:'11:29 · Blaber takes dragon. Check who could leave lane before the take.'},
 '2026-05-10 22:54':{g:1,id:'DansOLNyyMA',series:true,log:77747,note:'11:47 · Josedeodo takes Ocean Drake. By 12:03, three Liquid players are dead. Check the exit.'},
 '2026-05-23 21:50':{g:3,id:'TsVtvUHDtZg',log:78678,note:'11:28 · APA takes Cloud Drake. Vulcan dies seven seconds later. Check where Twisted Fate was.'},
 '2026-06-06 21:56':{g:3,id:'Onr7deBw-jQ',log:79159,note:'11:05 · Josedeodo takes dragon. Check whether K’Sante could join.'},
 '2026-06-13 21:59':{g:3,id:'SO-B2H9Pko4'},
 '2026-08-30 23:43':{g:3,id:'8EGlVB9HA6s'},
 '2026-09-27 21:01':{g:2,id:'T_xCmDG0huA',log:83244,offset:197}
}
export const link=(url,label)=>`<a href="${url}" target="_blank" rel="noreferrer">${label} ↗</a>`
export const video=(id,offset=0)=>`https://www.youtube.com/watch?v=${id}${offset?'&amp;t='+offset+'s':''}`
export function videoLink(g){
  const x=sources[g?.at]
  if(!x||g.game!==x.g)return ''
  return `<div class="recordLink">${x.note?`<span>Game clock · ${x.note}</span>`:''}<div>${link(video(x.id,x.offset),x.series?'Series VOD · G'+x.g:x.offset?'Draft at 3:17':'Game '+x.g+' VOD')}${x.log?link('https://gol.gg/game/stats/'+x.log+'/page-timeline/','Event log'):''}</div></div>`
}
const fmt=n=>(n<0?'−':'+')+Math.abs(n).toFixed(6)
function rangePlot({interval:[lo,hi],gain,margin}){
  const a=-0.0005,b=margin*1.1
  const at=n=>(n-a)/(b-a)*100
  return `<div class="gainPlot" role="img" aria-label="Gain ${fmt(gain)}. Interval ${fmt(lo)} to ${fmt(hi)}. Target ${fmt(margin)}.">
    <div class="reference" style="left:${at(0)}%"><span>Zero</span></div>
    <div class="reference target" style="left:${at(margin)}%"><span>+${margin} target</span></div>
    <div class="gainRange" style="left:${at(lo)}%;width:${at(hi)-at(lo)}%"></div>
    <i style="left:${at(gain)}%"></i></div>`
}
export function tacticStudy({tactics:t}){
  if(!t)return '<p class="load">Reading the evaluation…</p>'
  const {sample,primary:p,observed:o,losses:l,sensitivities:s}=t
  const eligible=o.agree+o.disagree
  const status=p.interval[1]<p.margin?'Below the useful margin.':p.interval[0]>p.margin?'Clears the useful margin.':'Inconclusive.'
  return `<article class="proxyStudy">
   <div class="eyebrow">Chronological test · LCK / LPL / LEC · 2026</div>
   <h2>Can the river checks call first dragon?</h2>
   <p>Use the final ten champions. Score both sides with the same five river checks used in the lab. Compare a model using map side and prior team performance with one that also sees the score difference.</p>
   <div class="proxyPanels">
     <div><div class="eyebrow">Observed · ${sample.holdout.games} later games</div><h3>${o.disagree} counterexamples.</h3>
     <p>The side with more checks took first dragon in ${o.agree} of ${eligible} games with unequal scores. The remaining ${o.ties} games had tied scores.</p>
     <div class="fraction">${[o.agree,o.disagree,o.ties].map(v=>`<span style="flex:${v}">${v}</span>`).join('')}</div>
     <div class="fractionKey"><span>More checks</span><span>Fewer checks</span><span>Tie</span></div>
     <p>First dragon went to red in ${sample.holdout.red} games. Map side and first selection are separate choices.</p></div>
     <div><div class="eyebrow">Model · log loss gain / game</div><h3>${status}</h3>
     <p>Adding the checks saved ${fmt(p.gain)} nats per game. The preset threshold for a useful improvement was +${p.margin}.</p>
     ${rangePlot(p)}
     <p>95% interval from resampling ${sample.holdout.series} inferred series · ${p.interval.map(fmt).join(' to ')}.</p></div>
   </div>
   <h3>What to do in practice</h3>
   <p>Use the checks to assign jobs. Name the starter and the player covering a reset. Review whether both arrived on time and whether the call was a contest, trade or concession. First dragon alone cannot answer those questions.</p>
   <details><summary>Compare the models, league splits and exclusions</summary>
    <div class="tablewrap"><table><thead><tr><th>Model</th><th>Log loss ↓</th><th>Brier loss ↓</th></tr></thead>
    <tbody>${[['Even odds','coin'],['Side','side'],['Side + history','historySide'],['Side + history + checks','checksHistorySide']].map(([label,k])=>`<tr><td>${label}</td><td>${l[k].log.toFixed(6)}</td><td>${l[k].brier.toFixed(6)}</td></tr>`).join('')}</tbody></table></div>
    <p>Fit on ${sample.fit.games} games from March to June after ${sample.warmup.games} warm-up games. July through November was held out. The last candidate game was September 20. Six games failed series checks and ten more lacked a valid first-dragon flag.</p>
    <p>Gain by league · ${Object.entries(s.byLeague).map(([league,v])=>league+' '+fmt(v.gain)+' ('+v.games+')').join('　/　')}. The coefficient was ${fmt(p.coefficient)}. Grouping by league and week instead gives a 95% interval of ${s.weekBlocks.interval.map(fmt).join(' to ')}.</p>
    <p>Series are inferred from adjacent dates and opponent names. Intervals condition on the fitted models. This tests a particular linear signal. It cannot establish whether a tactic caused a take, improved game outcomes or made the draft harder to read.</p>
   </details>
   <p class="note">${link(t.attribution.url,'ChainCC')} · ${link(t.attribution.licenseUrl,t.attribution.license)} · 17 Dec 2026. Paired and filtered team records. Full protocol and reproduction in docs/TACTICS.md.</p>
  </article>`
}
