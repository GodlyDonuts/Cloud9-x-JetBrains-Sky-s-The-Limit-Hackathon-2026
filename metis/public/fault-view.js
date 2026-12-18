const checks = [
  {key: 'fixedFree', label: 'Same book, free bans', detail: 'Cloud9 can ban freely outside its rehearsed pairs.'},
  {key: 'fixedTargeted', label: 'Same book, targeted bans', detail: 'Cloud9 adapts both bans to the opponent.'},
  {key: 'reoptimized', label: 'All plans, targeted bans', detail: 'Cloud9 can also change which plans it prepares.'},
]

const turns = [
  ['S13', 'Opponent ban'],
  ['C14', 'Cloud9 ban'],
  ['S15', 'Opponent ban'],
  ['C16', 'Cloud9 ban'],
  ['S4', 'Opponent fourth pick'],
]

const roleKey = ({role, champion}) => role + '/' + champion
const indexOf = (study, role, champion) => study.eligibleApprovals.findIndex(x => x.role === role && x.champion === champion)
const ordered = numbers => [...new Set(numbers.filter(i => i >= 0))].sort((a, b) => a - b)
const recordSelection = (study, approvals) => ordered(approvals.map(({role, champion}) => indexOf(study, role, champion))).join(',')
const decisive = study => ordered(checks.flatMap(({key}) => study.checks[key].witnesses.flatMap(
  approvals => approvals.map(({role, champion}) => indexOf(study, role, champion)),
)))
const displayOutcome = check => check.status === 'no-fault' ? 'Survives all' : check.minimum === 0 ? 'Baseline' : String(check.minimum)
const scopeLabel = (scope, n) => scope === 'reoptimized' ? 'all admitted plans' : 'the ' + n + ' rehearsed pairs'

let source
async function read(localName) {
  const response = await fetch(new URL(localName, import.meta.url))
  if (!response.ok) throw new Error('Local fault audit is unavailable')
  return response.json()
}
function evidence() {
  source ??= Promise.all([read('./faults.json'), read('./book-audit.json')]).catch(error => {
    source = null
    throw error
  })
  return source
}

function faultButton(esc, study, selection, cls, label, options = {}) {
  const {pressed, id, accessibleName} = options
  const value = study.id + '|' + selection
  return `<button type="button" class="${cls}" data-do="bkFault" data-val="${esc(value)}"${id ? ` id="${esc(id)}"` : ''}${typeof pressed === 'boolean' ? ` aria-pressed="${pressed}"` : ''}${accessibleName ? ` aria-label="${esc(accessibleName)}"` : ''}>${label}</button>`
}

function readScenario(study, selection) {
  if (selection === 'all') return [study.fullWidening, 'all', true]
  if (typeof selection !== 'string' || !/^\d+(?:,\d+)*$/.test(selection)) return [study.scenarios[0], '', !selection]
  const set = ordered(selection.split(',').map(Number)).join(',')
  const scenario = study.scenarios.find(x => recordSelection(study, x.approvals) === set)
  return scenario ? [scenario, set, true] : [study.scenarios[0], '', false]
}

function overview(ctx, study, observed) {
  const {esc, date} = ctx
  const aggressive = study.checks.reoptimized
  const targeted = study.checks.fixedTargeted
  const free = study.checks.fixedFree
  let number, description
  if (aggressive.status === 'found') {
    number = aggressive.minimum
    description = 'fewest approvals that beat every Cloud9 plan'
  } else if (targeted.status === 'found') {
    number = targeted.minimum
    description = 'fewest approvals that break the rehearsed book'
  } else if (free.status === 'found') {
    number = free.minimum
    description = 'approval breaks the guarantee under free bans'
  } else {
    number = study.eligibleApprovals.length
    description = 'eligible approvals. The book survives every subset.'
  }
  return `<div class="faultMast">
    <div class="faultContext"><span>Turn 12 · Model sensitivity</span><span>${esc(date(observed.date))} · Game ${esc(observed.game)}</span></div>
    <h3>Cloud9 <em>vs.</em> ${esc(study.opponent)}</h3>
    <div class="faultLead"><span class="faultNumeral">${esc(number)}</span><p>${esc(description)}</p></div>
  </div>`
}

function edits(ctx, study, scenario, chosen, known) {
  const {esc} = ctx
  const current = new Set(scenario.approvals.map(roleKey))
  const pivotal = decisive(study)
  const joint = study.id === 77
  const toggle = index => {
    const edge = study.eligibleApprovals[index]
    const active = chosen !== 'all' && current.has(roleKey(edge))
    const other = joint && chosen !== 'all' ? pivotal.filter(i => i !== index && current.has(roleKey(study.eligibleApprovals[i]))) : []
    const next = ordered(active ? other : [...other, index]).join(',')
    return faultButton(esc, study, next, 'faultSwitch',
      `<span class="faultSwitchMark" aria-hidden="true"></span><span>${esc(edge.champion)}<small>${esc(edge.role)}</small></span>`,
      {pressed: active, id: 'fault-approval-' + study.id + '-' + index})
  }
  const single = (edge, i) => faultButton(esc, study, String(i), 'faultChip', esc(edge.champion + ' · ' + edge.role), {
    pressed: chosen === String(i), id: 'fault-single-' + study.id + '-' + i,
  })
  const selected = scenario.approvals.length
  const pairs = study.baseOpponentPairs + scenario.newOpponentPairs
  return `<section class="faultSection">
    <div class="faultSectionHead"><h4>Test opponent approvals</h4>${faultButton(esc, study, '', 'faultTextButton', 'Reset', {id: 'fault-reset-' + study.id})}</div>
    ${!known ? '<p>The selected combination is outside this review. The baseline is shown.</p>' : ''}
    ${pivotal.length ? `<div class="faultSwitches" role="group" aria-label="${joint ? 'Combine up to three approvals' : 'Test one approval'}">${pivotal.map(toggle).join('')}</div>` : ''}
    <p class="faultCount" role="status" aria-atomic="true"><strong>${esc(selected)}</strong> ${selected === 1 ? 'approval' : 'approvals'} · <strong>${esc(pairs)}</strong> possible opponent finishes before bans${scenario.newOpponentPairs ? ` (+${esc(scenario.newOpponentPairs)})` : ''}${chosen && chosen !== 'all' && !scenario.approvals.every(x => pivotal.includes(indexOf(study, x.role, x.champion))) ? ` · ${esc(scenario.approvals.map(a => a.champion + ' ' + a.role).join(', '))}` : ''}</p>
    <details class="faultDisclosure"${chosen === 'all' || (selected && !scenario.approvals.every(x => pivotal.includes(indexOf(study, x.role, x.champion)))) ? ' open' : ''}>
      <summary>Test any single approval or widen the entire pool</summary>
      <div class="faultChoices" role="group" aria-label="One approval at a time">${study.eligibleApprovals.map(single).join('')}</div>
      ${faultButton(esc, study, 'all', 'faultTextButton', 'Allow all ' + esc(study.eligibleApprovals.length) + ' one-start approvals', {pressed: chosen === 'all', id: 'fault-all-' + study.id})}
    </details>
  </section>`
}

function outcomes({esc}, study, scenario) {
  return `<section class="faultSection">
    <h4>What survives?</h4>
    <table class="faultTable">
      <thead><tr><th scope="col">Cloud9 policy</th><th scope="col">This test</th><th scope="col">Fewest to break</th></tr></thead>
      <tbody>${checks.map(({key, label, detail}) => `<tr>
        <th scope="row">${esc(label)}<small>${esc(detail)}</small></th>
        <td><span class="faultOutcome ${scenario[key] ? 'faultHolds' : 'faultBreaks'}">${scenario[key] ? 'Holds' : 'Breaks'}</span></td>
        <td class="faultMinimum">${esc(displayOutcome(study.checks[key]))}</td>
      </tr>`).join('')}</tbody>
    </table>
  </section>`
}

function replayButton({esc, icon}, study, scenario, play, scope, label) {
  const value = encodeURIComponent(JSON.stringify({
    id: study.id, selection: recordSelection(study,scenario.approvals), approvals: scenario.approvals, bans: play.bans, fourth: play.fourth, scope,
  }))
  return `<button type="button" class="faultReplayButton" data-do="bkFaultLine" data-val="${esc(value)}">${esc(label)} ${icon('arrow', 15)}</button>`
}

function trace({esc}, play) {
  const names = [...play.bans, play.fourth]
  return `<ol class="faultTrace" aria-label="Modeled draft sequence">${turns.map(([turn, meaning], i) => `<li>
    <span aria-label="${esc(meaning)} ${esc(turn)}">${esc(turn)}</span><strong>${esc(names[i])}</strong>
  </li>`).join('')}</ol>`
}

function brokenLine(ctx, study, scenario) {
  const {esc} = ctx
  const scope = [...checks].reverse().find(({key}) => scenario.replays[key])?.key
  if (!scope) return ''
  const replay = scenario.replays[scope]
  const suffixes = replay.possibleEnemyPairs.map(pair => pair.find(x => x !== replay.fourth))
  return `<section class="faultSection faultLine">
    <div class="faultEyebrow">Modeled · Legal branch</div>
    <h4>${scope === 'fixedFree' ? 'A free-ban loss' : 'A forcing reply'}</h4>
    ${replay.forcingBans?.length ? `<p>The opponent can ensure both ${esc(replay.forcingBans.join(' and '))} are banned, with a neutral ban if Cloud9 takes one first. The sequence below is one losing branch.</p>` : ''}
    ${trace(ctx, replay)}
    <p>Once the opponent picks ${esc(replay.fourth)}, Cloud9 has no guaranteed response with ${esc(scopeLabel(scope, study.book.length))}.</p>
    <details class="faultDisclosure"><summary>Opponent last picks in this position</summary><p>${esc(suffixes.join(', '))}</p></details>
    ${replayButton(ctx, study, scenario, replay, scope, 'Open this branch in the solver')}
  </section>`
}

function defense(ctx, study, scenario) {
  const {esc} = ctx
  if (!scenario.branch) return ''
  const {opponentFirstBan, opponentSecondBan, cloud9FirstBans, scope} = scenario.branch
  const choices = cloud9FirstBans.map(x => x.ban === 'Other' ? 'a neutral ban' : x.ban)
  const has = (role, champion) => scenario.approvals.some(a => a.role === role && a.champion === champion)
  const reply = cloud9FirstBans.find(x => x.ban === 'Ambessa' && x.answersSecondBan?.includes('Xin Zhao'))
  const repair = study.id === 153 && has('Top', "K'Sante") && reply
  let lead = choices.length
    ? `Cloud9 has ${choices.length} winning C14 ${choices.length === 1 ? 'choice' : 'choices'} with ${scopeLabel(scope, study.book.length)}.`
    : 'Every Cloud9 C14 can be met by an opponent reply that defeats the model’s target.'
  if (choices.length && choices.length <= 4) {
    lead = `C14 ${choices.join(' or ')} ${choices.length === 1 ? 'preserves' : 'each preserve'} an answer to every modeled S15 with ${scopeLabel(scope, study.book.length)}.`
  }
  const sample = repair ? {bans: [opponentFirstBan, reply.ban, opponentSecondBan, 'Xin Zhao'], fourth: "K'Sante"} : null
  return `<section class="faultSection faultDefense">
    <div class="faultEyebrow">Modeled · Adaptive bans</div>
    <h4>After S13 ${esc(opponentFirstBan)}</h4>
    <p>${esc(lead)}</p>
    ${choices.length > 4 ? `<details class="faultDisclosure"><summary>See winning C14 choices</summary><p>${esc(choices.join(', '))}</p></details>` : ''}
    ${sample ? `${trace(ctx, sample)}
      <p>After S15 Gnar, C16 Xin Zhao leaves <strong>Annie + Vi</strong> answering S4 K’Sante under the river plan.</p>
      ${replayButton(ctx, study, scenario, sample, 'fixedTargeted', 'Open the repaired branch')}
    ` : ''}
  </section>`
}

function recorded(ctx, study, observed, scenario) {
  const {esc} = ctx
  const draft = observed.observed
  if (study.id !== 77) return `<details class="faultDisclosure faultFoot">
    <summary>See the recorded finish</summary>
    <p><strong>${esc(study.opponent)}</strong> finished ${esc(draft.fourth + ' + ' + draft.last)}. Cloud9 finished ${esc(draft.cloud9Pair.join(' + '))}.</p>
  </details>`
  const yorick = indexOf(study, 'Top', 'Yorick')
  return `<section class="faultSection faultRecorded">
    <div class="faultEyebrow">Observed · Recorded draft</div>
    <h4>Galio + Yorick</h4>
    <p>Sentinels finished Galio + Yorick. Impact’s earlier Yorick Top start met the role rule. The team had picked Yorick once before the cutoff, so the two-pick gate omitted him. Adding Yorick alone admits that recorded finish and leaves all three guarantees intact.</p>
    ${faultButton(esc, study, String(yorick), 'faultTextButton', 'Test Yorick Top only', {
      pressed: scenario.approvals.length === 1 && scenario.approvals[0].champion === 'Yorick',
      id: 'fault-yorick',
    })}
    <details class="faultDisclosure">
      <summary>Earlier starts behind the other approvals</summary>
      <dl class="faultStarts">
        <div><dt>K’Sante Top</dt><dd>Impact · Jan 24 vs. Disguised</dd></div>
        <div><dt>Anivia Mid</dt><dd>DARKWINGS · Feb 28 vs. LYON</dd></div>
        <div><dt>Veigar Mid</dt><dd>DARKWINGS · Feb 14 vs. Disguised</dd></div>
      </dl>
      <p>Each had one previous team pick and one player-role start at the cutoff. The records support testing these approvals. The bans and fourth picks above come from the model.</p>
    </details>
  </section>`
}

function references(ctx, study, report, audit) {
  const {esc, date} = ctx
  const label = row => {
    const metadata = audit.cases.find(x => x.id === row.id)
    return esc(row.opponent) + ' <span>' + esc(date(metadata.date)) + ' · G' + esc(metadata.game) + '</span>'
  }
  return `<footer class="faultFoot">
    <details class="faultDisclosure">
      <summary>Compare the 9 audited openings</summary>
      <div class="faultGames" role="group" aria-label="Audited openings">
        ${report.cases.map(row => faultButton(esc, row, '', 'faultGame', label(row), {pressed: row.id === study.id, id: 'fault-game-' + row.id})).join('')}
      </div>
    </details>
    <details class="faultDisclosure">
      <summary>Method and limits</summary>
      <p>The sample is the nine openings that produced books among 43 Cloud9 first-selection games. Each approval drops the earlier team gate from two picks to one for a single champion and role and retains earlier player-role evidence. Cloud9’s pools, the opening and Fearless locks stay fixed.</p>
      <p>The solver checks the four bans in order, then every modeled opponent fourth pick and remaining last pick. Plans must meet the mandatory jobs and at least ${esc(report.target)} of five checks. “Fewest to break” counts distinct approvals. “Baseline” means the policy fails before any additions. “Survives all” covers every subset of the eligible approvals for this opening.</p>
      <p>The guarantees describe the scoring model and approval pool. Earlier starts give limited evidence of current comfort, and the study does not estimate pick likelihood or match outcomes. Sources include LoL-Draft, Leaguepedia and ChainCC.</p>
      <div class="faultEyebrow">Frozen Cloud9 book</div>
      <ul class="faultCards">${study.book.map(card => `<li>${esc(card.pair.join(' + '))} <span>${esc(card.mode)}</span></li>`).join('')}</ul>
    </details>
  </footer>`
}

export async function faultPanel(ctx, id, subset = '') {
  let report, audit
  try {
    [report, audit] = await evidence()
  } catch {
    return '<p role="status">The local fault audit could not be opened.</p>'
  }
  const requested = id == null || id === '' ? Number(ctx.D?.id ?? 77) : Number(id)
  const study = report.cases.find(x => x.id === requested) ?? report.cases.find(x => x.id === 77)
  const observed = audit.cases.find(x => x.id === study.id)
  const [scenario, chosen, known] = readScenario(study, subset)
  return `<article class="faultStudy" aria-label="Minimum draft fault study">
    ${requested !== study.id ? '<p class="faultNotice">There is no audited book for that opening. The Sentinels case is shown.</p>' : ''}
    ${overview(ctx, study, observed)}
    ${study.id!==77?faultButton(ctx.esc,report.cases.find(x=>x.id===77),'','textlink faultJump','Compare the Sentinels three-approval case →',{id:'fault-game-jump'}):''}
    ${edits(ctx, study, scenario, chosen, known)}
    ${outcomes(ctx, study, scenario)}
    ${defense(ctx, study, scenario)}
    ${brokenLine(ctx, study, scenario)}
    ${recorded(ctx, study, observed, scenario)}
    ${references(ctx, study, report, audit)}
  </article>`
}
