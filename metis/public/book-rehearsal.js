import {runSheet,recordText} from './rehearsal.js'
import {sheet} from './print.js'

const number=n=>n.toLocaleString('en-US')
const pair=p=>p.pair.join(' + ')
const scope=d=>d.expanded?d.wide:d.base
const floorName=d=>d.review&&d.expanded?'Selected approvals':d.expanded?'Expanded pool':'Original pool'
const name=(ctx,role)=>{
  const staff=ctx.customRoster?.[ctx.M.roles.indexOf(role)]
  return staff&&staff!==role?staff:ctx.D.scouts.F.lineup[role]||role
}

const misses={
  river:['second engage','zone control','second anchor','entry through resets','access past the frontline'],
  side:['pressure in side lane','mid clear','rotation','safe disengage','an uncontested side lane']
}
export function gaps(p,tests){
  return tests?misses[p.mode].filter((_,i)=>!tests[i]).join(' and '):''
}

export function exercise(ctx,d,e){
  const p=d.menu.find(p=>p.id===e.id),side=p.mode==='side'
  const first=e.fourth,last=e.last
  const launch=e.enemy&&ctx.M.roles.map(r=>e.enemy[r]).filter(c=>ctx.D.tags[c]?.includes('start'))
  const threats=launch?.length?launch.slice(0,2).join(' or '):ctx.D.scouts.S.team
  const short=gaps(p,e.tests)
  const missed=short?'Still unproven — '+short+'.':'Check cooldowns and execution in the scrim.'
  const starters=ctx.M.roles.filter(r=>ctx.D.tags[p.mapping[r]]?.includes('start')).map(role=>p.mapping[role])
  const engage=starters.includes('Gnar')?' Confirm Mega Gnar is available at contact.':''
  const firstMove=starters.slice(0,2).join(' and ')
  const starts=side?` ${p.starts.Top} prior top starts on ${p.mapping.Top}.`:''
  return {
    name:pair(p),cost:15,risks:['finish'+p.id],route:side?1:0,lineup:p.mapping,mode:p.mode,
    setup:first?`${ctx.D.scouts.S.team} takes ${first} fourth. Lock ${pair(p)} into ${last} last. Reset twice at dragon −45s with the same wave and vision.`:
    'No supported fourth pick passes the target with this pair in the rehearsal pool. Review the assignment before scrimming.',
    test:side?`Time ${p.holder||'the wave holder'}’s mid clear, ${p.mover||'the rotator'}’s departure and arrival, and ${p.solo}’s top crash and exit. Call first contact.`:
    `Call engage and follow-up with ${firstMove||'the first two available starters'}. Mark first contact and the first enemy reset.${engage}`,
    fail:side?`Concede if ${threats} can reach the four before ${p.mover||'the rotator'} arrives or ${p.solo} has no exit.`:
    'Stop if the choke is lost or both engage tools are spent before the opponent’s first reset.',
    reason:`${first?`${e.score}/5 against ${last}. ${missed} `:''}${p.seen.length} earlier Cloud9 games with this pair.${starts}`,
    witness:e,missing:short,
  }
}

export function planFor(ctx,d,limit){
  const table=d.practice
  const row=table.rows.find(r=>r.slots*15===limit)
  if(!row)return {selected:[],minutes:0,states:0}
  const selected=row.exercises.map(e=>exercise(ctx,d,e)).sort((a,b)=>Number(b.witness.staff)-Number(a.witness.staff))
  const x=row.example
  const restored=x?.restore.map(id=>pair(d.menu.find(p=>p.id===id)))
  const gap=x?`Bans in order · ${x.bans.join(' / ')}. After ${x.fourth} fourth, no scheduled pair holds. Restore ${restored.join(' or ')}.`:
    row.states===table.states?'Every modeled ban state has an answer.':'The full set can also fail. Revisit the bans.'
  return {selected,minutes:row.slots*15,states:row.states,total:table.states,
    title:floorName(d),scope:scope(d).details,row,gap}
}

export function bookSettings(ctx,plan){
  const {button,choices,icon,play:d}=ctx
  const sizes=d.practice.rows.map(r=>r.slots*15)
  return `<div class="runControls runBookSettings">
    <label>Minutes<select id="budget">${choices(sizes,plan.minutes)}</select></label>
    <div><small>Ban states covered</small><strong>${number(plan.states)} <em>/</em> ${number(plan.total)}</strong></div>
    </div>
    <div class="runCoverage"><i style="width:${100*plan.states/plan.total}%"></i></div>
    <div class="runCount"><span>${plan.title} · ${number(plan.scope.theirPairs)} enemy pairs</span>
    ${plan.row.example?button('reviewGap','Replay gap '+icon('arrow',14),'textlink'):'<span>'+d.target+'/5 target</span>'}</div>`
}

export function bookMethod(ctx,plan){
  const {play:d,button,icon}=ctx
  const hold=d.practice.ban?'Keep the '+d.practice.ban+' ban. ':''
  const line=d.practice.pin.length?'Prioritize a finish that answers '+d.fourth+' in the line under review. ':''
  return `<div class="runFoot"><div><div class="eyebrow">${number(plan.row.situations)} / ${number(d.practice.situations)} modeled fourth-pick situations</div><p>${plan.gap}</p></div>
    ${button('book','Return to second bans '+icon('arrow',16),'textlink')}</div>
    <div class="row runSource">${button('useDraft','Use the draft lab schedule','textlink')}</div>
    <details class="runMethod"><summary>How are the drills chosen?</summary>
    <p>${line}${hold}Choose the set covering the most ban states against every supported fourth pick, then the greatest total number of covered fourth-pick situations. Ties prioritize less-practiced assignments and then pairs seen more often. Each distinct ban effect counts once. The number of draft orders and real pick frequency do not affect this score.</p>
    <p>One 15-minute setup per pair. Cloud9 leaves its own prepared picks open in the coverage test. The removal cost holds the other drills fixed. Reducing the budget can select a different set.</p>
    <p>Active scope · ${plan.title}. Earlier opponent team pick minimum ${plan.scope.enemyMinimum}. ${d.review&&d.expanded?'Specific extra approvals · '+d.review.map(e=>e.champion+' '+e.role).join(', ')+'.':''} Target ${d.target}/5 checks. Require ${d.contract==='front'?'frontline and tactical jobs':'tactical jobs'}.</p>
    </details>`
}

export function witnessNote(ctx,e){
  if(!e)return ''
  const route=e.staff?'Selected line':'Test line'
  return `<details class="runWitness"><summary>${route}　 /　 ${number(e.statesLost)} states lost if dropped</summary>
    ${e.fourth?`<p>Bans 13–16 · ${e.bans.join(' / ')}. ${ctx.D.scouts.S.team} finishes with ${e.fourth} and ${e.last}. ${e.alone?'Only this scheduled pair clears the target on that fourth pick.':'Other scheduled pairs also answer that pick.'}</p>
    <p>${ctx.M.roles.map(r=>e.enemy[r]+' '+r.toLowerCase()).join(' · ')}. ${e.inScope?'':'This selected line sits outside the ban set used to count coverage.'}</p>`:''}
    <p>Only this pair covers ${number(e.exclusive)} fourth-pick situations. Dropping it loses full coverage of ${number(e.statesLost)} ban states. Those counts have different denominators.</p>
    </details>`
}

// Pass the exact menu and active opponent gate into the existing run sheet.
// The underlying turn-17 exercise remains available on explicit request.
export function bookPractice(ctx,d,minutes){
  const team=scope(d).details
  const active={...ctx,play:d,budget:minutes,assignment:null,fixedMemo:null,bookSettings,bookMethod,witnessNote,
    D:{...ctx.D,opponentMinimum:team.enemyMinimum},match:d.prefix}
  const plan=planFor(active,d,minutes),short=planFor(active,d,minutes-15)
  const decision=`<div class="pageDecision"><div><small>Second bans / ${plan.title}</small>
     <h3>${number(plan.states)} / ${number(plan.total)} states</h3>
     <p>${d.practice.ban?'Protect the '+d.practice.ban+' ban.':'Keep the rehearsed picks open.'} Target ${d.target} of five checks. ${team.theirPairs} opposing pairs.</p>
     </div><div><small>${plan.row.example?'Uncovered reply':'If time is cut'}</small><p>${plan.row.example?plan.gap:short.gap||'No drill fits. Review the assignment.'}</p></div></div>`
  return runSheet(active,plan,short)+sheet(active,plan,short,decision)
}

export function bookBrief(ctx,d,minutes){
  const active={...ctx,play:d,fixedMemo:null,D:{...ctx.D,opponentMinimum:scope(d).details.enemyMinimum}}
  const plan=planFor(active,d,minutes),short=planFor(active,d,minutes-15)
  const {D,M}=ctx
  return [
    'MĒTIS    /    SECOND BANS    /    PRACTICE',
    `Cloud9 vs ${D.scouts.S.team} · Game ${D.games.length} · Patch ${D.patch} · ${plan.title}`,
    `Before ${D.before} UTC · minimum team picks ${D.minimum} C9, ${plan.scope.enemyMinimum} opponent · ${D.playerMinimum} prior player starts per role before overrides. Target ${d.target}/5. `,
    d.review&&d.expanded?'Added approvals · '+d.review.map(e=>e.champion+' '+e.role).join(' / '):'',
    'Model exercise. Changes in availability or timing require a fresh solve.',
    'Opening through 12 · '+d.prefix.join(' / '),'Earlier locks · '+(D.locked.join(' / ')||'None'),
    '',plan.minutes+' MINUTES    /    '+plan.states+' of '+plan.total+' distinct ban states covered',
    d.practice.ban?'Protect the '+d.practice.ban+' ban.':'Avoid banning the prepared picks.',
    ...plan.selected.flatMap((p,i)=>{
      const e=p.witness
      return ['',i*15+'–'+(i+1)*15+' min    '+p.name,
        M.roles.map(role=>name(ctx,role)+' · '+p.lineup[role]).join(' / '),
        ...(e.fourth?['Bans 13–16 in order · '+e.bans.join(' / '),D.scouts.S.team+' · '+M.roles.map(role=>e.enemy[role]).join(' / ')]:[]),
        p.setup,p.test,p.fail,p.reason,
        'Drop this pair alone · '+e.statesLost+' ban states lose full coverage. '+e.exclusive+' fourth-pick situations lose their only answer.',
        recordText(active,p)]
    }),
    '',plan.gap,
    short.minutes?'If 15 minutes are cut · '+short.selected.map(p=>p.name).join(' / ')+'. '+short.gap:'Losing 15 minutes leaves no full drill.',
    'Setup times are estimates. Scores count tactical checks. Require staff review.'
  ].filter(x=>x!==undefined).join('\n')
}
