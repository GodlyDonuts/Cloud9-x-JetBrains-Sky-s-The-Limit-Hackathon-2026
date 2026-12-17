const policies = {
  first: ['Cloud9 goes first', 'Both teams assign one contested job per shared champion. The defense sees Cloud9’s assignment before choosing its own.'],
  respond: ['Cloud9 can wait', 'Both teams assign one contested job per shared champion. Cloud9 reads the defense’s commitment before choosing its own.'],
  shared: ['Full kit credit', 'Both teams count every available kit tag.'],
  defense: ['Limit defense only', 'Cloud9 counts every available kit tag. Each shared defender covers one contested job.']
}

const checks = [
  'Start options available',
  'Zone tool available',
  'Anchors available',
  'Starts outnumber resets',
  'Reach outnumbers anchors'
]

const observations = {
  timely: ['Read and matched', 'The defense showed its job before Cloud9 committed, and Cloud9 matched its response.'],
  late: ['Read came too late', 'The defensive job was hidden or became clear after Cloud9’s commitment.'],
  missed: ['Read visible, response missed', 'The cue arrived in time and Cloud9 took the wrong job or could not complete it.'],
  both: ['One champion covered both', 'One shared champion completed both contested jobs inside the same exchange. Review this clip against the one-job rule.']
}

const kitRoot = 'https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/'
const kits = {
  Vi: ['Vi', 'Cease and Desist carries Vi to her target and knocks aside enemies along the way. Allow the rep to show whether the same cast can supply both start and reach.'],
  Annie: ['Annie', 'Summon: Tibbers deals area damage and Tibbers damages nearby enemies. Annie’s stun requires a primed Pyromania.'],
  "K'Sante": ['KSante', 'Base Path Maker can knock back and stun. All Out removes those effects from Path Maker and can itself displace a target through a wall. Record the form, position and first visible commitment cue.'],
  'Xin Zhao': ['XinZhao', 'Crescent Guard knocks back nearby enemies except the challenged target. Mark which champion Xin Zhao has challenged before judging the reset.']
}

const format = value => value.toLocaleString('en-US')
const fraction = value => ({'1/2': '½', '1/3': '⅓', '2/3': '⅔', '1/4': '¼', '3/4': '¾'})[value] || value
const join = names => names.join(' + ')
const tasks = (roles, i) => [
  [...roles.primary, ...roles.both.slice(0, i)],
  [...roles.secondary, ...roles.both.slice(i)]
]

function witness(scores, rule) {
  if (rule === 'first') {
    const minima = scores.map(row => Math.min(...row))
    const row = minima.indexOf(Math.max(...minima))
    return [row, scores[row].indexOf(minima[row])]
  }
  if (rule === 'respond') {
    const maxima = scores[0].map((_, col) => Math.max(...scores.map(row => row[col])))
    const col = maxima.indexOf(Math.min(...maxima))
    return [scores.findIndex(row => row[col] === maxima[col]), col]
  }
  return null
}

export function exchange({context, show, save}) {
  const logs = new Map()
  let data, rule, selected, reps, drill

  function open(next) {
    data = next
    rule = 'first'
    selected = witness(data.scores, rule) || [0, 0]
    drill = false
    const key = JSON.stringify([context().C, data.pair, data.fourth, data.last, data.bans, data.target, data.scores])
    if (!logs.has(key)) logs.set(key, [])
    reps = logs.get(key)
    present()
  }

  function drillSteps() {
    const attackers = join(data.ours.both)
    const defenders = join(data.theirs.both)
    const call = attackers
      ? `Hold ${attackers}’s assignment until ${defenders || 'the defense'} shows reset or anchor.`
      : `Call start or reach after ${defenders || 'the defense'} shows reset or anchor.`
    const control = data.ours.both.length && data.theirs.both.length
      ? 'Split the reps between a visible commitment and a concealed or delayed cue. Keep the geometry, targets and available tools fixed.'
      : 'Match position, targets and available tools across reps. Vary when the defensive cue becomes visible.'
    return [
      call,
      control,
      'Read the replay from both viewpoints. Freeze it at Cloud9’s first irreversible action. Record whether the cue was visible then, whether the call worked, or whether one champion did both jobs.'
    ]
  }

  function practiceText() {
    const rules = data.rules[rule]
    return [
      'MĒTIS  /  River exchange practice',
      [join(data.pair), 'versus', join([data.fourth, data.last])].join(' '),
      `Bans in order  ·  ${data.bans.join(' / ')}`,
      `Target  ·  ${data.target}/5 model checks`,
      `Assumption  ·  ${policies[rule][0]}. ${policies[rule][1]}`,
      `This exact S5  ·  ${data.outcomes[rule]}/5`,
      `Toughest S5 on this finish  ·  ${rules.last || 'Unavailable'}, ${rules.worst ?? '—'}/5`,
      `Ban-state coverage gaps  ·  ${format(rules.losses)} of ${format(rules.eligible)}`,
      ...(rules.fixes.length ? [`Early ban insurance  ·  ${rules.fixes.join(' or ')} at C14 if still open.`] : []),
      '',
      'Test the read',
      ...drillSteps(),
      'If the timing fails, practice a preset call and keep any available ban insurance. If one champion covers both jobs, review the restriction before relying on the score.',
      '',
      'Coach-entered reps from this session',
      ...(reps.length ? reps.map((rep, i) => `${i + 1}. ${observations[rep][0]}. ${observations[rep][1]}`) : ['No reps recorded.'])
    ].join('\n')
  }

  function present(preserve = false, focus = false) {
    const drawer = document.querySelector('.exDesk')?.closest('dialog')
    const scroll = drawer?.scrollTop || 0
    const matrixScroll = drawer?.querySelector('.exMatrix')?.scrollLeft || 0
    const active = drawer?.contains(document.activeElement) ? document.activeElement.dataset : null
    const {esc, button} = context()
    const click = (key, label, value, active) => `<button type="button" data-do="${key}" data-val="${esc(value)}"${active === undefined ? '' : ` aria-pressed="${active}"`}>${label}</button>`
    const summary = data.rules[rule]
    const rowCol = selected
    const [row, col] = rowCol
    const anyOverlap = data.ours.both.length || data.theirs.both.length
    const rowJobs = tasks(data.ours, row)
    const colJobs = tasks(data.theirs, col)
    const fromModel = witness(data.scores, rule)?.every((value, i) => value === rowCol[i])
    const cellScore = data.scores[row][col]
    const supports = data.mix.ours.flatMap((p, i) => p !== '0' ? [i] : [])
    const belowTarget = supports.some(i => data.scores[i].some(score => score < data.target))
    const cited = [data.pair, [data.fourth, data.last], data.ours.both, data.theirs.both].flat()
    const relevantKits = [...new Set(cited)].filter(name => Object.hasOwn(kits, name))
    const count = roles => roles.length ? esc(join(roles)) : 'None'
    const band = [
      ['Cloud9', 'Start', rowJobs[0]],
      ['', 'Reach', rowJobs[1]],
      ['Defense', 'Reset', colJobs[0]],
      ['', 'Anchor', colJobs[1]]
    ].map(([side, name, roles]) => `<div><dt>${side ? `<span>${side}</span>` : ''}${name}</dt><dd>${count(roles)}</dd></div>`).join('')
    const statements = data.checks[row][col].map((pass, i) => `<li><span aria-label="${pass ? 'Passed' : 'Failed'}">${pass ? '✓' : '×'}</span>${checks[i]}</li>`).join('')
    const matrix = `<div class="exMatrix" role="region" aria-label="River exchange matrix" ${data.scores[0].length > 3 ? 'tabindex="0"' : ''}>
      <table style="--ex-cols:${data.scores[0].length}">
        <caption>One job per shared champion · checks passed out of five</caption>
        <thead>
          <tr><th aria-hidden="true"></th><th colspan="${data.scores[0].length}" class="exDefense">Defense assignment</th></tr>
          <tr><th scope="col">Cloud9</th>${data.scores[0].map((_, c) => {
            const [reset, anchor] = tasks(data.theirs, c)
            return `<th scope="col"><span class="exJobLabel">${reset.length} reset</span> <span class="exJobDot">·</span> <span class="exJobLabel">${anchor.length} anchor</span></th>`
          }).join('')}</tr>
        </thead>
        <tbody>${data.scores.map((cells, r) => {
          const [start, reach] = tasks(data.ours, r)
          return `<tr><th scope="row"><span class="exJobLabel">${start.length} start</span> <span class="exJobDot">·</span> <span class="exJobLabel">${reach.length} reach</span></th>${cells.map((score, c) => `<td>${click('exCell', `<span>${score}</span><span class="exSr"> of 5, ${score >= data.target ? 'meets' : 'below'} target</span>`, `${r}|${c}`, row === r && col === c)}</td>`).join('')}</tr>`
        }).join('')}</tbody>
      </table>
    </div>`
    const gate = summary.force ? 'Active bans can still protect the menu.' : 'The opponent can force the menu below target.'
    const repairs = summary.fixes.length
      ? `Reserve C14 for ${summary.fixes.map(esc).join(' or ')} if still open.`
      : summary.losses ? 'No single C14 ban covers every gap.' : 'No insurance ban is needed for this menu under this rule.'
    const body = `<div class="exDesk">
      <div class="exKicker">Second bans / model-derived sensitivity</div>
      <div class="exIntro">
        <div><h3>${esc(join(data.pair))}</h3><p>Against ${esc(join([data.fourth, data.last]))}</p></div>
        <div class="exTarget">Target <strong>${data.target}<span>/5</span></strong></div>
      </div>
      <div class="exOrder" role="group" aria-label="Who commits their river jobs first">
        ${['first', 'respond'].map(k => click('exRule', policies[k][0], k, rule === k)).join('')}
      </div>
      <p class="exRuleNote">${policies[rule][1]}</p>
      <div class="exProof" aria-live="polite">
        <dl class="exMetrics">
          <div><dt>This last pick</dt><dd class="${data.outcomes[rule] >= data.target ? 'exPass' : 'exMiss'}">${data.outcomes[rule]}<span>/5</span></dd></div>
          <div><dt>Coverage gaps</dt><dd>${format(summary.losses)}<span> / ${format(summary.eligible)}</span></dd></div>
        </dl>
        <p><strong>${repairs}</strong>${summary.losses ? ' ' + gate : ''}</p>
      </div>
      ${anyOverlap ? `<p class="exShared">Two jobs available <strong>${esc(join([...data.ours.both, ...data.theirs.both]))}</strong></p>` : ''}
      ${matrix}
      <p class="exCellLead" aria-live="polite"><strong>${fromModel ? 'Worst-case exchange for this order' : 'Selected assignment'}</strong><span>${cellScore}/5 checks</span></p>
      <dl class="exJobs">${band}</dl>
      <details class="exDetail" data-ex-detail="checks"><summary>Check breakdown</summary><ul class="exChecks">${statements}</ul></details>
      <details class="exDetail" data-ex-detail="mix">
        <summary>Hidden simultaneous calls <strong>${data.mix.expected}/5 expected</strong></summary>
        <p>Exact value ${data.mix.value}. Each side conceals its choice. Weights follow the table order.</p>
        <p>Cloud9 <strong>${data.mix.ours.map(fraction).join(' · ')}</strong> · Defense <strong>${data.mix.theirs.map(fraction).join(' · ')}</strong></p>
        <p>${belowTarget ? 'Some defender replies hold a possible Cloud9 assignment below target.' : 'Every Cloud9 assignment in this mix reaches the target against every defender assignment.'} Expected checks measure the model’s score across these assignments.</p>
      </details>
      <details class="exDetail" data-ex-detail="model">
        <summary>Other credit rules and draft scope</summary>
        <div class="exOrder" role="group" aria-label="Kit credit controls">
          ${['shared', 'defense'].map(k => click('exRule', policies[k][0], k, rule === k)).join('')}
        </div>
        <p>${summary.last ? `Toughest S5 on this finish · <strong>${esc(summary.last)} (${summary.worst}/5)</strong>. Best finish from the original menu at this S4 · <strong>${summary.line ?? '—'}/5</strong>.` : 'The selected finish has no supported last pick.'}</p>
        <p>Four bans replayed in order · ${esc(data.bans.join(' / '))}. Re-solved across the exact ${data.bookSize}-finish menu and the original legal pools. Only the two contested river checks change.</p>
        <p>A gap is a ban set that leaves at least one fourth pick without a finish that meets target against all legal last picks. A C14 insurance ban protects the menu against every remaining modeled reply.</p>
        ${summary.minimum == null ? '' : `<p>Smallest forceable menu in this search · <strong>${summary.minimum} finishes</strong>.</p>`}
        ${Object.keys(summary.controls).length ? `<p>Can force coverage after reoptimizing bans · ${Object.entries({fixed: 'commit before S4', react: 'wait for S4', river: 'river only', side: 'side only'}).map(([k, label]) => `${label} ${summary.controls[k] ? 'yes' : 'no'}`).join(' · ')}.</p>` : ''}
      </details>
      <section class="exPractice" aria-labelledby="exPracticeTitle">
        <div class="exKicker">Practice test</div>
        <h3 id="exPracticeTitle" tabindex="-1">Can we read the commit?</h3>
        <p>${esc(drillSteps()[0])} A cue that arrives after Cloud9’s commitment breaks the wait plan.</p>
        <div class="exPracticeActions">${drill ? '' : button('exPractice', reps.length ? 'Continue practice log' : 'Open practice log', 'primary')}${button('exExport', 'Export practice sheet', 'textlink')}</div>
        ${drill ? `<div class="exReps">
          <p>${esc(drillSteps()[1])}</p>
          <p>${esc(drillSteps()[2])}</p>
          <p><strong>Fallback.</strong> If the read is late, preset the call and keep any available ban insurance. If one champion covers both jobs, review the restriction using that clip.</p>
          <div class="exRecord" role="group" aria-label="Log the result of one rep">${Object.entries(observations).map(([id, [label]]) => click('exRep', label, id)).join('')}</div>
          <p class="exRepCount" role="status">${reps.length ? `${reps.length} ${reps.length === 1 ? 'rep' : 'reps'} recorded in this session.` : 'No reps recorded in this session.'}</p>
          ${reps.length ? `<ol class="exLog">${reps.map(rep => `<li>${observations[rep][0]}</li>`).join('')}</ol>${button('exUndo', 'Undo last rep', 'textlink')}` : ''}
        </div>` : ''}
      </section>
      ${relevantKits.length ? `<details class="exDetail" data-ex-detail="kit"><summary>Spell references for the practice test</summary>
        <p>Track commitment cues before contact and assess defensive displacement after contact. Set the positions, target and available spells for each rep.</p>
        ${relevantKits.map(name => {
          const [file, note] = kits[name]
          return `<p><strong>${esc(name)}.</strong> ${esc(note)} <a href="${kitRoot}${file}.json" target="_blank" rel="noopener">Data Dragon 16.11.1<span class="exSr"> for ${esc(name)}</span></a></p>`
        }).join('')}
      </details>` : ''}
    </div>`
    const details = preserve ? [...(drawer?.querySelectorAll('.exDetail[open]') || [])].map(node => node.dataset.exDetail) : []
    show('Test the river exchange', body, true)
    if (!drawer || !preserve) return
    for (const node of drawer.querySelectorAll('.exDetail')) node.open = details.includes(node.dataset.exDetail)
    drawer.scrollTop = scroll
    drawer.querySelector('.exMatrix').scrollLeft = matrixScroll
    if (active?.do) {
      const match = [...drawer.querySelectorAll('[data-do]')].find(node => node.dataset.do === active.do && node.dataset.val === active.val)
      match?.focus({preventScroll: true})
    }
    if (focus) {
      const practice = drawer.querySelector('#exPracticeTitle')
      practice.focus({preventScroll: true})
      practice.scrollIntoView({block: 'start'})
    }
  }

  function action(key, value) {
    if (!data) return
    switch (key) {
      case 'exRule':
        if (!Object.hasOwn(policies, value)) return
        rule = value
        selected = witness(data.scores, rule) || selected
        break
      case 'exCell': {
        const [row, col] = value.split('|').map(Number)
        if (data.scores[row]?.[col] === undefined) return
        selected = [row, col]
        break
      }
      case 'exPractice':
        drill = true
        return present(true, true)
      case 'exRep':
        if (!drill || !Object.hasOwn(observations, value)) return
        reps.push(value)
        break
      case 'exUndo':
        reps.pop()
        break
      case 'exExport':
        return save('metis-river-exchange.txt', practiceText())
      default:
        return
    }
    present(true)
  }
  return {open, action}
}
