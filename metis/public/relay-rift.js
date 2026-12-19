// Positions here are proposed decisions. No trajectories from the played
// match are mixed into the exercise. All views use the same landmarks.
import { canPin } from './relay-cross.js'
import { crossing, faces, pastFor } from './relay-recall.js'
import { atlas } from './map.js'
import { fifthCase } from './fifth-solver.js'
import {
  K,
  G,
  Z,
  champ,
  rule,
  lead,
  title,
  pair,
  format,
  phrase,
  num,
  count,
  next,
  back,
  chevron,
  plain,
  cta,
  link,
  cutoffs,
  modeTitle,
  sourceNames,
} from './relay-ui.js'
import { calls, flags, compare, matchSeat, same, usable } from './relay-budget.js'
import { chooseRows, lastFor } from './relay-tree.js'

export function pickCall(line, wanted, plan, keep = null, exact = null) {
  let best, rank
  for (const trial of line.trials)
    if (!wanted || trial.mode === wanted) {
      for (const [idx, seat] of trial.seats.entries()) {
        if (line.goal === 'react' && keep && !same(seat.mapping, keep.mapping)) continue
        if (exact && !matchSeat(seat, exact)) continue
        const uncovered = trial.lasts.filter((c) => !compare(trial, seat, line.enemies[c].tools, plan).cover)
        const preferred = keep && same(seat.mapping, keep.mapping)
        const five = seat.mapping
        const order = [
          Number(!usable(seat, plan)),
          Number(!!uncovered.length),
          Number(!preferred),
          uncovered.length,
          Number(five.Jungle !== Z),
          Number(five.Top !== 'Jax'),
          Number(five.Top !== (trial.mode === 'river' ? 'Gnar' : K)),
          Number(trial.mode === 'side' && seat.holder !== seat.mover),
          trial.id,
          idx,
        ]
        const i = rank ? order.findIndex((v, j) => rank[j] !== v) : 0
        if (!rank || (i !== -1 && order[i] < rank[i])) {
          best = { trial: trial.id, seat: idx }
          rank = order
        }
      }
    }
  return best
}
export function assignment(s) {
  if (!s.line?.trials.length) return null
  const d = s.line
  const t = chooseRows(d, s.trial).selected
  if (!t) return null
  const a = t.seats[s.seat] || t.seats[0]
  const outcomes = Object.fromEntries(t.lasts.map((n) => [n, compare(t, a, d.enemies[n].tools, s.plan)]))
  const lost = t.lasts.filter((n) => !outcomes[n].cover)
  const last = lastFor({ ...t, lost }, s.last)
  const tested = outcomes[last]
  const risk = d.enemies[last].tools
  const name = (c) => s.data.players.Cloud9[s.data.roles.findIndex((j) => a.mapping[j] === c)]
  const river = t.mode === 'river'
  return { d, t, a, last, lost, tested, risk, river, enemy: d.enemies[last], name, outcomes }
}

export function entryDrill(p) {
  if (!p.river || !fifthCase(p.d)) return null
  const { a, d, last, tested, lost, t } = p
  const { Top: top, Jungle: jungle } = a.mapping
  // Prefer the filmed Annie/jungle pairing, but never ask a follower
  // to start over a credited top. If fewer than two remain, test the
  // missing job explicitly rather than presenting it as a viable call.
  const nominal = ['Annie', jungle, top].filter((n) => t.tools.start.includes(n))
  if (nominal.length < 2) return null
  const active = nominal.filter((n) => tested.start.includes(n))
  if (!active.includes('Annie')) active.reverse()
  const diagnostic = active.length < 2
  const starters = (diagnostic ? nominal : active).slice(0, 2)
  const [lead, second] = starters.map(title)
  const held = 'Fix terrain, waves, vision, resources and cooldowns within each matched pair.'
  const setup =
    held +
    (d.third === 'Gnar' || d.fourth === 'Gnar' ? ' Keep Gnar’s form fixed.' : '') +
    ' ' +
    title(top) +
    ' joins before contact. Lulu holds protection for Yunara.' +
    (diagnostic
      ? ' With fewer than two starters, hold the fight. Use this drill to test the missing start.'
      : !starters.includes('Annie')
        ? ' Annie waits for the first engage.'
        : '')
  const screen = [d.third, d.fourth].includes('Skarner')
    ? 'Skarner can turn to screen for ' + title(last) + '.'
    : 'Liquid can use its front line to screen for ' + title(last) + '.'
  const first =
    lead +
    ' goes first. Require a visible defensive response from ' +
    title(last) +
    ' or the screen while ' +
    second +
    ' holds a separate angle. ' +
    screen +
    ' Check that Yunara can then enter safely.'
  const scout =
    second === 'Lillia'
      ? 'Require Swirlseed to land the mark and Lilting Lullaby to force a response before ' +
        lead +
        ' commits.'
      : 'Require ' + second + ' to force a response while ' + lead + ' holds the other angle.'
  const reverse = 'Reverse the order with the same setup. ' + scout + ' Check Yunara’s safe entry again.'
  const repeat =
    'Repeat both orders with Yunara ahead and ' +
    lead +
    ' and ' +
    second +
    ' behind. Return to the baseline resources and repeat both orders with Flash down on ' +
    lead +
    '.'
  const precedent =
    top === 'Jayce' && jungle === 'Wukong'
      ? 'The same five won for LYON and lost for Nongshim. At 15 minutes in the Nongshim loss, Yunara was +2,257 gold vs her role while Annie and Wukong were −1,137 combined. The public records leave first casts unknown.'
      : ''
  const stop =
    'If ' +
    lead +
    ' can only follow ' +
    second +
    ', count one entry path. Delay or give the objective if either order leaves Yunara without a safe entry.'
  const brief = diagnostic
    ? 'Only ' +
      (active.length ? title(active[0]) + ' can start' : 'a follow-up remains') +
      '. Hold the fight. Use the two trials below to test the missing start.'
    : lead +
      ' and ' +
      second +
      ' take turns starting. Require a visible answer and a safe way in for Yunara each time.'
  const coverage = t.lasts.length - lost.length + ' / ' + t.lasts.length
  const signal = !tested.eligible ? 'Assignment excluded' : 'Modeled coverage · ' + coverage
  const turns = [
    ['Setup', 'Match conditions', setup],
    [lead + ' first', 'Force a response', first],
    [second + ' first', 'Reverse the order', reverse],
  ]
  return { turns, repeat, precedent, stop, coverage, signal, starters, brief, diagnostic }
}

export function orderFor(ctx, p) {
  const { t, a, river, risk, name, tested } = p
  const cloud = a.mapping,
    solo = river ? cloud.Top : a.solo
  const stop = !tested.cover,
    go = river ? tested.start : tested.reset
  const drill = entryDrill(p)
  if (drill) return { turns: drill.turns, go, stop, signal: drill.signal }
  const ta = a.mover === 'Taliyah',
    shove = t.tools.reset.includes('Taliyah')
  const gnar = cloud.Top === 'Gnar'
  const second = go.includes(Z) && go.length === 2
  const siege = ['Wukong', G, 'Neeko'].every((n) => risk.start.includes(n))
  const provoke =
    go.length < 2
      ? 'Fewer than two starters. Test a different finish before committing five.'
      : go.includes('Jax') && second
        ? 'Send Jax from river brush. Make Liquid answer Counter Strike. Blaber waits on a separate angle.'
        : 'Use ' +
          title(go[0]) +
          ' to force a response. Keep ' +
          title(go[1]) +
          ' outside the first disengage.'
  const follow = second
    ? (risk.reset.includes(G) ? 'Let Gragas knock the first entry away. ' : 'Deny the first entry. ') +
      'Can Blaber start again with Grasping Roots before Yeon steps up?'
    : risk.reset.length
      ? 'Let ' +
        phrase(risk.reset) +
        ' deny the first entry. Demand a second angle before Yeon steps forward.'
      : 'Let Liquid turn on Yeon after a missed entry. Zero credited resets does not imply a safe fight.'
  const stress = siege
    ? 'Chain Neeko’s entry, Gragas’s cask and Wukong’s flank. Can both bot players still leave before a second Cyclone?'
    : (risk.start.length
        ? 'Chain the entries from ' + format(risk.start) + '. '
        : 'Have Liquid collapse on the back line. ') +
      (ta && shove && go.includes('Taliyah')
        ? 'Save Seismic Shove for the exit. '
        : 'Call the first exit. ') +
      'Keep ' +
      name(solo) +
      ' on the wave.'
  const secondArrival = crossing(p.d, p.last)
  const wall = faces(p.d, p.last, 'Poppy') && cloud.Mid === 'Taliyah'
  const turns = river
    ? [
        [
          'Gather',
          'Release top',
          gnar
            ? 'Frog calls his rage before leaving top. If Mega Gnar will expire before contact, delay the contest.'
            : 'Move the wave first. Frog joins the four at lower river. Call off the entry if top cannot arrive.',
        ],
        ['Contact', 'Start the fight', provoke],
        ['Reset', 'Test the second angle', follow],
      ]
    : [
        [
          'Wave',
          'Clear mid',
          title(name(a.holder)) +
            ' clears mid on ' +
            title(a.holder) +
            '. ' +
            name(solo) +
            ' stays top on ' +
            title(solo) +
            '. ' +
            (a.holder === a.mover
              ? 'Loki' === name(a.mover)
                ? 'Call the wave dead before Loki moves.'
                : 'The same player must leave second.'
              : 'Release ' + name(a.mover) + ' to cover the crossing.'),
        ],
        [
          'Crossing',
          'Protect the move',
          wall
            ? 'Have Poppy threaten Yeon from the side. Check her push into Weaver’s Wall before Loki casts. Keep a path back to mid.'
            : ta
              ? 'Move Loki toward river. Hold Seismic Shove if available. Cast Wall only if Yeon and CoreJJ can both retreat toward mid.'
              : name(a.mover) +
                ' moves toward river. Keep the retreat to mid open for Yeon and CoreJJ. No recall from ' +
                name(solo) +
                '.',
        ],
        [
          'Exit',
          'Keep the four alive',
          !tested.eligible
            ? 'This assignment is excluded. Use the coverage table to choose an alternative.'
            : stop
              ? 'Concede the objective and bring ' +
                name(solo) +
                ' back if Liquid can force. The four lack a covered retreat.'
              : secondArrival
                ? 'Bring K’Sante from bot after Poppy commits. CoreJJ calls both exits. Give up the crossing if either player is trapped.'
                : stress,
        ],
      ]
  const signal = !tested.eligible
    ? 'This assignment is excluded by the current practice settings.'
    : stop
      ? river
        ? 'Cloud9 fail the entry test.'
        : 'Cloud9 lack ' + count(risk.start.length - go.length, 'exit') + '.'
      : river
        ? 'Cloud9 pass the entry test.'
        : 'The four meet the exit count.'
  return { turns, go, stop, signal }
}

const gold = '#ffda8e',
  sky = '#9be4ff',
  coral = '#ff9284'
function plot(desk, step) {
  const { a, river, name, tested } = desk
  const drill = entryDrill(desk)
  const solo = river ? 'Frog' : name(a.solo)
  const label = river
    ? drill
      ? drill.turns[step][2]
      : 'Group five at the lower river. Test an initial engage and a follow-up.'
    : solo +
      ' stays top. ' +
      name(a.holder) +
      ' clears and ' +
      name(a.mover) +
      ' rotates. Four need a retreat to mid.'
  return {
    label: 'Proposed rehearsal. ' + label,
    draw: ({ q, line, middle, lower, mode, routePath }) => {
      const scale = mode ? 0.86 : 1
      const ink = (path, color, weight, extra = '') =>
        `<path d="${path}" stroke="${color}" fill="none" stroke-width="${weight * scale}" ${extra}/>`
      const draw = (pts, color, dim = false, dashed = false) => {
        const path = routePath(pts, mode)
        return `<g stroke-linejoin="round" stroke-linecap="round" opacity="${dim ? 0.5 : 1}">${ink(path, '#050d19ce', 16)}
    ${ink(path, color, 7, (dashed ? 'stroke-dasharray="13 14" ' : '') + 'marker-end="url(#rlArrow' + color.slice(1) + ')" class="rlCurrent"')}</g>`
      }
      const paths = [],
        marks = []
      const pin = (pt, tag, text, dx, dy, color, main = false) => {
        const [x, y] = q(pt),
          L = text.length * 18 + 40
        const off = dx < 0 ? -L : 0
        const h = mode ? 0.94 : 1
        const labelX = dx * (mode ? 0.8 : 1),
          labelY = mode && pt[1] > 121 ? Math.abs(dy) * 0.64 : dy
        return `<g transform="translate(${x} ${y}) scale(${h})" color="${color}" class="rlSpot ${main ? 'rlActiveSpot' : ''}">
     <path d="M0 0 L${labelX / 2} ${labelY} H${labelX}" stroke="#071221" stroke-width="7" fill="none"/>
     <path d="M0 0 L${labelX / 2} ${labelY} H${labelX}" stroke="currentColor" stroke-width="2.4" fill="none"/>
     <circle r="53" stroke="currentColor" stroke-width="2" fill="#02122299"/>
     <circle r="37" stroke="currentColor" stroke-width="4" fill="#0a1525"/>
     <text y="13" text-anchor="middle" fill="currentColor" class="rlCountText">${tag}</text>
     <g transform="translate(${labelX + off} ${labelY})">
      <rect x="0" y="-34" width="${L}" height="69" fill="#09111eef" stroke="currentColor" stroke-width="1.5"/>
      <text x="${L / 2}" y="11" text-anchor="middle" fill="currentColor" class="rlSpotText">${text}</text>
     </g></g>`
      }
      const north = [44, 138],
        mid = [70, 70],
        cross = [98, 54],
        exit = [64, 41]
      const entry = [120, 83],
        push = [63, 139],
        right = [115, 42],
        camp = [69, 59]
      if (drill) {
        const midAngle = [76, 64],
          jungleAngle = [76, 36],
          target = [100, 60]
        paths.push(
          draw([[26, 129], [45, 120], [53, 80], mid, [77, 59], [82, 49], cross], gold, step > 0),
          draw([midAngle, [85, 58], [91, 57], target], sky, step !== 1, step !== 1),
          draw([jungleAngle, [87, 40], [95, 48], target], sky, step !== 2, step !== 2),
        )
        if (step > 0) paths.push(draw([entry, [117, 70], [109, 59], target], coral))
        marks.push(
          pin(
            [32, 127],
            '↑',
            drill.starters.includes(a.mapping.Top) ? 'Rotate' : a.mapping.Top,
            -168,
            -138,
            gold,
            step === 0,
          ),
          pin(midAngle, step === 1 ? '1' : '·', drill.starters[0], -180, 76, sky, step === 1),
          pin(jungleAngle, step === 2 ? '1' : '·', drill.starters[1], -190, 173, sky, step === 2),
          pin([98, 40], step ? '2' : '·', 'Yunara', 179, 155, gold),
          pin(entry, '!', 'Liquid', 186, -139, coral),
        )
      } else if (river) {
        paths.push(draw([[26, 129], [45, 120], [53, 80], mid, [77, 59], [81, 52], cross], gold, step === 2))
        paths.push(draw([[35, 23], [49, 34], [75, 29], camp], sky, step === 2))
        if (step > 0) paths.push(draw([entry, [114, 58], [102, 59], cross], coral))
        if (step === 2) paths.push(draw([camp, [80, 57], [99, 65], right], sky, false, true))
        marks.push(
          pin([32, 127], '1', 'Frog', -168, -138, gold, step === 0),
          pin(cross, '5', 'Group', mode ? 209 : 160, step === 2 ? -133 : 153, gold, step === 1),
        )
        if (step > 0) marks.push(pin(entry, '!', 'Liquid', 186, -139, coral))
        marks.push(
          pin(
            step === 2 ? right : camp,
            '2',
            step === 2 ? 'Follow' : 'Second',
            step === 2 ? 170 : -167,
            181,
            sky,
            step === 2,
          ),
        )
      } else {
        const bad = tested.eligible && !tested.cover
        paths.push(draw([[17, 131], [23, 141], [50, 138], push], gold, step !== 0))
        paths.push(draw([[39, 40], [51, 51], [60, 61], mid], sky, step !== 0))
        if (step >= 1) paths.push(draw([mid, [80, 64], [86, 62], cross], sky, step === 2))
        if (step >= 2)
          paths.push(
            draw([entry, [113, 65], [107, 59], cross], coral),
            draw([cross, [86, 52], [71, 52], exit], bad ? coral : sky, false, true),
          )
        marks.push(pin(north, '1', solo, -166, -138, gold, step === 0))
        marks.push(pin(mid, '4', step === 0 ? 'Mid wave' : 'Mid', -208, mode ? 100 : 173, sky, step === 0))
        if (step === 0) marks.push(pin(cross, '→', 'Next', 164, 142, sky))
        if (step >= 1) marks.push(pin(cross, '→', name(a.mover), 177, 129, sky, step === 1))
        if (step >= 2) {
          marks.push(pin(entry, '!', 'Liquid', 184, -117, coral))
          marks.push(
            pin(
              exit,
              !tested.eligible ? '–' : bad ? '×' : '✓',
              !tested.eligible ? 'Untested' : bad ? 'Short' : 'Exit',
              104,
              203,
              bad ? coral : sky,
              true,
            ),
          )
        }
      }
      return `<defs>${[sky, gold, coral].map((c) => `<marker id="rlArrow${c.slice(1)}" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L12 6 0 12 3 6Z" fill="${c}"/></marker>`).join('')}</defs>
  ${paths.join('')}${marks.join('')}`
    },
  }
}
export function callControls(ctx, s, p) {
  return `<div class="rlCalls" role="group" aria-label="Cloud9’s plan">${calls
    .map((m) => {
      const choice = pickCall(p.d, m, s.plan, p.a)
      const c = choice && p.d.trials[choice.trial]
      const changed = !!choice && !same(c.seats[choice.seat].mapping, p.a.mapping)
      return `<button class="plain" data-do="rlMapMode" data-val="${m}" aria-pressed="${m === p.t.mode}" ${choice ? '' : 'disabled'}>${modeTitle[m]}${!choice ? ' · unavailable' : m !== p.t.mode && changed ? ' · change picks' : ''}</button>`
    })
    .join('')}</div>`
}

export function rift(ctx, s) {
  const p = assignment(s)
  if (!p)
    return `<div class="rlEmpty">${rule('No eligible assignments')}${lead('No <em>drill.</em>')}<p>Try another fourth pick or change the bans to get a pair that can play one of the two calls.</p>${cta(ctx, 'rlPage', 'Return to draft', 1)}</div>`
  const { d, t, a, last, river, risk, tested, lost, name } = p
  const { turns, go, stop, signal } = orderFor(ctx, p)
  const drill = entryDrill(p)
  const indexed = d.goal === 'react' && last === s.last && pastFor(s, last)?.annotated
  const wallTest = canPin(d, a.mapping, last)
  const idx = s.step
  const edits = river ? ['leap', 'follow', 'annie'] : ['shove', 'root']
  const heading = !tested.eligible
    ? 'Pick <em>again.</em>'
    : drill
      ? 'Who can <em>go first?</em>'
      : stop
        ? 'Call it <em>off.</em>'
        : river
          ? 'Bring <em>five.</em>'
          : t.tools.reset.includes('Taliyah')
            ? go.includes('Taliyah')
              ? 'Hold the <em>shove.</em>'
              : 'Leave <em>early.</em>'
            : 'Four <em>hold.</em>'
  const brief = river
    ? drill
      ? drill.brief
      : title(name(a.mapping.Top)) + ' leaves top. Force the first reset before Yeon commits to the fight.'
    : name(a.solo) +
      ' pushes top. ' +
      (a.holder === a.mover
        ? name(a.mover) + ' clears mid, then rotates.'
        : name(a.holder) + ' clears mid so ' + name(a.mover) + ' can move.') +
      ' Protect Yeon and CoreJJ.'
  const sides = river
    ? [count(go.length, 'start'), count(risk.reset.length, 'reset')]
    : [count(go.length, 'exit'), count(risk.start.length, 'engage')]
  const names = river ? t.tools.start : t.tools.reset
  const planned = edits.filter((key) =>
    names.includes({ shove: 'Taliyah', root: Z, leap: 'Jax', follow: Z, annie: 'Annie' }[key]),
  )
  const chips = planned
    .map(
      (k) =>
        `<button class="plain rlRisk" data-do="rlRisk" data-val="${k}" aria-pressed="${s.plan.tests.includes(k)}">${flags[k][0]}</button>`,
    )
    .join('')
  return `<section class="rlField">
  <div class="rlTrail">${drill ? plain(ctx, 'rlPage', back + ' The fifth pair', 9) : plain(ctx, 'rlPage', back + (d.goal === 'react' ? 'Last pick' : sourceNames[d.case]), d.goal === 'react' ? 4 : 1)}
   ${drill ? '' : callControls(ctx, s, p)}
   <div class="rlTrailEnd">${plain(ctx, 'rlMatch', 'Liquid · ' + pair([d.fourth, last]) + ' ' + chevron)}</div>
  </div>
  <div class="rlPlay">
    <div class="rlInstructions">
     ${rule('Scrim　 /　 ' + pair(t.pair))}
     ${lead(heading)}
     <p>${drill ? brief : !tested.eligible ? 'This assignment is excluded. Change the practice settings or find a different lineup.' : !stop ? brief : river ? 'Hold the entry. Check the first engage and Liquid’s answer before committing Yeon.' : 'Recall ' + name(a.solo) + ' from top or concede the objective. Avoid a four-player fight here.'}</p>
     <button data-do="rlMatch" class="plain rlVerdict ${stop ? 'failed' : ''}"><span><b>${sides[0]}</b><i>vs</i><b>${sides[1]}</b> ${chevron}</span><span>${drill ? drill.signal : tested.eligible ? (stop ? signal : t.lasts.length - lost.length + ' of ' + count(t.lasts.length, 'last pick') + ' covered') : 'Assignment excluded'}</span></button>
     <div class="rlAlter">${chips}${a.holder && t.seats.length > 1 ? plain(ctx, 'rlSeatMenu', 'Wave · ' + name(a.holder) + ' ' + chevron) : ''}</div>
     <div class="rlActions">${wallTest ? cta(ctx, 'rlWall', 'Test the wall') + plain(ctx, 'rlPage', 'Plan practice ' + next, 3) : cta(ctx, 'rlPage', 'Plan practice', 3) + (indexed ? plain(ctx, 'rlFilm', 'April tape ' + next) : a.mapping.Mid === 'Taliyah' ? plain(ctx, 'rlOctober', 'October tape ' + next) : plain(ctx, 'rlMatch', 'Roles & tools ' + next))}</div>
    </div>
    <div class="rlMap">
     <div class="rlAtlas">${atlas(null, 'blue', null, s.layer, '', plot(p, idx))}</div>
     <div class="rlFieldBar">
      <span>${plain(ctx, 'rlMaps', 'Map key ' + chevron)}</span>
      <div class="rlViews" role="group" aria-label="Terrain view">${['Relief', 'Riot map', 'Overhead'].map((n, i) => `<button class="plain" data-do="rlLayer" data-val="${i}" aria-pressed="${s.layer === i}">${n}</button>`).join('')}</div>
     </div>
    </div>
   </div>
   <div class="rlStages" role="group" aria-label="Practice sequence">${turns.map(([step, label, caption], i) => `<button class="plain rlMoment" data-do="rlStep" data-val="${i}" aria-pressed="${i === idx}"><span>${num(i + 1)}</span><span><b>${label}</b><span>${caption}</span></span></button>`).join('')}</div>
   <div class="rlKeyBottom">${plain(ctx, 'rlSettings', 'Practice assumptions · ' + (s.plan.tests.map((k) => flags[k][0]).join(' + ') || 'Default') + ' ' + chevron)}${plain(ctx, 'rlNotes', 'Record a rep ' + next)}</div>
 </section>`
}

export function matchDialog(ctx, s) {
  const { d, t, a, last, enemy, outcomes, river, risk, tested, lost } = assignment(s)
  const us = a.mapping,
    them = enemy.seats[0]
  const tools = river
    ? [
        ['Our starters', tested.start],
        ['Their resets', risk.reset],
        ['Our divers', tested.reach],
        ['Their front line', risk.anchor],
      ]
    : [
        ['Our exits', tested.reset],
        ['Their starters', risk.start],
      ]
  return `<div class="rlPaper">${rule(sourceNames[d.case] + '　 /　 ' + modeTitle[t.mode])}
  <h3>${pair(t.pair)} <em>into ${title(last)}.</em></h3>
  <div class="rlLineups">${s.data.roles.map((r, i) => `<div><span>${s.data.players.Cloud9[i]}</span>${champ(us[r])}<small>${r}</small>${champ(them[r])}<span>${s.data.players['Team Liquid'][i]}</span></div>`).join('')}</div>
  ${enemy.seats.length > 1 ? `<p>One of ${enemy.seats.length} legal Liquid assignments. The test counts their total tools in all five roles.</p>` : ''}
  ${tools.map(([n, arr]) => `<div class="rlProofRow"><span>${n}</span><b>${format(arr) || 'None'}</b></div>`).join('')}
  <p>${river ? 'Require two starters and area control, then more starts than resets or more divers than frontliners.' : 'The four need one exit for each opposing engage. The side laner cannot contribute.'} ${tested.eligible ? '' : 'This assignment is excluded. '}${fifthCase(d) ? 'In the scrim, a visible defensive response can be a retreat or defensive cooldown even when the model credits no reset.' : 'Only this position is tested. Real fights can involve repeated entries, missed spells and blocked retreats.'}</p>
  ${plain(ctx, 'rlSettings', 'Practice assumptions ' + chevron)}
  <h4>Liquid last · ${t.lasts.length - lost.length}/${t.lasts.length} covered</h4>
  <div class="rlMenuPairs">${t.lasts.map((n) => ctx.button('rlFinal', champ(n) + `<span>${outcomes[n].cover ? 'Covered' : 'Fails test'}</span>`, 'plain rlCell', n)).join('')}</div>
  <div class="rlActions">${plain(ctx, 'rlSeatMenu', 'Assignment ' + chevron)}${plain(ctx, 'rlPage', 'Draft tree ' + next, 1)}</div></div>`
}
export function seatsDialog(ctx, s) {
  const { a, t } = assignment(s)
  return `<div class="rlPaper">${rule(modeTitle[t.mode] + '　 /　 Cloud9')}
 <h3>${t.mode === 'river' ? 'Who <em>goes first?</em>' : 'Who <em>clears?</em>'}</h3>
 <p>${t.mode === 'river' ? 'Each lineup below has the same set of credited tools. Practice a second entry after Liquid’s first disengage.' : 'Lock the handoff before Liquid shows its last pick. A clear and a rotation by the same player must happen in sequence.'}</p>
 ${t.seats
   .map((r, i) => {
     const m = r.mapping
     const text = (c) => s.data.players.Cloud9[s.data.roles.findIndex((k) => m[k] === c)]
     return `<button class="plain rlAssignment" data-do="rlAssign" data-val="${i}" aria-pressed="${a === r}"><b>${r.holder ? text(r.holder) + ' clears · ' + text(r.mover) + ' moves' : format(t.tools.start) + ' can start'}</b>
   <span>${format(s.data.roles.map((j) => m[j]))}</span>
   <span>${!usable(r, s.plan) ? 'Excluded by practice settings' : r.solo ? text(r.solo) + ' stays on side' : 'Five to lower river'}</span></button>`
   })
   .join('')}
 ${plain(ctx, 'rlSettings', 'Change the practice test ' + next)}</div>`
}
export function october(ctx, s) {
  return `<div class="rlPaper">
 ${rule('Reviewed game　 /　 03 October 2026')}
 <h3>Leave a <em>way out.</em></h3>
 <p>Loki’s three Taliyah starts in our 2026 window were losses. Only the third was with Cloud9. In that game against LYON, Sheep Esports reports that his wall left Tactical and Vulcan isolated as Cloud9 committed toward Garen.</p>
 <div class="rlProofRow"><b>28:25</b><span>Tactical dies</span></div>
 <div class="rlProofRow"><b>29:25</b><span>LYON take Elder</span></div>
 <p>The timeline gives game clocks for a death and a neutral objective. It does not locate the wall cast or establish its effect. Different lineup, patch and fight.</p>
 <p>${link(cutoffs.elder, 'Match report')}　${link(cutoffs.timeline, 'Timeline')}　${link(cutoffs.vod, 'Riot game four')}</p>
 ${rule('Proposed drill')}<p>Before Loki casts, Yeon and CoreJJ each call a path back to mid. If either path is cut, wave off the commitment. Run again with the rotation delayed. Check the wall and the shove separately.</p>
 <div class="rlActions">${plain(ctx, 'rlStarts', 'Loki’s starts ' + next, 'Loki|Taliyah')}${plain(ctx, 'rlNotes', 'Record a rep ' + next)}</div></div>`
}
export function keyDialog(ctx, s) {
  const rehearsal = fifthCase(s?.line) && s.line.trials[s.trial]?.mode === 'river'
  return `<div class="rlPaper">${rule('Summoner’s Rift　 /　 Proposed rehearsal')}
 <h3>The map <em>key.</em></h3>
 <p>${rehearsal ? 'Blue shows the two possible starts. The dashed angle holds during the first contact. Gold shows the top rotation and Yunara’s entry point. Red marks Liquid. Select a stage to reverse the starts.' : 'Numbers show group size or a second entry. Gold is top’s instruction, blue the supporting movement. Red marks Liquid or an uncovered exit. Dashed lines show the follow-up. Select a stage to see its targets.'}</p>
 <p>Arrows connect proposed destinations. They do not trace a played match, guarantee a walkable route or simulate vision, spells, distance or travel time. The rehearsal assumes a Cloud9 blue-side setup at the lower river.</p>
 <p>Riot map uses the official ${link('https://ddragon.leagueoflegends.com/cdn/16.11.1/img/map/map11.png', 'Data Dragon Map 11')}. Relief and overhead show the same landmarks on our terrain illustration. See docs/ART.md for coordinates, attribution and projection checks.</p>
 <div class="rlActions">${['Relief', 'Riot map', 'Overhead'].map((v, i) => plain(ctx, 'rlLayer', v + next, i)).join('')}</div></div>`
}
