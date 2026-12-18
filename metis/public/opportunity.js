import {portrait} from './map.js'

const phases = ['Opening bans', 'Opening picks', 'Closing bans', 'Closing picks']
const states = {
  chosen: ['Chosen', 'M4 12l5 5L20 6'],
  available: ['Passed', 'M12 5a7 7 0 1 1 0 14 7 7 0 0 1 0-14Z'],
  locked: ['Series lock', 'M7 11V8a5 5 0 0 1 10 0v3M5 11h14v10H5zM12 15v2'],
  before: ['Gone before', 'M5 12h14'],
  removed: ['Gone during', 'M7 7l10 10M17 7 7 17'],
  unreleased: ['Unreleased', 'M12 4 4 12l8 8 8-8Z'],
}
const dateFormat = new Intl.DateTimeFormat('en-US', {month: 'short', day: 'numeric', timeZone: 'UTC'})
const shortDate = at => dateFormat.format(new Date(at.slice(0, 10) + 'T12:00Z'))
const mark = state => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor"
  stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${states[state][1]}"/></svg>`
const stateLabel = (state, verb) => state === 'chosen' ? verb : states[state][0]
const gameLabel = (game, esc) => `G${game.game} vs ${esc(game.vs)}`
const turnNumber = turn => String(turn + 1).padStart(2, '0')

function recordDetail({row, report, champion, verb, esc, M}) {
  const {game, state, turn, sourceGame} = row
  const locked = state === 'locked'
  const source = locked ? report.games.find(g => g.series === game.series && g.game === sourceGame) : game
  const actor = source && (M.seats[turn] === source.seat ? report.team : source.vs)
  const action = M.picks.includes(turn) ? 'picked' : 'banned'
  const detail = {
    chosen: `${esc(actor)} ${action} ${esc(champion)} on turn ${turnNumber(turn)}.`,
    available: `${esc(champion)} was still open at ${esc(report.team)}’s last turn in this phase. They passed.`,
    locked: `${esc(actor)} picked ${esc(champion)} on G${sourceGame} turn ${turnNumber(turn)}. Both teams lose that pick for the rest of the series.`,
    before: `${esc(actor)} ${action} ${esc(champion)} on turn ${turnNumber(turn)}, before ${esc(report.team)}’s first turn in this phase.`,
    removed: `${esc(actor)} ${action} ${esc(champion)} on turn ${turnNumber(turn)}. ${esc(report.team)} had already had a turn in this phase.`,
    unreleased: `The champion roster for patch ${esc(game.patch)} did not yet include ${esc(champion)}.`,
  }
  const reference = g => `Archive #${g.id}${g.reference ? ' · ' + esc(g.reference) : ''}`
  return `<div class="opp-record-main">
    <div class="opp-kicker"><span class="opp-mark opp-${state}">${mark(state)}</span> ${stateLabel(state, verb)}</div>
    <h4 id="opp-record-title" tabindex="-1">${gameLabel(game, esc)}</h4>
    <p>${detail[state]}</p>
    <button type="button" class="textlink opp-back" hidden data-opp-back>Back to game strip <span aria-hidden="true">↑</span></button>
  </div><dl class="opp-record-meta">
    <div><dt>Match</dt><dd><time datetime="${esc(game.at.slice(0, 10))}">${esc(game.at.slice(0, 10))}</time> · Patch ${esc(game.patch)}</dd></div>
    <div><dt>Phase</dt><dd>${game.seat === 'F' ? 'First' : 'Second'} seat · Turns ${turnNumber(game.firstTurn)}–${turnNumber(game.lastTurn)}</dd></div>
    <div><dt>Record</dt><dd>${reference(game)}</dd></div>
    ${locked && source ? `<div><dt>Lock source</dt><dd>G${source.game} · ${shortDate(source.at)} · ${reference(source)}</dd></div>` : ''}
  </dl>`
}

export function openOpportunity({api, show, dialog, esc, config, D, M, seed = {}}) {
  const teams = [['F', D.scouts.F.team], ['S', D.scouts.S.team]]
  const champions = [...M.champions].sort((a, b) => a.localeCompare(b))
  const scope = config.patchOnly ? 'Patch ' + D.patch : 'All patches'
  const options = entries => entries.map(([value, label]) => `<option value="${esc(value)}">${esc(label)}</option>`).join('')
  show('Was it available?', `<section class="opportunity" aria-label="Earlier draft choices">
    <div class="opp-scope">
      <span class="opp-observed">Observed LCS drafts</span>
      <span>Before ${esc(D.before)} · ${esc(scope)}</span>
    </div>
    <div class="opp-filters">
      <label>Champion<select name="champion">${options(champions.map(name => [name, name]))}</select></label>
      <label>Team<select name="bench">${options(teams)}</select></label>
      <label>Draft phase<select name="phase">${options(phases.map((phase, index) => [index, phase]))}</select></label>
      <label>Game<select name="game">${options([1, 2, 3, 4, 5].map(g => [g, 'Game ' + g]))}</select></label>
      <label>Selection order<select name="seat">${options([['', 'Both seats'], ['F', 'First seat'], ['S', 'Second seat']])}</select></label>
    </div>
    <div class="opp-feedback" role="status"></div>
    <div class="opp-result" hidden>
      <div class="opp-headline"></div>
      <section class="opp-history" aria-labelledby="opp-history-title">
        <div class="opp-strip-head"><h3 id="opp-history-title">Draft record</h3><span>Newest first · Select a game</span></div>
        <div class="opp-strip" role="group" aria-label="Historical games"></div>
        <dl class="opp-legend"></dl>
      </section>
      <section class="opp-record" aria-labelledby="opp-record-title" hidden></section>
      <details class="opp-method">
        <summary>How to read this</summary>
        <p>One observation per game. The decision count includes games where the team chose the champion in this phase or could still choose them at its last turn. A champion removed during the phase may have been open on an earlier turn.</p>
        <p>If opened without a champion, this view starts with the most frequent earlier choice among the champions still on the draft board, breaking ties alphabetically. Change any filter to explore another case.</p>
        <p>Availability follows patch rosters, prior Fearless picks and recorded draft turns. These counts describe earlier drafts. Player comfort, tournament disables and future choices are outside the evidence.</p>
        <p>Whole series enter the evidence window together with a six-hour buffer. Draft source <a href="https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08" target="_blank" rel="noreferrer">LoL-Draft v2026.08</a> · Leaguepedia · <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noreferrer">CC BY-SA 4.0</a>.</p>
      </details>
    </div>
  </section>`, true)
  const root = dialog.querySelector('.opportunity')
  const fields = Object.fromEntries([...root.querySelectorAll('select')].map(field => [field.name, field]))
  const feedback = root.querySelector('.opp-feedback')
  const result = root.querySelector('.opp-result')
  const strip = root.querySelector('.opp-strip')
  const record = root.querySelector('.opp-record')
  const cache = new Map()
  let report, rows, selectedId, request = 0
  let initial = !!seed.open
  fields.champion.value = champions.includes('Orianna') ? 'Orianna' : champions[0]
  fields.phase.value = '1'
  for (const [name, field] of Object.entries(fields)) {
    const value = String(seed[name] ?? field.value)
    if ([...field.options].some(option => option.value === value)) field.value = value
  }

  const getVerb = () => Number(fields.phase.value) % 2 ? 'Picked' : 'Banned'
  function inspect(id, moveFocus = false) {
    const row = rows.find(({game}) => game.id === id)
    selectedId = row?.game.id
    record.hidden = !row
    if (!row) return
    record.innerHTML = recordDetail({row, report, champion: fields.champion.value, verb: getVerb(), esc, M})
    strip.querySelectorAll('[data-opp-game]').forEach(button =>
      button.setAttribute('aria-pressed', String(Number(button.dataset.oppGame) === selectedId)))
    if (moveFocus) {
      record.querySelector('[data-opp-back]').hidden = false
      record.querySelector('h4').focus()
    }
  }

  function render() {
    const {champion, phase, game, seat} = fields
    if(initial) {
      initial=false
      const options = new Set(seed.open)
      const indices = report.games.flatMap((entry,i) => entry.game===Number(game.value) ? [i] : [])
      const count = name => indices.filter(i=>report.champions[name].history[i][0]==='chosen').length
      const ordered = champions.filter(name=>options.has(name)).map(name=>[name,count(name)]).sort((a,b)=>b[1]-a[1])
      if(ordered.length) champion.value=ordered[0][0]
    }
    const verb = getVerb()
    const scores = Object.fromEntries(Object.keys(states).map(state => [state, 0]))
    rows = []
    report.games.forEach((entry, index) => {
      if (entry.game !== Number(game.value) || (seat.value && entry.seat !== seat.value)) return
      const [state, turn, sourceGame] = report.champions[champion.value].history[index]
      rows.push({game: entry, state, turn, sourceGame})
      scores[state]++
    })
    const decisions = scores.chosen + scores.available
    const decisionCount = decisions ? `${scores.chosen}<i> / </i>${decisions}` : '—'
    const summary = `${scores.chosen} ${verb.toLowerCase()} · ${scores.available} passed · ${rows.length} ${rows.length===1?'draft':'drafts'}`
    feedback.textContent = summary
    feedback.className = 'opp-feedback opp-sr'
    result.hidden = false
    root.querySelector('.opp-headline').innerHTML = `<div class="opp-champion">
      ${portrait(champion.value)}
      <div><span class="opp-kicker">${esc(report.team)} · Game ${game.value} · ${phases[Number(phase.value)]}</span>
      <h3>${esc(champion.value)}</h3><span class="opp-context">${summary}</span></div>
    </div>
    <div class="opp-score"><b>${decisionCount}</b><span>${decisions ? verb + ' / comparable drafts' : 'No comparable drafts'}</span></div>`
    strip.innerHTML = rows.map(({game, state}) => {
      const label = `${gameLabel(game, esc)}, ${shortDate(game.at)}, ${stateLabel(state, verb)}`
      return `<button type="button" class="opp-game opp-${state}" data-opp-game="${game.id}"
        aria-label="${label}" aria-pressed="false" title="${label}">
        ${mark(state)}<span>${shortDate(game.at)}</span>
      </button>`
    }).join('') || '<p class="opp-empty">No recorded drafts match these filters.</p>'
    root.querySelector('.opp-legend').innerHTML = Object.keys(states).map(state => `
      <div class="opp-${state}"><dt><span class="opp-mark">${mark(state)}</span> ${stateLabel(state, verb)}</dt><dd>${scores[state]}</dd></div>
    `).join('')
    inspect(rows.find(({game}) => game.id === selectedId)?.game.id ??
      rows.find(row => row.state === 'available')?.game.id ?? rows[0]?.game.id)
  }

  async function load() {
    const token = ++request
    const bench = fields.bench.value
    const phase = Number(fields.phase.value)
    const key = bench + phase
    report = cache.get(key)
    if (report) { render(); return }
    feedback.className = 'opp-feedback'
    feedback.textContent = 'Reading earlier drafts…'
    result.hidden = true
    try {
      const response = await api('opportunity', {config, bench, phase})
      if (!root.isConnected || !dialog.open || token !== request) return
      cache.set(key, response)
      report = response
      render()
    } catch {
      if (token !== request || !root.isConnected || !dialog.open) return
      feedback.textContent = 'Draft history is unavailable.'
      const retry = document.createElement('button')
      retry.type = 'button'
      retry.textContent = 'Try again'
      retry.addEventListener('click', () => {
        fields.champion.focus()
        load()
      }, {once: true})
      feedback.append(' ', retry)
    }
  }

  root.addEventListener('change', event => {
    if(event.target===fields.champion)initial=false
    event.stopPropagation()
    if (event.target === fields.bench || event.target === fields.phase) {
      selectedId = undefined
      load()
    } else if (report) {
      selectedId = undefined
      render()
    }
  })
  root.addEventListener('click', event => {
    const button = event.target.closest('[data-opp-game]')
    if (button) inspect(Number(button.dataset.oppGame), true)
    if (event.target.closest('[data-opp-back]')) {
      strip.querySelector(`[data-opp-game="${selectedId}"]`)?.focus()
    }
  })
  load()
}
