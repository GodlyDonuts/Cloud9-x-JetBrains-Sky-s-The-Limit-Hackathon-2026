import { link } from './proof.js'
import { portrait } from './map.js'

export const eventName = (k) => (k === 'DCGI' ? 'DCGI' : 'Worlds')
export const names = {
  'Karmine Corp': 'KC',
  Cloud9: 'C9',
  'MVK Esports': 'MVK',
  'G2 Esports': 'G2',
  'Team Liquid': 'TL',
  'Team Secret Whales': 'TSW',
  'Bilibili Gaming': 'BLG',
  'Dplus Kia': 'DK',
  'RED Canids': 'RED',
  'Hanwha Life Esports': 'HLE',
  'CTBC Flying Oyster': 'CFO',
  'JD Gaming': 'JDG',
  'GAM Esports': 'GAM',
  'Team Vitality': 'VIT',
  'Natus Vincere': 'NAVI',
  'Top Esports': 'TES',
  'Movistar KOI': 'MKOI',
  'HANJIN BRION': 'BRO',
  'Invictus Gaming': 'IG',
  'BNK FEARX': 'BFX',
  'LGD Gaming': 'LGD',
  'Shopify Rebellion': 'SR',
  "Anyone's Legend": 'AL',
  FlyQuest: 'FLY',
  'Team WE': 'WE',
}
export const club = (k) => names[k] || k
export const person = (c) => `<span class="rtChamp">${portrait(c)}${c}</span>`
export const selection = (k) => (k === 0 ? 'First' : 'Second')
const method = {
  series: 'History + series bans',
  history: 'History alone',
  prior_ban: 'Last bans → presence',
  ban_history: 'Last bans → history',
  merged: 'Any opening ban flag',
  second_history: 'Second seat → history',
  second_presence: 'Second seat → presence',
  presence: 'Recent picks and bans',
  openers: 'Recent picks',
}
const signed = (x) => (x > 0 ? '+' : '') + (100 * x).toFixed(1).replace('-', '−')
const ratio = ([n, d]) => `${n}/${d}`
const pct = ([n, d]) => (d ? ((100 * n) / d).toFixed(1) + '%' : '—')
const interval = (bounds) => bounds.map(signed).join(' to ')
export function study(a, d, answer, button) {
  const { counts, intervals, interpretation: i, coverage, verdict } = a
  const n = counts.all.decisions,
    h = counts.all.hits,
    delta = counts.all.differences.history
  const m = i.all
  const groups = [
    ['all', 'All'],
    ['DCGI', 'DCGI'],
    ['WLDs', 'Worlds'],
    ['first', '1st'],
    ['second', '2nd'],
  ]
  const breakdown = `<div class="rtTable"><table><caption>Hits with one name per team</caption>
      <thead><tr><th scope="col">Method</th>${groups.map(([k, label]) => `<th scope="col">${label}<small> / ${counts[k].decisions}</small></th>`).join('')}</tr></thead>
      <tbody>${Object.entries(method)
        .map(
          ([k, label]) =>
            `<tr class="${k === 'series' ? 'rtGold' : ''}"><th scope="row">${label}</th>${groups.map(([g]) => `<td>${counts[g].hits[k]}</td>`).join('')}</tr>`,
        )
        .join('')}</tbody>
    </table></div>`
  const example = `<div class="rtTable"><table><caption>${club(d.club)} · Game ${d.game} · ${selection(d.seat)} selection</caption>
        <thead><tr><th scope="col">Method</th><th scope="col">One name</th>${answer ? '<th scope="col">Result</th>' : ''}</tr></thead>
        <tbody>${Object.entries(method)
          .map(
            ([k, label]) => `<tr><th scope="row">${label}</th><td>${person(d.warnings[k][0])}</td>
        ${answer ? `<td>${answer.hits[k] ? 'Hit' : 'Miss'}</td>` : ''}</tr>`,
          )
          .join('')}</tbody></table></div>`
  return `<section class="rtDossier">
      <div class="eyebrow">Two events　·　${counts.all.series} series　·　${n} calls</div>
      <h3>${verdict.primary ? 'Primary test passed.' : 'The simple rule tied.'}</h3>
      <p>One warning per team after six bans. A hit means that team chose the named champion in its first three picks. Both sides count. The first team can secure a champion immediately.</p>
      ${breakdown}
      <p>History with series bans got ${h.series}. A simple filter got ${h.prior_ban} by checking the last six opening bans first, then breaking ties by recent pick and ban counts. Use historical rank for ties and it got <b>${h.ban_history}</b>. Neither test of superiority passed.</p>
      <p>Of ${delta.changed} changes from history alone, ${delta.gain} fixed a miss and ${delta.harm} spoiled a hit. The difference was <b>${signed(delta.net / n)} points</b> (95% interval ${interval(intervals.history)}). Compared with last bans then historical rank it was ${signed((h.series - h.ban_history) / n)} (${interval(intervals.ban_history)}).</p>
      ${example}
      <h3>Who spent the ban?</h3>
      <p>Take a champion banned in the previous opening phase and free again. How often does the current first team take them in its first three?</p>
      <div class="rtRatio">${[
        ['previous_second', 'Last banned by 2nd'],
        ['previous_first', 'Last banned by 1st'],
      ]
        .map(([k, t]) => `<span>${t}<strong>${pct(m.all[k])}</strong>${ratio(m.all[k])} opportunities</span>`)
        .join('')}</div>
      <p>The raw gap is ${signed(m.all.gap)} points. Match on champion and event and it shrinks to <b>${signed(m.adjusted_gap)}</b>. Just ${m.matched_strata} of ${m.strata} groups support that check, covering ${m.matched_opportunities} of ${m.opportunities} opportunities. Popular champions could explain much of this difference. We cannot infer a coach’s intent.</p>
      <h3>What the replay knew</h3>
      <p>The rankers learned from 2,582 earlier team decisions across six domestic leagues. At each event we updated counts with previous series from earlier UTC days in that event, allowing six hours from the last start. We held weights fixed. History covers 14 and 56 days, including pick order, team, patch and league. The series ranker also sees which team banned a champion, when, and whether first selection changed.</p>
      <p>Worlds provided ${coverage.international.WLDs.later} of ${coverage.international.WLDs.indexed_later} later games. The Demacia Cup Global Invitational (DCGI) provided ${coverage.international.DCGI.later} of ${coverage.international.DCGI.indexed_later}. Missing bans excluded entire series. ${counts.all.unsupported_picks} pick outside the ranking pool stayed a miss. The same teams and patch can appear repeatedly. Uncertainty uses ${intervals.replicates.toLocaleString('en-US')} resamples of entire series within event.</p>
      <p>The featured pair shows the biggest upward move on a corrected call and on a new miss. The selection rule and prediction digest were recorded before scoring. This is a retrospective replay on corrected records. No live prediction, series win forecast or staff endorsement.</p>
      <p>See <code>docs/RELEASE.md</code> for every rule and reproduction command. Adapted from ${link(a.source, 'ChainCC 2026')} under ${link('https://creativecommons.org/licenses/by/4.0/', 'CC BY 4.0')}. Images from Riot Data Dragon.</p>
      <div class="row">${button('rtExport', 'Save study results')}${button('rtMenu', 'Browse all decisions', 'plain')}</div>
    </section>`
}

export function credits(r) {
  if (r.example === 'gain')
    return `<p class="rtWatch">Verify on the official broadcast　${link('https://www.youtube.com/watch?v=iFmz2yFuQbw&t=7750s', 'Game 1 bans')}　${link('https://www.youtube.com/watch?v=iFmz2yFuQbw&t=11370s', 'Before picks')}　${link('https://www.youtube.com/watch?v=iFmz2yFuQbw&t=11400s', 'First reply')}</p>`
  if (r.example === 'loss')
    return `<p class="rtWatch">Check the record　${link('https://leaguerecords.com/championships/worlds/2026/2/2', 'Game 2 bans')}　${link('https://leaguerecords.com/championships/worlds/2026/2/3', 'Game 3 teams')}　${link('https://gol.gg/game/stats/83595/page-game/', 'First selection')}</p>`
  return ''
}
