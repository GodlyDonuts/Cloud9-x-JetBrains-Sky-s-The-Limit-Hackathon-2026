// Post-game inspection is opt-in. These summaries are never sent to the solver.
let report
const frac=x=>x.count+' of '+x.total
async function read(name){
  const response=await fetch(name+'.json')
  if(!response.ok)throw Error('Could not open the local review data')
  return response.json()
}

function poolTest(ctx,review){
  const percent=x=>(100*x).toFixed(1)+'%'
  const row=([id,study])=>{
    const {summary:s,primary}=study
    const a=s.methods.role_availability,b=s.methods.domestic_meta
    const band=primary.intervals.added_pairs_fraction
    return `<div class="bkTrial">
      <strong>${id==='main'?'LCS · LCK · LEC · LPL':'LCP · CBLOL'}　 /　${s.roster_evaluable} eligible seats</strong>
      <p>Two prior picks covered ${s.methods.baseline.covered} finishes. Allow every one-off and coverage reaches ${s.methods.full.covered}.</p>
      <p>Three role reviews recovered ${a.rescues} of ${s.full_rescues} recoverable finishes and added ${percent(a.added_pairs_fraction)} of the extra pairs (95% series interval ${percent(band.lower95)} to ${percent(band.upper95)}). Three popular domestic picks recovered ${b.rescues} with ${percent(b.added_pairs_fraction)} of the extra pairs.</p>
    </div>`
  }
  return `<details class="replayMethods"><summary>Can three quick reviews replace a wider pool?</summary>
    <p>We tested whether a shortlist could recover half the missing finishes for at most a quarter of the extra pairs. Select up to three one-offs that fill the scarcest open roles. Give each automatic approval and check the last two picks later. The shortlist exceeded the cost limit twice.</p>
    ${['main','external'].map(id=>row([id,review.cohorts[id]])).join('')}
    <p>2026 ChainCC data. Whole series held back. The first cohort starts in September, the second in June. Reconstructed draft order can differ from official order. One first-phase partition differed across the 210 earlier LCS games checked.</p>
    <p>Reproduce with REVIEW_PROTOCOL.md and REVIEW_BUDGET.md. Keep approvals manual.</p>
  </details>`
}

function detail(ctx,r){
  const {date,button,esc}=ctx,o=r.observed
  function reason(g){
    if(g.allowed)return 'In pool'
    if(g.excluded.length)return g.excluded.map(x=>esc(x.champion)+' · '+x.teamPicks+' team '+(x.teamPicks===1?'pick':'picks')+(x.roles.length?'':', no role start')).join(' / ')
    return 'Cannot assign all five roles'
  }
  const result=r.status==='book'?r.bookSize+' prepared finishes':r.status==='abstained'?'Pool gap':'No guarantee'
  const standing=r.status==='book'?r.wide.status!=='tested'?'The wider pool exceeded the search limit.':r.wide.originalBook?'This set still holds with one-offs and the right bans.':'The same set fails against the full one-start pool.':''
  return `<div class="bkTrial auditSample" id="auditSample">
    <div class="eyebrow">${date(r.date)} · G${r.game} · ${result}</div>
    <h3>Cloud9 <em>vs</em> ${esc(r.opponent)}</h3>
    <div class="auditLine"><span>Observed • ${esc(r.opponent)}</span><strong>${esc(o.fourth)} + ${esc(o.last)}</strong><small>${reason(o.opponentPairGate)}</small></div>
    <div class="auditLine"><span>Observed • Cloud9</span><strong>${esc(o.cloud9Pair.join(' + '))}</strong><small>${reason(o.cloud9PairGate)}</small></div>
    <p>${r.status==='book'?`${o.tree.respondingCards} of ${r.bookSize} rehearsed finishes covered ${esc(o.fourth)} after the four historical bans. ${standing}`:esc(r.reason||'The search abstained.')}</p>
    ${r.status==='book'?button('bkFault','Test one-off approvals','',r.id+'|'):''}
    ${button('bkLoad','Open the recorded draft with default settings '+ctx.icon('arrow',15),'textlink',r.id)}
  </div>`
}

export async function auditPanel(ctx,requested){
  if(!report)report=await Promise.all(['book-audit','review-budget'].map(read))
  const [{summary:s,cases},review]=report
  const r=cases.find(x=>x.id===requested)||cases.find(x=>x.id===ctx.D.id)||cases[0]
  const cell=g=>{
    const status=g.status==='book'?g.bookSize+' finishes':g.status==='abstained'?'Outside pools':'No guarantee'
    return `<button class="${g.status}" data-do="bkAudit" data-val="${g.id}" aria-pressed="${r.id===g.id}" aria-label="${ctx.date(g.date)} vs ${ctx.esc(g.opponent)}, game ${g.game}, ${status}" title="${ctx.esc(g.opponent)} G${g.game} · ${ctx.date(g.date)}">${g.bookSize||(g.status==='abstained'?'·':'×')}</button>`
  }
  const labels=[['All games',s.cases],['Pool gaps',s.abstained],['No guarantee',s.noGuarantee],['Books',s.offeredBook.count]]
  return `<div class="bkStudy"><div class="eyebrow">Retrospective · All first-selection games · Defaults</div>
    <h3>How often could we use this?</h3>
    <div class="auditCounts">${labels.map(([key,n])=>`<div>${n}<small>${key}</small></div>`).join('')}</div>
    <p>Waiting for their fourth pick protected the target in ${frac(s.controls.react)} solvable openings. Committing to a pair after bans protected it in ${frac(s.controls.fixed)}. In ${s.beatBothSingleTactics.count}, neither map plan could do it alone.</p>
    <p>Our opponent pool covered the real last two picks in <strong>${frac(s.observed.opponentPair)}</strong> games. Allowing one-offs raised that to ${frac(s.observed.widerOpponentPair)}. Only ${frac(s.wide.originalSurvives)} tested books survived the wider pool. A proof applies only to its pool.</p>
    <h4>Pick a game to check the actual finish</h4>
    <div class="auditKeys">·　Pool gap　　 ×　No guarantee　　 3–5　Book size</div>
    <div class="auditGames">${cases.map(cell).join('')}</div>${detail(ctx,r)}
    ${poolTest(ctx,review)}
    <p>Earlier series only. Two prior team picks and one role start per player, three checks required. This audit ignores session edits. LoL-Draft and ChainCC. See BOOK_AUDIT.md for denominators and limitations.</p>
  </div>`
}
