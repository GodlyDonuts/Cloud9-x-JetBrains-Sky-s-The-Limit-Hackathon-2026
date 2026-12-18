const modes = {
  reference: 'Four leagues',
  lcs: 'LCS',
  playerTeam: 'Player + team',
}

const roles = {top: 'Top', jng: 'Jungle', mid: 'Mid', bot: 'Bot', sup: 'Support'}
const names = {apa: 'APA', thanatos: 'Thanatos', blaber: 'Blaber', zven: 'Zven', morgan: 'Morgan', quid: 'Quid'}
const percent = value => value == null ? '—' : value.toFixed(1) + '%'
const points = value => Math.abs(value).toFixed(2) + ' pp'
const count = value => value === 1 ? '1 series' : value + ' series'

function evidenceButton(button, action, label, id, selected) {
  return button(action, label, selected ? 'active' : '', id)
    .replace('<button ', '<button aria-pressed="' + selected + '" ')
}

function maximum(values) {
  return Math.max(...values.map(Math.abs))
}

function verdict(card, id, gate) {
  if (id === 'wukong-pantheon' && card.playerComparisonVerified) {
    const [first, second] = card.champions.map(champion => card.samples[champion].playerTeam)
    const gap = maximum(first.early.map((value, index) => value - second.early[index]))
    return {
      heading: 'Test one jungle budget for both picks.',
      detail: `Blaber’s observed averages were within ${points(gap)} across all six measures. Use the scrim to check whether each pick executes its branch with that budget.`,
      tone: 'close',
    }
  }
  if (id === 'malphite-ksante') {
    const gap = card.gaps?.reference?.raw?.[4]
    const [first, second] = card.champions.map(champion => card.samples[champion].playerTeam)
    const direct = first.early && second.early ? first.early[4] - second.early[4] : null
    return {
      heading: 'Keep Malphite’s budget open.',
      detail: gap == null || direct == null ? 'There is too little direct evidence for the same budget.'
        : `Malphite took ${points(gap)} less of team XP gained from 10 to 15 across the four leagues. Thanatos’s gap was ${points(direct)} with only ${count(first.series)} on Malphite.`,
      tone: 'caution',
    }
  }
  if (id.startsWith('jax-')) {
    const gap = card.gaps?.reference?.raw?.[5]
    const [first, second] = card.champions.map(champion => card.samples[champion].lcs)
    const domestic = first.early && second.early ? first.early[5] - second.early[5] : null
    return {
      heading: 'Give Jax a separate practice check.',
      detail: gap == null || domestic == null ? 'Review the domestic resource demand before transferring this plan.'
        : `Jax took ${points(domestic)} less team CS from 10 to 15 in LCS, versus ${points(gap)} less across the four leagues. There are no prior Thanatos Jax series here.`,
      tone: 'caution',
    }
  }
  if (id === 'yunara-bot') {
    const {reference, playerTeam} = card.samples.Yunara
    return {
      heading: 'Check Yunara’s five-minute gold budget.',
      detail: `Zven averaged ${percent(playerTeam.early?.[3])} of team gold gained from 10 to 15. The four-league average was ${percent(reference.early?.[3])}.`,
      tone: 'neutral',
    }
  }
  const {reference, playerTeam} = card.samples[card.champions[0]]
  return {
    heading: gate.playerTeamSeries > playerTeam.series ? 'The player sample is thin.' : 'Review this role’s resource budget.',
    detail: `The reference has ${count(reference.series)}. ${names[card.player] || card.player} has ${count(playerTeam.series)} with ${card.team} at this cutoff.`,
    tone: gate.playerTeamSeries > playerTeam.series ? 'caution' : 'neutral',
  }
}

function plot({esc}, dimensions, card, mode) {
  const samples = card.champions.map(champion => card.samples[champion][mode])
  const rows = [
    ['At 10 minutes', 'Share accumulated by minute 10', [0, 1, 2]],
    ['Minutes 10–15', 'Share gained in the next five minutes', [3, 4, 5]],
  ]
  const width = value => Math.min(100, (value || 0) / 35 * 100).toFixed(2)
  const values = (index, label) => samples.map((sample, seriesIndex) => {
    const value = sample.early?.[index]
    return `<div class="rv-readout rv-series-${seriesIndex}">
      <span class="rv-meter" aria-hidden="true">${value != null ? `<i style="width:${width(value)}%"></i>` : ''}</span>
      <span aria-label="${esc(card.champions[seriesIndex])} ${esc(label)} ${value == null ? 'unavailable' : percent(value)}">${percent(value)}</span>
    </div>`
  }).join('')
  return `<div class="rv-plot">
    <div class="rv-plothead"><span>Team shares · pp = percentage points</span><span>0–35% scale</span></div>
    <div class="rv-legend">${card.champions.map((champion, index) => `<div class="rv-series-${index}"><i aria-hidden="true"></i><strong>${esc(champion)}</strong><span>${count(samples[index].series)}</span></div>`).join('')}</div>
    ${rows.map(([title, help, indices]) => `<section class="rv-period" aria-label="${help}">
      <h4>${title}</h4>
      ${indices.map((index, slot) => `<div class="rv-metric" style="--rv-count:${samples.length}"><span>${['Gold', 'XP', 'CS'][slot]}</span>${values(index, dimensions[index].label)}</div>`).join('')}
    </section>`).join('')}
    ${samples.some(sample => !sample.early) ? '<p>A dash means no usable prior games in this view.</p>' : ''}
  </div>`
}

function validation(resources, snap) {
  const {champion, neighbors} = snap.validation
  const model = champion.all.mae
  const donors = neighbors.all.mae
  const score = value => value == null ? '—' : value.toFixed(3)
  return `<details class="rv-validation">
    <summary>Historical test and limits</summary>
    <p>Prior-only estimates tested on ${count(champion.all.series)} of later LCS play. Lower error is better. ${resources.gate.championPredictive?'Champion adjustment met both windows’ criteria.':'Champion adjustment missed the combined test across both windows.'}</p>
    <dl>
      <div><dt>Role mean</dt><dd>${score(model.role)} pp</dd></div>
      <div><dt>Player baseline</dt><dd>${score(model.player)} pp</dd></div>
      <div><dt>Player + champion</dt><dd>${score(model.champion)} pp</dd></div>
      <div><dt>Same-role resource neighbor</dt><dd>${score(donors.resourceNeighbor)} pp</dd></div>
      <div><dt>Same-role kit neighbor</dt><dd>${score(donors.kitNeighbor)} pp</dd></div>
    </dl>
    <p>${resources.gate.neighborPredictive ? 'Neighbor error met the registered threshold across both windows.' : 'Neighbor ranking fell short of the prediction threshold across the two windows.'} Champion selection, matchups, team strategy and feed coverage can change observed shares. These shares contain no movement or lane-assignment data.</p>
    <a href="${resources.provenance.source_page}" target="_blank" rel="noopener noreferrer">ChainCC data · CC BY 4.0 ↗</a>
  </details>`
}

export function resourceView(ctx, resources, date, cardId, mode = 'reference') {
  const {button, esc} = ctx
  if (!resources) return '<p>Opening prior resource evidence…</p>'
  const cutoff = Object.keys(resources.snapshots).filter(key => key <= (date || '')).sort().at(-1)
  if (!cutoff) return '<p>The earliest resource snapshot was frozen on 13 June 2026. Choose a later replay to compare prior resources.</p>'
  const snap = resources.snapshots[cutoff]
  const preferred = cutoff === '2026-06-13' ? 'wukong-pantheon' : 'jax-ambessa'
  const id = Object.hasOwn(snap.cards, cardId) ? cardId : preferred
  const card = snap.cards[id]
  const scopeMode = Object.hasOwn(modes, mode) ? mode : 'reference'
  const statement = verdict(card, id, resources.gate)
  const person = names[card.player] || card.player
  const selectedDate = new Date(cutoff + 'T00:00:00Z').toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
  })
  const pilot = card.champions.map(champion => card.samples[champion].playerTeam.series)
  const pilotLabel = card.champions.map((champion, i) => `${esc(champion)} ${pilot[i]}`).join(' · ')
  const adjusted = card.gaps?.reference?.controlled
  const excluded = card.gaps?.withoutCloud9?.controlled
  const sensitivity = card.broadSupported && adjusted && excluded
    ? `Largest adjusted gap ${points(maximum(adjusted))}, or ${points(maximum(excluded))} with Cloud9 excluded.`
    : card.champions.length === 2
      ? `Reference gate requires ${resources.gate.referenceSeries} series and ${resources.gate.referenceOrganizations} organizations per champion, including when Cloud9 is excluded.`
      : ''
  return `<div class="resourceView">
    <div class="rv-meta"><span>${esc(card.team)} / ${esc(person)} / ${roles[card.role]}</span><span>Prior to ${selectedDate}</span></div>
    <div class="rv-cards" role="group" aria-label="Resource comparisons">
      ${Object.entries(snap.cards).map(([key, entry]) => evidenceButton(
        button, 'resourceCard', esc(entry.champions.join(' / ') + (entry.champions.length === 1 ? ' ' + roles[entry.role] : '')), key, key === id
      )).join('')}
    </div>
    <section class="rv-decision rv-${statement.tone}">
      <h3>${esc(statement.heading)}</h3><p>${esc(statement.detail)}</p>
    </section>
    <div class="rv-modes" role="group" aria-label="Evidence population">
      ${Object.entries(modes).map(([key, label]) => evidenceButton(button, 'resourceMode', label, key, key === scopeMode)).join('')}
    </div>
    ${plot(ctx, resources.dimensions, card, scopeMode)}
    <div class="rv-support"><div><strong>${esc(person)} · prior series</strong><span>${pilotLabel}</span></div>
      ${sensitivity ? `<p>${esc(sensitivity)}</p>` : ''}
      ${scopeMode === 'reference' ? '<p>Prior stage play from LCS, LEC, LCK and LPL.</p>' : ''}
    </div>
    ${validation(resources, snap)}
  </div>`
}
