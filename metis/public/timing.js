// Measured practice records are local to the tab, keyed by actual lineups.
// Changing either lineup or the opposing response requires a fresh experiment.
const attempts = new Map()
export function protocol({D,R,reply,answer,view,fixedMemo}){
  if(fixedMemo?fixedMemo.row.mode!=='side':!R?.plans)return null
  const side=fixedMemo?.row||R.plans[1]
  const group=Object.values(side.mapping).filter(c=>c!==side.solo)
  const runner=group.find(c=>D.tags[c].includes('clear')&&D.tags[c].includes('move'))
  if(!runner)return null
  const helper=group.find(c=>c!==runner&&D.tags[c].includes('move'))
  const wave=group.find(c=>c!==runner&&D.tags[c].includes('clear'))
  if(fixedMemo){
    const opponent=side.challenge||side.released||side.worst
    return {opponent:D.scouts.S.team,side:D.side,patch:D.patch,ours:side.mapping,
      enemy:opponent.enemy,roster:D.scouts.F.lineup,fourth:opponent.pair[0],last:opponent.pair[1],
      runner,solo:side.solo,holder:side.holder||wave||runner,rotator:side.mover||helper}
  }
  const row=reply&&!reply.details[1].denied?reply:R.responses.filter(r=>!r.details[1].denied)
    .sort((a,b)=>Number(b.details[1].score>b.details[0].score)-Number(a.details[1].score>a.details[0].score)||b.count-a.count)[0]
  if(!row)return null
  const last=view===1&&answer&&reply===row?answer.last:row.details[1].last
  const enemy=row.details[1].alternatives.find(x=>x.last===last).enemy
  const trial={opponent:D.scouts.S.team,side:D.side,patch:D.patch,ours:side.mapping,enemy,roster:D.scouts.F.lineup,
    fourth:row.name,last,runner,solo:side.solo,holder:helper?runner:wave||runner,rotator:helper|| (wave?runner:null)}
  return trial
}
const key=trial=>JSON.stringify(trial)
export const readReps=trial=>attempts.get(key(trial))||[]
function validate(rep) {
  if(!Array.isArray(rep)||rep.length!==7||rep.some(v=>!Number.isFinite(v)||v<0||v>600))
    throw Error('Enter all seven timestamps in seconds from 0 to 600.')
  if(rep[3]>rep[4]||rep[4]>rep[5])throw Error('In the staggered run the wave must die before departure, then the runner arrives.')
}
export function assess(rep) {
  validate(rep)
  const [waveA,arrivalA,contactA,waveB,departureB,arrivalB,contactB]=rep
  const lead=(wave,arrival,contact)=>Math.round((contact-Math.max(wave,arrival))*1000)/1000
  return {a:lead(waveA,arrivalA,contactA),b:lead(waveB,arrivalB,contactB),
    passA:waveA<contactA&&arrivalA<=contactA,passB:waveB<contactB&&arrivalB<=contactB,
    travel:arrivalB-departureB}
}
export function addRep(trial,rep) {
  validate(rep)
  const all=readReps(trial)
  if(all.length>=100)throw Error('Save this log before starting a new block. Up to 100 pairs per matchup.')
  attempts.set(key(trial),[...all,[...rep]])
}
export function removeRep(trial,index){
  const all=readReps(trial)
  if(!Number.isInteger(index)||index<0||index>=all.length)throw Error('Unknown repetition.')
  attempts.set(key(trial),all.filter((_,i)=>i!==index))
}
export function exportLog(trial){
  return JSON.stringify({format:'metis-wave-1',trial,seconds:['splitWave','splitArrival','splitContact','soloWave','soloDeparture','soloArrival','soloContact'],pairs:readReps(trial)},null,2)
}
export function importLog(trial,data){
  if(data.format!=='metis-wave-1'||key(trial)!==key(data.trial)||!Array.isArray(data.pairs)||!data.pairs.length||data.pairs.length>100)
    throw Error('Load a timing log made for this lineup, opponent and reply.')
  data.pairs.forEach(validate)
  if(readReps(trial).length)throw Error('This matchup already has a log in this tab. Open a fresh tab to review another file.')
  attempts.set(key(trial),data.pairs.map(x=>[...x]))
}
const margin=v=>(v>0?'+':'')+v.toFixed(1)+'s'
export function verdict(trial) {
  const records=readReps(trial).map(assess)
  const n=records.length,failed=records.filter(x=>x.passA&&!x.passB).length
  if(!n)return 'No practice timings recorded for this matchup.'
  const count=records.filter(x=>x.passB).length
  const both=records.filter(x=>x.passA&&x.passB).length
  return `Staggered on time in ${count} of ${n} paired trials. Both on time in ${both}. ${failed?failed+' clean split run'+(failed>1?'s':'')+' failed under staggered timing. Keep separate jobs here.':count<n?'Both missed at least once. Check the setup before changing the draft.':'No staggered miss recorded. Repeat under pressure before approving.'}`
}
export function drillSetup(t){
  return `Against ${t.fourth} and ${t.last}, keep ${t.solo} top. First, ${t.holder} clears while ${t.rotator||'a second teammate'} rotates. Reset. This time ${t.runner} clears mid, then rotates alone.`
}
export function wavePanel(ctx,button){
  const t=protocol(ctx)
  if(!t)return '<p>No one in this four has both clear and movement credit. Review the player jobs first.</p>'
  const rows=readReps(t)
  const field=(id,label)=>`<label>${label}<input type="number" required id="time${id}" min="0" max="600" step="0.1" inputmode="decimal" autocomplete="off"></label>`
  return `<div class="eyebrow">Private · paired timing test · ${t.opponent}</div>
  <h3>Can ${t.runner} do both?</h3>
  <p>${drillSetup(t)} Keep champions, levels, wave, side and starting positions the same. Alternate which run goes first. Start each clock at the same cue.</p>
  <div class="repHint">${verdict(t)}</div>
  ${rows.length?`<div class="trials">
  <div class="trial"><span>Rep</span><span>Split</span><span>Staggered</span><span>Travel</span><span></span></div>
  ${rows.map((rep,i)=>{const x=assess(rep);return `<div class="trial">
  <span>${i+1}</span><span class="${x.passA?'pass':'miss'}">${x.passA?'On time':'Miss'} ${margin(x.a)}</span><span class="${x.passB?'pass':'miss'}">${x.passB?'On time':'Miss'} ${margin(x.b)}</span><span>${x.travel.toFixed(1)}s</span>${button('removeRep','Remove','plain',i)}
  </div>`}).join('')}</div>
  <p>Margin is first enemy commitment minus the later of wave death and arrival. Positive is early. Travel is departure to arrival in the staggered run.</p>`:''}
  <h4>Enter elapsed seconds from scrim footage</h4>
  <div class="trialFields"><b>Two players</b>${field(0,'Wave dead')}<span></span>${field(1,'Arrival')}${field(2,'Enemy commit')}</div>
  <div class="trialFields"><b>One player</b>${field(3,'Wave dead')}${field(4,'Departure')}${field(5,'Arrival')}${field(6,'Enemy commit')}</div>
  <p class="mininote">Pass only if the wave dies before the enemy commits and the rotator arrives by that instant. The late run must depart after clearing.</p>
  <div id="timingError" role="alert"></div>
  <div class="row">${button('addRep','Record pair','primary')}${rows.length?button('exportReps','Save log'):button('importReps','Load log')}<input type="file" id="repFile" accept=".json,application/json" hidden></div>
  <p>Timing logs stay in this tab unless you save them. A draft file excludes them. The downloaded practice brief includes the summary.</p>
  ${ctx.fixedMemo?'<p>Keep this log with the fixed five. Return to the original setup to compare alternatives.</p>':`<h4>What would change?</h4>
  <p>Currently ${ctx.D.sequential?'one player may do both jobs':'two players are required'}. Try the other assumption across all eligible finishes. This can change the players, so the new matchup may need its own test.</p>
  ${button('sequence',ctx.D.sequential?'Test separate jobs':'Test staggered jobs')}`}`
}
