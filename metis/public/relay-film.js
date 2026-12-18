// The labels below index inspected moments of one public broadcast.
// Coordinates anchor a landmark, not a player. No observer footage,
// private telemetry, inferred vision or interpolated path is embedded.
import { asset } from './asset.js'
import { pastFor } from './relay-recall.js'
import {
  back,
  caps,
  champ,
  chevron,
  count,
  cta,
  icon,
  lead,
  link,
  next,
  num,
  plain,
  rule,
  title,
} from './relay-ui.js'

const vod = 'https://www.youtube.com/watch?v=Ay2SUAxvr8o&t='
const minutes = (t) => Math.floor(t / 60) + ':' + num(t % 60)
export const frames = [
  {
    at: 2199,
    clock: '27:01',
    tag: 'The turn',
    phrase: 'Into the<br><em>jungle.</em>',
    text: 'With Baron, Yeon and CoreJJ move off mid toward wolves. Contractz is on the other side of the wall.',
    ask: 'Can both get out if K’Sante arrives from bot?',
    groups: [
      ['bot', 105, 85, 35, 48],
      ['jg', 116.6, 86.8, 61, 27],
      ['midTrio', 99, 100, 28, 7],
    ],
  },
  {
    at: 2204,
    clock: '27:06',
    tag: 'First contact',
    phrase: 'Look<br><em>bot.</em>',
    text: 'Poppy and Neeko are already on the duo. Fudge’s K’Sante is still near the bot tower.',
    ask: 'What happens if they use both exits now?',
    groups: [
      ['bot', 110.4, 80.6, 51, 55],
      ['two', 107.6, 86.9, 32, 26],
      ['ks', 132, 81, 81, 35],
    ],
  },
  {
    at: 2209,
    clock: '27:11',
    tag: 'Second angle',
    phrase: 'Five<br><em>seconds.</em>',
    text: 'Zinie has killed Yeon. Fudge is beside CoreJJ at the lower exit. A stun label is visible over CoreJJ.',
    ask: 'Five seconds between frames. The stun’s source is unclear.',
    groups: [
      ['core', 109, 76, 30, 55],
      ['ks', 115.8, 74.8, 65, 51],
      ['first', 110, 82.5, 46, 32],
    ],
  },
  {
    at: 2214,
    clock: '27:16',
    tag: 'The exit',
    phrase: 'Both<br><em>down.</em>',
    text: 'Fudge kills CoreJJ. The top laner was away from the first contact, then at the exit.',
    ask: 'Liquid still won this game. Check the next contest.',
    groups: [
      ['duoOut', 112, 76.2, 57, 42],
      ['ks', 103.4, 75.2, 24, 45],
    ],
  },
  {
    at: 2430,
    clock: '30:52',
    tag: 'Side wave',
    phrase: 'Same five.<br><em>New wave.</em>',
    text: 'Morgan is hitting the bot inner tower. Josedeodo is already in Shopify’s jungle. Dragon is up.',
    ask: 'How early does the side laner need to leave?',
    groups: [
      ['jayce', 133, 81.4, 81, 21],
      ['jarvan', 114, 71.6, 48, 14],
      ['jg', 109, 61.6, 37, 48],
    ],
  },
  {
    at: 2440,
    clock: '31:02',
    tag: 'The join',
    phrase: 'Tower<br><em>gone.</em>',
    text: 'Morgan has reached the jungle edge. Quid is with Yeon and CoreJJ in the river. Fudge is by the pit.',
    ask: 'The wave has paid out. Now Morgan can join.',
    groups: [
      ['jayce', 125.2, 72, 77, 15],
      ['three', 107.7, 48.2, 56, 46],
      ['ks', 96, 52.5, 23, 41],
      ['jarvan', 113.2, 72.5, 45, 14],
    ],
  },
  {
    at: 2450,
    clock: '31:12',
    tag: 'Contact',
    phrase: 'Across<br><em>the wall.</em>',
    text: 'Morgan is now involved above the river wall. Contractz is closer to the dragon.',
    ask: 'Side pressure can end with the fifth player in the fight.',
    groups: [
      ['jayce', 106.2, 61.7, 52, 32],
      ['jg', 99, 49.2, 49, 54],
      ['contest', 96.2, 59.3, 22, 31],
    ],
  },
  {
    at: 2460,
    clock: '31:22',
    tag: 'The answer',
    phrase: 'CoreJJ<br><em>answers.</em>',
    text: 'This time the banner credits CoreJJ with killing Zinie. Liquid eventually win the game.',
    ask: 'Rehearse the crossing with a second threat from bot.',
    groups: [
      ['core', 98.1, 58.5, 42, 50],
      ['yeon', 90.6, 58.1, 15, 33],
      ['jayce', 99, 65.5, 39, 23],
    ],
  },
]
const people = {
  bot: ['Yeon + CoreJJ', 'tl', 'Xayah', 'Rakan'],
  midTrio: ['Mid tower', 'sr', 'Ezreal', 'Azir', 'Neeko'],
  jg: ['Contractz', 'sr', 'Poppy'],
  two: ['Contractz + Ceos', 'sr', 'Poppy', 'Neeko'],
  ks: ['Fudge', 'sr', "K'Sante"],
  core: ['CoreJJ', 'tl', 'Rakan'],
  yeon: ['Yeon', 'tl', 'Xayah'],
  duoOut: ['Both down', 'down', 'Xayah', 'Rakan'],
  first: ['Yeon down', 'down', 'Xayah'],
  jayce: ['Morgan', 'tl', 'Jayce'],
  jarvan: ['Josedeodo', 'tl', 'Jarvan IV'],
  three: ['Liquid trio', 'tl', 'Xayah', 'Rakan', 'Ryze'],
  contest: ['River fight', 'sr', "K'Sante", 'Azir'],
}
function scene(frame, layer, second) {
  // The two viewports are in hundreds of game units. Display the same
  // landmarks on the relief and on Riot's original minimap.
  const [left, north, span] = second ? [75.6, 89.7, 74] : [80, 111, 68]
  const high = span * 0.69
  const [west, top, size, h] = layer ? [-1.2, 149.8, 149.9, 151] : [0, 150, 150, 150]
  const x = ((west - left) / span) * 100,
    y = ((north - top) / high) * 100
  const base = asset(layer ? 'riot/map11.png' : 'survey.webp')
  const spots = frame.groups
    // Each group supplies one rough landmark in hundreds of game units,
    // then a typeset label position on the 100 × 69 plate.
    .map(([name, east, up, tx, ty]) => {
      const [caption, team, ...keys] = people[name]
      const a = ((east - left) / span) * 100,
        b = ((north - up) / span) * 100
      return `<svg class="rlCueLine ${team}" viewBox="0 0 100 69" aria-hidden="true"><path d="M${a} ${b} L${tx} ${ty}"/></svg>
    <div class="rlFilmPin ${team}" style="left:${a}%;top:${b / 0.69}%">${keys.map(icon).join('')}</div>
    <span class="rlFilmWho ${team}" style="left:${tx}%;top:${ty / 0.69}%">${caption}</span>`
    })
    .join('')
  return `<div class="rlFilmScreen ${layer ? 'rlFilmRiot' : ''}">
   <div class="rlFilmPrint"><img alt="" draggable="false" src="${base}" style="width:${(size * 100) / span}%;height:${(h * 100) / high}%;left:${x}%;top:${y}%"></div>
   <div class="rlFilmFret"></div>${spots}
   <span class="rlFilmTime">${frame.clock}</span>
   <span class="rlFilmCorner"><span>${second ? 'Lower river' : 'Blue jungle'} <i> / </i> SR</span><small>Approx. zones</small></span>
  </div>`
}
function summary(ctx, s, result) {
  const { hits, top, targets } = result
  const r = top.overlap
  const roles = s.data.roles
  const columns = roles.map((role, i) => `<div>${caps(role)}${champ(top.target[i])}</div>`).join('')
  const bars = hits.map(
    (amount, i) =>
      `<div class="rlExposureBin"><span>${i} / 5</span><div><span style="width:${(amount / Math.max(...hits)) * 100}%"></span></div><b>${amount}</b></div>`,
  )
  return `${rule('Recorded　 /　 2026')}
    <h3>${r} of 5 <em>picks.</em></h3>
    <p>Search every game Yeon and CoreJJ started together in the public window. How many opposing champions match this Liquid draft in the same roles?</p>
    <div class="rlEchoTeam">${columns}</div>
    <div class="rlExposure">${bars.reverse().join('')}</div>
    <p>${count(hits[r], 'game')} with ${r} matching picks. ${hits[5] ? 'There is an exact lineup match.' : 'None match all five.'} ${targets.length > 1 ? 'We test each of ' + targets.length + ' possible role assignments separately. Each map gets its best single comparison. The closest one is shown above.' : ''} The score ignores the champions played by the duo, their allies, the patch and the result.</p>`
}
export function historyOfPair(ctx, s, filter = '') {
  const result = pastFor(s, s.last)
  if (!result) return `<div class="rlPaper"><p>Choose a last pick to compare its roles.</p></div>`
  const { matches, hits, top, annotated } = result
  const select = filter === '' ? top.overlap : Number(filter)
  const selected = matches.filter((row) => row.overlap === select)
  const row = ({ g, equal, target }) => `<details class="rlGameFacing">
   <summary><span>${g.day} · ${g.league} · G${g.game}<b>${g.away.team}</b></span>
     <span>${g.away.roles.map(([, n], i) => `<span title="${title(n)}" class="${equal[i] ? 'same' : 'diff'}">${icon(n)}</span>`).join('')}</span>${chevron}</summary>
   <p>${g.home.team} · ${g.home.won ? 'Win' : 'Loss'} on patch ${g.patch} (data version). Yeon on ${title(g.home.roles[3][1])}, CoreJJ on ${title(g.home.roles[4][1])}.</p>
   ${g.away.roles.map(([player, n], i) => `<div class="rlEchoRow"><span>${s.data.roles[i]}</span><span>${player}</span>${champ(n)}<b>${equal[i] ? 'Match' : 'vs ' + title(target[i])}</b></div>`).join('')}
   <p>Reference ${g.ref}</p>
  </details>`
  return `<div class="rlPaper">${summary(ctx, s, result)}
   ${annotated ? `<div class="rlActions">${cta(ctx, 'rlFilm', 'April film notes')}</div>` : ''}
   <h4>Matching roles　 /　 ${count(selected.length, 'map')}</h4>
   <div class="rlRoleFilters">${hits
     .map(
       (n, i) =>
         `<button class="plain" data-do="rlOpponents" data-val="${i}" aria-pressed="${i === select}" ${n ? '' : 'disabled'}>${i} / 5</button>`,
     )
     .reverse()
     .join('')}</div>
   ${selected.map(row).join('')}
   <p>${link('https://chaincc.lol/free/data', 'ChainCC')} · ${count(matches.length, 'joint start')}. Each recorded game counts once. Recent games appear first within ties. The results cannot predict the new team’s execution.</p>
  </div>`
}
export function filmNotes(ctx, s) {
  const result = pastFor(s, s.last)
  if (!result?.annotated) return historyOfPair(ctx, s)
  const { g, target, equal } = result.annotated
  const mismatches = g.away.roles.flatMap(([who, c], i) =>
    equal[i] ? [] : [who + ' played ' + title(c) + ' instead of ' + title(target[i]) + '.'],
  )
  return `<div class="rlPaper">${rule('Film comparison　 /　 11 April 2026')}<h3>The <em>other</em> jerseys.</h3>
   <p>Yeon and CoreJJ were on Team Liquid, playing Xayah and Rakan. They won game two against Shopify Rebellion. ${mismatches.join(' ')}</p>
   <div class="rlEchoHead"><span>Role</span><span>Liquid</span><span>Shopify</span></div>
   ${s.data.roles.map((r, i) => `<div class="rlEchoHead"><span>${r}</span>${[g.home, g.away].map((side) => `<span><small>${side.roles[i][0]}</small>${champ(side.roles[i][1])}</span>`).join('')}</div>`).join('')}
   <p>Read the labels at the game clocks on the ${link(vod + '2199s', 'LCS broadcast')}. Markers group champions near a landmark at separate instants. Their positions are approximate. They cannot tell us team vision, a cast order, the voice call or a path between frames.</p>
   <p>Five seconds separates two views. This is no estimate of K’Sante’s travel time. Patch, champions, gold, players and map state differ from our proposed test. At ${link(vod + '1612s', '17:14 game time')} Fudge was already in the Herald contest. In the later dragon fight Morgan comes off the side wave. Neither is a controlled comparison.</p>
   <p>${link('https://gol.gg/game/stats/76142/page-timeline/', 'Event log')}　·　${link('https://www.youtube.com/watch?v=Ay2SUAxvr8o', 'LoLeventvods')}　·　${link('https://chaincc.lol/free/data', 'Match data')}</p>
   <div class="rlActions">${plain(ctx, 'rlOpponents', 'All opposing fives ' + next)}</div>
  </div>`
}

export function film(ctx, s) {
  const result = pastFor(s, s.last)
  if (!result?.annotated)
    return `<section class="rlEmpty">${rule('Comparison')}${lead('No indexed <em>film.</em>')}<p>The draft changed. Compare this lineup with the public sample.</p><div class="rlActions">${cta(ctx, 'rlPage', 'Last pick', 4)}${plain(ctx, 'rlOpponents', 'See prior lineups ' + next)}</div></section>`
  const frame = frames[s.clip],
    end = s.clip === frames.length - 1
  const elapsed = end ? 0 : frames[s.clip + 1].at - frame.at
  const more = elapsed > 10 ? 'See the next fight' : 'Advance ' + elapsed + 's'
  const chart = result.annotated
  const timecode = link(vod + frame.at + 's', 'Watch ' + minutes(frame.at))
  const answer = () => cta(ctx, 'rlOnMap', 'Test the call')
  return `<section class="rlFootage">
   <div class="rlTrail">${plain(ctx, 'rlPage', back + ' Last pick', 4)}
     ${plain(ctx, 'rlOpponents', chart.overlap + ' picks match　/　' + result.matches.length + ' games ' + chevron)}
     <div class="rlTrailEnd">${plain(ctx, 'rlFilmNotes', 'Who played? ' + chevron)}</div>
   </div>
   <div class="rlFilmBoard">
    <div class="rlFilmCopy">
     ${rule('Game 02　 /　 ' + frame.clock)}
     <div aria-live="polite" aria-atomic="true">
      ${lead(frame.phrase)}<p>${frame.text}</p><p class="rlFilmAsk">${frame.ask}</p>
     </div>
     <div class="rlTimeActions">${end ? answer() : cta(ctx, 'rlAdvanceFilm', more)}${end ? plain(ctx, 'rlClip', 'Start over ' + next, '0') : plain(ctx, 'rlOnMap', 'On the Rift ' + next)}</div>
     <div class="rlTimeModel">${timecode}${plain(ctx, 'rlFilmNotes', 'Read the evidence ' + chevron)}</div>
    </div>
    <div class="rlFilmAtlas">
     ${scene(frame, s.clipMap, s.clip >= 4)}
     <div class="rlFilmKey"><div><span>Liquid</span><span>Shopify</span><span>Approx. zones</span></div>
     <div class="rlViews" role="group" aria-label="Film map">
      ${['Survey', 'Riot map'].map((t, i) => `<button class="plain" data-do="rlClipMap" data-val="${i}" aria-pressed="${s.clipMap === i}">${t}</button>`).join('')}
     </div></div>
    </div>
   </div>
   <div class="rlFilmReel" role="group" aria-label="Broadcast observations">
    ${frames.map((m, i) => `<button class="plain" aria-pressed="${s.clip === i}" data-do="rlClip" data-val="${i}"><span>${m.clock}</span><b>${m.tag}</b></button>`).join('')}
   </div>
   <div class="rlFilmBase">${plain(ctx, 'rlFilmNotes', 'Observer notes · Game time ' + chevron)}<span>${s.clip >= 4 ? 'Lower river · Shopify’s blue quadrant' : 'After Baron · Shopify’s blue quadrant'}</span></div>
  </section>`
}
