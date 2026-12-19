import { startFifth, adjustFifth, normalize, replay } from './fifth-play.js'
import { fifthView } from './relay-fifth.js'
import { inspectFifth } from './fifth-notes.js'
import { fifthCase } from './fifth-solver.js'
import { wall, bindWall, adjustWall, wallProof, wallTrial } from './relay-wall.js'
import { canPin, presetPin } from './relay-cross.js'
import { changePressure } from './relay-pressure.js'
import { pressure, counterPick, targets, counterProof } from './relay-counter.js'
import { film, filmNotes, historyOfPair } from './relay-film.js'
import { clockCase, exampleClock, decisionClock } from './relay-clock.js'
import {
  previewOrders,
  timepiece,
  namedBans,
  scriptProof,
  clockRules,
  rationale,
  pattern,
} from './relay-time.js'
import { rehearsal, drillSettings, drillHand, drillScore, drillText, drillPaper } from './relay-drills.js'
import { feature, isStudy, resolve, select } from './relay-response.js'
import { lastPick, proof, clockDialog, observedLast } from './relay-last.js'
import { tree, banDialog, pickDialog, trialsDialog, detailDialog, chooseRows } from './relay-tree.js'
import {
  tests,
  pivotsDialog,
  boardDialog,
  position,
  playerDialog,
  startsDialog,
  nodeDialog,
} from './relay-notes.js'
import { gallery } from './riot/gallery.js'
import { record, repDialog, journal, journalText, handoff, planText, paper } from './relay-record.js'
import { route, currentHash, recover, install } from './relay-route.js'
import { prep, current, tryCard, settingsDialog, scoreDialog, cellDialog } from './relay-prep.js'
import { wheel, previewOrbit } from './relay-wheel.js'
import { rift, assignment, pickCall, matchDialog, seatsDialog, october, keyDialog } from './relay-rift.js'
import { blank, witness, unit, usable } from './relay-budget.js'
import { A, G, scenes, rule, champ, pair, title, cta, plain, next, chevron, redo } from './relay-ui.js'

const cleanTrial = { call: 'open', trial: null, seat: 0, last: null, detail: false, step: 0 }
const newDesk = () => ({
  data: null,
  scene: 'flex',
  moves: [],
  page: 0,
  phase: 'early',
  target: 'Pantheon',
  fixed: false,
  intent: 'reserve',
  reverse: false,
  clip: 0,
  clipMap: 0,
  wall: null,
  fifth: startFifth(),
  spin: null,
  line: null,
  gallery,
  layer: 0,
  plan: blank(),
  ...cleanTrial,
})
const onWheel = (s) => ({ ...s, line: s.spin })
const toggle = (entries, n) => (entries.includes(n) ? entries.filter((v) => v !== n) : [...entries, n])
const scope = (d) => (d ? [...d.prefix, d.case, d.opener, d.third, ...d.bans].join('|') : '')
function mast(ctx, s) {
  if (s.page === 6)
    return `<div class="rlMast rlFilmMast">
  <div class="rlNote"><div class="rlGame">${plain(ctx, 'rlFilmNotes', 'Liquid <em>vs</em> Shopify ' + chevron)}</div><i class="rlHair"></i><span class="rlEra">11 April 2026 <span> / </span> LCS <span> / </span> Recorded</span></div>
  <div class="rlTools">${plain(ctx, 'rlBoard', ctx.icon('book', 17) + '<span>Model draft</span>')}${plain(ctx, 'rlRestart', redo + '<span>Restart</span>')}</div>
 </div>`
  return `<div class="rlMast">
  <div class="rlNote">
   <div class="rlGame">${plain(ctx, 'rlBoard', 'Cloud9 <em>vs</em> Team Liquid ' + chevron)}</div>
   <i class="rlHair"></i><span class="rlEra">2027 rosters <span> / </span> June 2026 draft <span> / </span> Model</span>
  </div>
  <div class="rlTools">${plain(ctx, 'rlPosition', ctx.icon('book', 17) + '<span>Model &amp; evidence</span>')}${plain(ctx, 'rlRestart', redo + '<span>Restart</span>')}</div>
 </div>`
}
export function relayDesk({ api, ctx, active, render, show, close, focus, save, notify }) {
  let s = newDesk(),
    pending,
    revision = 0,
    err = '',
    address = null,
    lastPage = 0,
    fetching = ''
  const records = []
  previewOrbit(active)
  previewOrders(active)
  bindWall(
    ctx,
    () => (active() && s.page === 8 ? s : null),
    () => {
      address = install(s, lastPage)
    },
  )
  const query = (q) => api('relay', q)
  const paint = (move = false, write = true) => {
    if (!active()) return
    if (write) address = install(s, lastPage, true)
    lastPage = s.page
    render()
    if (move) {
      focus('.rlShell h1')
      if (scrollY > 120) window.scrollTo(0, 0)
    }
  }
  function start() {
    if (s.data) return Promise.resolve(s.data)
    if (!pending) {
      err = ''
      pending = query({})
        .then((d) => {
          s.data = d
          return restore().then(() => d)
        })
        .catch((e) => {
          err = e.message
          paint(false, false)
        })
        .finally(() => (pending = null))
    }
    return pending
  }
  async function restore() {
    if (!active()) return
    const id = ++revision
    const hash = currentHash()
    fetching = hash
    try {
      const recovered = await recover(hash, s.data, query)
      if (id !== revision || !active() || hash !== currentHash()) return
      s = { ...newDesk(), data: s.data, ...recovered }
      address = hash
      paint(false, false)
    } catch (e) {
      if (id !== revision || !active()) return
      s = { ...newDesk(), data: s.data }
      address = install(s, s.page)
      paint(false, false)
      notify('This replay could not be restored. ' + e.message)
    } finally {
      if (fetching === hash) fetching = ''
    }
  }
  function setLine(line, edits) {
    if (scope(line) !== scope(s.line))
      s.plan = { ...blank(), budget: s.plan.budget, priority: s.plan.priority }
    if (scope(line) !== scope(s.line)) s.wall = null
    Object.assign(s, cleanTrial, { line }, edits)
    if (!clockCase(line) && !fifthCase(line)) s.fixed = false
  }
  async function go(opts, which, select = null) {
    const id = ++revision
    const line = await query(opts)
    if (id !== revision || !active()) return
    setLine(line, which)
    if (select) select(line)
    close()
    paint(which.page !== undefined)
  }
  function reset(key = 'flex', all = false) {
    revision++
    close()
    s = {
      ...(all ? newDesk() : s),
      data: s.data,
      scene: key,
      spin: null,
      page: 0,
      moves: [],
      line: null,
      plan: blank(),
      ...cleanTrial,
    }
    paint(true)
  }
  function view() {
    if (!s.data) {
      if (!err) start()
      return `<div class="rlPending" role="status">${err ? ctx.esc(err) + ' ' + cta(ctx, 'rlRetry', 'Try again') : 'Tracing Liquid’s replies…'}</div>`
    }
    if (address !== currentHash()) {
      if (fetching !== currentHash()) restore()
      return '<div class="rlPending" role="status">Opening the saved position…</div>'
    }
    document
      .querySelectorAll('.rlChapters button')
      .forEach((n) =>
        +n.dataset.val === (s.page === 5 || s.page === 7 ? 0 : s.page === 6 ? 4 : s.page === 8 ? 2 : s.page)
          ? n.setAttribute('aria-current', 'page')
          : n.removeAttribute('aria-current'),
      )
    document.title = 'MĒTIS · ' + (s.page === 9 || fifthCase(s.line) ? 'The fifth pair' : 'The missing ban')
    const body = () =>
      s.page === 9
        ? fifthView(ctx, s)
        : s.page === 8
          ? wall(ctx, s)
          : s.page === 7
            ? pressure(ctx, s)
            : s.page === 6
              ? film(ctx, s)
              : s.page === 1
                ? tree(ctx, s)
                : s.page === 2
                  ? rift(ctx, s)
                  : s.page === 3
                    ? isStudy(s.line)
                      ? rehearsal(ctx, s, records)
                      : prep(ctx, s, records)
                    : s.page === 4
                      ? lastPick(ctx, s)
                      : s.page === 5
                        ? timepiece(ctx, s)
                        : wheel(ctx, onWheel(s))
    return `<div class="rlShell${s.page === 9 ? ' fpShell' : ''}">${mast(ctx, s)}${body()}</div>${s.page === 3 ? (isStudy(s.line) ? drillPaper(s) : paper(s)) : ''}`
  }
  function local(edits, move = true) {
    revision++
    close()
    Object.assign(s, edits)
    paint(move)
  }
  function params(length = 4) {
    const { case: variant, opener, third, bans, fourth, mid } = s.line
    return {
      case: variant,
      goal: s.line.goal,
      opener,
      third,
      mid,
      bans: bans.slice(0, length),
      ...(length === 4 && fourth ? { fourth } : {}),
    }
  }
  async function spin(bans, moves) {
    const id = ++revision
    const d = await query({ case: s.scene, bans })
    if (id !== revision || !active()) return
    local({ moves, spin: d, line: null, page: 0, ...cleanTrial }, false)
  }
  function move(n) {
    const bans = s.moves.length ? [A, s.moves[0], s.spin.bans[2], n] : [A, n]
    return spin(bans, [...s.moves, n])
  }
  function setRisk(k) {
    const current = assignment(s)
    const plan = { ...s.plan, tests: toggle(s.plan.tests, k) }
    let swap
    if (k === 'split' && current && plan.tests.includes(k) && !usable(current.a, plan)) {
      const seat = current.t.seats.findIndex(
        (a) => usable(a, plan) && unit(a.mapping) === unit(current.a.mapping),
      )
      if (seat !== -1) swap = { seat }
    }
    local({ plan, ...swap, ...(s.page === 2 && ['shove', 'root'].includes(k) ? { step: 2 } : {}) }, false)
  }
  function train(d = s.line) {
    const selected = pickCall(d, 'side', s.plan) || pickCall(d, 'river', s.plan)
    if (selected) Object.assign(s, selected)
  }
  function changeStudy(opts, call = 'open', last, previous) {
    return go(opts, { page: 4, ...(previous ? { plan: s.plan } : {}) }, () => {
      const match = previous && resolve(s).lineups.find((f) => f.key === previous.key)
      Object.assign(s, select(s, call, last, match))
    })
  }
  function openOrder(value, page = 4) {
    const [fourth, last] = value.split('|')
    const recipe = decisionClock(s.line, undefined, s.fixed).proof?.rows.find((t) => t.f === fourth)
    return go({ ...params(), fourth }, { page, clip: 0, clipMap: 0, plan: blank() }, () => {
      const pool = resolve(s)
      const chosen = pool.lineups.find((f) => f.key === recipe?.key) || pool.five
      if (chosen) Object.assign(s, select(s, 'open', null, chosen))
      if (s.fixed) {
        // Demonstrate a fixed instruction losing before offering to wait.
        const mode = recipe?.lasts[0]?.call || (chosen?.river ? 'river' : 'side')
        Object.assign(s, select(s, mode, last || null))
      } else if (last) Object.assign(s, select(s, recipe ? 'rule' : 'react', last))
    })
  }
  function contest(edits = {}) {
    const { bans, ...settings } = changePressure(s, edits)
    return go({ ...params(0), bans }, { ...settings, page: 7, plan: blank(), reverse: false })
  }
  function usePair(page, chosen) {
    const v = replay(s.data, s.fifth)
    const row = chosen === undefined ? v.fallback : v.rows[chosen]
    return go(v.config, { page, detail: page === 1, fixed: true, plan: blank() }, () => {
      const group = resolve(s)
      const wanted =
        row && group.lineups.find((x) => x.mapping.Top === row.c.top && x.mapping.Jungle === row.c.jungle)
      if (row?.ready && (!wanted || !wanted.river || wanted.river.lost.length))
        throw Error('The two draft solvers disagree. Reopen the position.')
      const last = wanted?.lasts.includes(v.last) ? v.last : null
      Object.assign(s, select(s, 'river', last, wanted))
    })
  }
  function enter(page) {
    if (page === 9) return local({ page, line: null, fixed: false, plan: blank(), ...cleanTrial })
    if (s.page === 9 && [1, 2, 3, 4].includes(page)) return usePair(page)
    if (page === 0 && clockCase(s.line)) {
      const phase =
        s.page === 7
          ? s.phase
          : s.page === 5
            ? s.phase === 'program'
              ? s.fixed
                ? 'early'
                : 'late'
              : s.phase
            : s.page === 1
              ? s.phase
              : 'program'
      return local({ page: 5, phase })
    }
    if (page === 4) {
      if (!isStudy(s.line)) return changeStudy(feature())
      return local({ page, ...select(s, s.call, s.last) })
    }
    if ((page === 2 || page === 3) && isStudy(s.line) && (s.trial === null || s.call === 'open'))
      return local({ page, ...select(s, 'react') })
    if (page === 0) return local({ page })
    if (s.line) {
      if (page === 2 && s.trial === null) train()
      return local({ page })
    }
    if (s.spin) {
      setLine(s.spin, { page, detail: page === 1 && s.moves.length === 2 && !!s.spin.fourth })
      if (page === 2) train()
      return local({ page })
    }
    if (page === 1) return go({ case: s.scene }, { page })
    const example = s.scene === 'flex' || s.scene === 'early'
    return go(
      example ? { case: 'early', bans: s.data.practice.bans, fourth: G } : { case: s.scene, bans: [A] },
      { page },
      train,
    )
  }
  async function drill({ seat, mode, fourth }) {
    if (!seat) return
    return go({ ...params(), fourth }, { page: 2, detail: true }, (line) => {
      const selected = pickCall(line, mode, s.plan, null, seat)
      if (!selected) throw Error('The practice assignment does not match this draft.')
      Object.assign(s, selected)
    })
  }
  function settings() {
    return show(
      'Practice assumptions',
      isStudy(s.line) ? drillSettings(ctx, s) : settingsDialog(ctx, s),
      true,
    )
  }
  let working = false
  async function act(key, value) {
    if (working) return
    const container = document.querySelector('main')
    container.setAttribute('aria-busy', 'true')
    working = true
    try {
      return await command(key, value)
    } finally {
      container.removeAttribute('aria-busy')
      working = false
    }
  }
  async function command(key, value) {
    if (key !== 'rlRetry' && !s.data) {
      await start()
      if (!s.data) return
    }
    if (s.page === 9) {
      const events = {
        rlFScene: 'scene',
        rlFSwap: 'swap',
        rlFMenu: 'menu',
        rlFBit: 'bit',
        rlFRepair: 'repair',
        rlFPlay: 'play',
        rlFProbe: 'probe',
        rlFResetGrid: 'reset',
        rlFReset: 'reset',
        rlFRelax: 'relax',
        rlFRaise: 'raise',
        rlFVote: 'vote',
        rlFTime: 'time',
        rlFFocus: 'focus',
        rlFLast: 'last',
      }
      const inspect = {
        rlBoard: 'draft',
        rlPosition: 'proof',
        rlFifthDraft: 'draft',
        rlFifthProof: 'proof',
        rlFifthMenu: 'menu',
        rlEditTurn: 'turn',
        rlDuo: 'duo',
        rlFifthSettings: 'settings',
        rlFifthSources: 'sources',
        rlFifthRoster: 'roster',
        rlFifthAlternatives: 'alternatives',
      }
      if (Object.hasOwn(events, key)) {
        const fifth = adjustFifth(s.data, s.fifth, events[key], value)
        local({ fifth }, s.fifth.page !== fifth.page || key === 'rlFMenu')
        if (key === 'rlFProbe' || key === 'rlFResetGrid') {
          const [heading, content] = inspectFifth(ctx, s, 'alternatives')
          show(heading, content, true)
        }
        return
      }
      if (Object.hasOwn(inspect, key)) {
        const [heading, content, wide = true] = inspectFifth(ctx, s, inspect[key], value)
        return show(heading, content, wide)
      }
      if (key === 'rlFBest') {
        const r = replay(s.data, s.fifth)
        const fifth = adjustFifth(s.data, s.fifth, 'scene', 'fix')
        // Keep the coach's Liquid picks and bans, and restore Cloud9's
        // certified response. An illegal downstream choice is replayed.
        const custom = fifth.custom.map((v, i) => ([2, 4].includes(i) ? null : v))
        return local({ fifth: normalize(s.data, { ...fifth, custom, mode: r.short ? 'short' : 'add' }) })
      }
      if (key === 'rlFField') return usePair(+value)
      if (key === 'rlFTrain') return usePair(2, +value)
      if (key === 'rlRestart') return local({ fifth: startFifth() })
    }
    switch (key) {
      case 'rlRetry':
        return start()
      case 'rlPage':
        return enter(+value)
      case 'rlTree':
      case 'rlWitness':
        if (s.spin) {
          setLine(s.spin, { page: 1, detail: key === 'rlWitness' && !!s.spin.fourth })
          return local({ page: 1 })
        }
        return go({ case: s.scene }, { page: 1 })
      case 'rlOpenClock':
        return go(exampleClock(), { page: 5, phase: 'early', fixed: true, reverse: false, plan: blank() })
      case 'rlPressure':
        return local({
          page: 7,
          phase: s.phase === 'program' ? (s.fixed ? 'early' : 'late') : s.phase,
          intent: 'reserve',
          target: s.line.bans[3],
        })
      case 'rlCounterExit':
        return local({ page: 5, phase: s.phase, fixed: s.phase === 'early' })
      case 'rlCounterOpen':
        return local({ page: 5, phase: 'program', fixed: s.phase === 'early' })
      case 'rlLater':
        return local({ page: 5, phase: 'program', fixed: false })
      case 'rlCounterWhen':
        return local({ phase: value, fixed: value === 'early' }, false)
      case 'rlCounterProof':
        return show('Count the replies', counterProof(ctx, s), true)
      case 'rlCounterPick':
        return show('Try another ban', counterPick(ctx, s, +value), true)
      case 'rlCounterTargets':
        return show('What must we protect?', targets(ctx, s, value), true)
      case 'rlCounterGoal': {
        const [intent, target] = value.split('|')
        return contest({ intent, target, follow: true })
      }
      case 'rlCounterSave':
        return go(exampleClock(s.line.case, value, null, s.line.bans), {
          page: 5,
          phase: 'program',
          fixed: s.phase === 'early',
          plan: blank(),
          reverse: false,
        })
      case 'rlCounterSet': {
        const [i, v] = value.split('|')
        return contest({ index: +i, value: v })
      }
      case 'rlCounterRule':
      case 'rlClockRule':
        if (s.page === 7)
          return go(exampleClock(value, s.line.bans[3], null, s.line.bans), {
            page: 7,
            reverse: false,
            plan: blank(),
          })
        return go(exampleClock(value, s.line.bans[3], null, s.line.bans), {
          page: 5,
          phase: s.page === 5 ? s.phase : 'program',
          reverse: false,
          plan: blank(),
        })
      case 'rlClockNames':
        return show('Every legal ban', namedBans(ctx, s), true)
      case 'rlPattern':
        return show('Who picks last?', pattern(ctx, s, value), true)
      case 'rlClockProof':
        return show('The test', scriptProof(ctx, s), true)
      case 'rlClockWhy':
        return show('The decision', rationale(ctx, s), true)
      case 'rlClockRules':
        return show('Change the assumptions', clockRules(ctx, s), true)
      case 'rlClockChange':
        return show('Change ban', banDialog(ctx, s.line, +value), true)
      case 'rlTiming': {
        const d = s.line
        const ks = "K'Sante"
        const demo =
          d.clock.early.length === 1 && d.clock.early[0] === ks && d.path[3].holds.includes('Pantheon')
        const preferred = value === 'late' ? 'Pantheon' : ks
        if (
          demo &&
          s.phase !== 'program' &&
          s.phase !== value &&
          [ks, 'Pantheon'].includes(d.bans[3]) &&
          preferred !== d.bans[3]
        )
          return go(exampleClock(d.case, preferred, null, d.bans), {
            phase: value,
            fixed: value === 'early',
            reverse: false,
          })
        return local({ phase: value, fixed: value === 'early' }, false)
      }
      case 'rlReverse':
        return local({ reverse: value === '1' }, false)
      case 'rlRecall':
        return local({ page: 5, phase: 'program' })
      case 'rlInspectBan':
      case 'rlClockBan':
        return go(exampleClock(s.line.case, value, null, s.line.bans), {
          page: 5,
          phase: key === 'rlInspectBan' ? s.phase : 'program',
          fixed: s.phase === 'program' ? s.fixed : s.phase === 'early',
          reverse: false,
          plan: blank(),
        })
      case 'rlUseOrder':
        return openOrder(value)
      case 'rlFilmOrder':
        return openOrder(value, 6)
      case 'rlWall': {
        const p = assignment(s)
        if (!p || !canPin(s.line, p.a.mapping, p.last)) return
        return local({ page: 8, last: p.last, wall: s.wall || presetPin() })
      }
      case 'rlWallEdit':
        return local({ wall: adjustWall(s.wall, value) }, false)
      case 'rlWallWatch':
        return local({ wall: { ...s.wall, watch: +value } }, false)
      case 'rlWallProof':
        return show('The wall test', wallProof(ctx, s), true)
      case 'rlWallTrial':
        return show('Client controls', wallTrial(ctx, s), true)
      case 'rlFilm':
        return local({ page: 6, clip: 0, clipMap: 0 })
      case 'rlAdvanceFilm':
        return local({ clip: s.clip + 1 }, false)
      case 'rlClip':
        return local({ clip: +value }, false)
      case 'rlClipMap':
        return local({ clipMap: +value }, false)
      case 'rlFilmNotes':
        return show('The comparison', filmNotes(ctx, s), true)
      case 'rlOpponents':
        return show('Faced by Yeon & CoreJJ', historyOfPair(ctx, s, value), true)
      case 'rlPickSignal':
        return changeStudy(feature())
      case 'rlBring':
        return changeStudy({ ...params(), goal: 'react' }, 'open', null, s.detail ? resolve(s).five : null)
      case 'rlChooseCall':
        return local(
          value === 'react' ? { fixed: false, ...select({ ...s, fixed: false }, value) } : select(s, value),
          false,
        )
      case 'rlMSI':
        return show('Last pick on stage', observedLast(ctx), true)
      case 'rlWitnessLast':
        return local({ page: 4, ...select(s, 'react', value) })
      case 'rlOppose':
        return local(select(s, s.call === 'open' ? 'react' : s.call, value), false)
      case 'rlWait':
        return local(
          { fixed: false, ...select({ ...s, fixed: false }, s.call === 'rule' ? 'rule' : 'react', value) },
          false,
        )
      case 'rlBlock':
        return changeStudy({ ...params(), case: value }, 'react', 'Poppy', resolve(s).five)
      case 'rlLineups':
        return show('All last picks', proof(ctx, s), true)
      case 'rlClock':
        return show('The second bans', clockDialog(ctx, s), true)
      case 'rlReady':
        return local({ page: 4, ...select(s, 'open', null, resolve(s).lineups[+value]) })
      case 'rlOnMap': {
        if (s.page === 4 || s.page === 6)
          return local({ page: 2, ...select(s, s.call === 'open' ? 'react' : s.call, s.last) })
        const selected = chooseRows(s.line, s.trial).selected
        return local({ page: 2, trial: selected?.id ?? null, step: 0 })
      }
      case 'rlStep':
        return local({ step: +value }, false)
      case 'rlLayer':
        return local({ layer: +value }, false)
      case 'rlRisk':
        return setRisk(value)
      case 'rlMaps':
        return show('Terrain', keyDialog(ctx, s))
      case 'rlMapMode': {
        if (isStudy(s.line)) return local(select(s, value, assignment(s)?.last), false)
        const chosen = pickCall(s.line, value, s.plan, assignment(s)?.a)
        if (!chosen) return
        return local(
          { ...chosen, last: s.line.trials[chosen.trial].lasts.includes(s.last) ? s.last : null },
          false,
        )
      }
      case 'rlOctober':
        return show('Counterexample', october(ctx, s))
      case 'rlMatch':
        return show('The ten players', matchDialog(ctx, s), true)
      case 'rlSeatMenu':
        return show('Assign the call', seatsDialog(ctx, s))
      case 'rlAssign':
        return local({ seat: +value }, false)
      case 'rlBudget':
        return local({ plan: { ...s.plan, budget: +value } }, false)
      case 'rlPrefer':
        return local({ plan: { ...s.plan, priority: value } }, false)
      case 'rlScore':
        return show('Practice coverage', isStudy(s.line) ? drillScore(ctx, s) : scoreDialog(ctx, s), true)
      case 'rlCell':
        return show('Choose a rehearsal', cellDialog(ctx, s, value))
      case 'rlDrillLast':
        return local({
          page: 2,
          ...select(s, s.fixed && ['river', 'side'].includes(s.call) ? s.call : 'react', value),
        })
      case 'rlDrill':
        return drill(tryCard(s, current(s), +value))
      case 'rlPlayCell': {
        const [i, mode, card] = value.split('|')
        const group = current(s)
        return drill({ seat: witness(group.rows[+card], mode, +i), fourth: group.fourths[+i], mode })
      }
      case 'rlOpenEnd': {
        const [fourth, requested] = value.split('|')
        return go({ ...params(), fourth }, { page: 1, detail: true }, (line) => {
          if (requested) Object.assign(s, pickCall(line, requested, blank()))
        })
      }
      case 'rlSettings':
        return settings()
      case 'rlVeto':
      case 'rlEdit':
      case 'rlClearRisks': {
        const k = key === 'rlVeto' ? 'veto' : 'tests'
        const keep = document.querySelector('dialog').scrollTop
        s.plan =
          key === 'rlClearRisks'
            ? { ...s.plan, veto: [], tests: [] }
            : { ...s.plan, [k]: toggle(s.plan[k], value) }
        if (s.page === 4) Object.assign(s, select(s, s.call, s.last))
        paint()
        settings()
        document.querySelector('dialog').scrollTop = keep
        return
      }
      case 'rlDone':
        return close()
      case 'rlNotes':
        return show('New observation', repDialog(ctx, s, records), true)
      case 'rlRecord': {
        const result = record(s)
        if (!result) return
        records.push(result)
        paint()
        return show('Staff journal', journal(ctx, s, records), true)
      }
      case 'rlLogFile':
        return save('metis-staff-journal.txt', journalText(records))
      case 'rlJournal':
        return show('Staff journal', journal(ctx, s, records), true)
      case 'rlReview':
        return close()
      case 'rlFlag':
        return local({ page: 3, plan: { ...s.plan, tests: [...new Set([...s.plan.tests, value])] } })
      case 'rlHand':
        return show('Coach sheet', isStudy(s.line) ? drillHand(ctx, s) : handoff(ctx, s), true)
      case 'rlTake':
        return save('metis-rehearsal.txt', isStudy(s.line) ? drillText(s) : planText(s))
      case 'rlPrint':
        close()
        await document.fonts.ready
        return window.print()
      case 'rlLink': {
        const replay = route(s)
        const link = location.protocol === 'file:' ? replay : location.href.split('#')[0] + replay
        try {
          await navigator.clipboard.writeText(link)
          close()
          return notify(
            location.protocol === 'file:'
              ? 'Fragment copied. Append it to your local file URL.'
              : 'Replay copied. The same local app is needed to open it.',
          )
        } catch {
          return show(
            'Copy replay',
            `<div class="rlPaper"><p>Open this position with the same local build. For an offline file, append the fragment to its address.</p><textarea class="rlManualCopy" readonly>${ctx.esc(link)}</textarea></div>`,
          )
        }
      }
      case 'rlOverview':
        return local({ detail: false })
      case 'rlShow':
        return local({ ...cleanTrial, detail: true })
      case 'rlTrial':
        return local({ ...cleanTrial, detail: true, trial: +value }, false)
      case 'rlFinal':
        if (s.page === 2 && isStudy(s.line))
          return local(select(s, s.call === 'open' ? 'react' : s.call, value), false)
        return local({ last: value, trial: chooseRows(s.line, s.trial).selected.id }, false)
      case 'rlTests':
        return show('Change a rule', tests(ctx, s), true)
      case 'rlCase': {
        const records = s.data.cases[value]
        const opener = value.startsWith('fifth-')
          ? 'Annie'
          : value.startsWith('tf')
            ? 'Twisted Fate'
            : 'Taliyah'
        const row = records[opener],
          third = row.replies.includes(s.line?.third) ? s.line.third : 'Ezreal'
        return go(
          {
            case: value,
            opener,
            third,
            goal: ['pin', 'signal'].includes(value) || value.startsWith('fifth-') ? 'react' : 'both',
          },
          { page: 1, detail: false },
        )
      }
      case 'rlPickOpener':
        return show('Cloud9 third', pickDialog(ctx, s, 'opener'), true)
      case 'rlPickThird':
      case 'rlPickFourth': {
        const fourth = key === 'rlPickFourth'
        if (!fourth && s.line.mid !== 'Viktor') return show('Quid’s response', pivotsDialog(ctx, s))
        return show(
          'Liquid ' + (fourth ? 'fourth' : 'third'),
          pickDialog(ctx, s, fourth ? 'fourth' : 'third'),
          true,
        )
      }
      case 'rlOpener': {
        const replies = s.data.cases[s.line.case][value].replies
        return go(
          {
            case: s.line.case,
            goal: s.line.goal,
            opener: value,
            third: replies.includes(s.line.third) ? s.line.third : replies[0],
          },
          { detail: false },
        )
      }
      case 'rlThird':
        return go({ ...params(0), third: value }, { detail: false })
      case 'rlSetFourth':
        return go({ ...params(), fourth: value }, { page: 1, detail: true })
      case 'rlAuto':
        return go(params(0), { detail: false })
      case 'rlPickBan':
        return show('Change ban', banDialog(ctx, s.line, +value), true)
      case 'rlSetBan': {
        const [i, name] = value.split('|')
        const opts = params(+i)
        opts.bans.push(name)
        if (s.page === 5) {
          // A clock edit is a controlled experiment. Leave later choices
          // alone until the first collision, then let the tree continue.
          for (const n of s.line.bans.slice(+i + 1)) {
            if (opts.bans.includes(n)) break
            opts.bans.push(n)
          }
          return go(opts, { page: 5, detail: false, reverse: false, plan: blank() })
        }
        return go(opts, { page: 1, detail: false })
      }
      case 'rlTrials':
        return show('All available plans', trialsDialog(ctx, s.line), true)
      case 'rlWhy':
      case 'rlLast':
        return show(key === 'rlWhy' ? 'The assignment' : 'Liquid last', detailDialog(ctx, s, key), true)
      case 'rlPivot':
        return show('Quid’s response', pivotsDialog(ctx, s))
      case 'rlTryMid':
        return go({ case: 'early', mid: value }, { detail: false })
      case 'rlBoard':
        return show(
          'The draft',
          boardDialog(
            ctx,
            s.page ? s : onWheel(s),
            s.page ? 'line' : 'wheel',
            s.page === 2 ||
              s.page === 4 ||
              s.page === 6 ||
              s.page === 8 ||
              (s.page === 3 && isStudy(s.line)) ||
              (s.page === 1 && s.detail)
              ? assignment(s)
              : null,
          ),
          true,
        )
      case 'rlPlayer':
        return show('Player evidence', playerDialog(ctx, s, value))
      case 'rlStarts': {
        const [player, champion] = value.split('|')
        const data = await query({ player, champion })
        if (active()) return show('Recorded games', startsDialog(ctx, data))
        return
      }
      case 'rlRestart':
        return reset('flex', true)
      case 'rlRewind':
        return reset('early')
      case 'rlScene':
        return reset(value)
      case 'rlBan':
        return move(value)
      case 'rlUndo':
        if (value === s.moves[0] || s.moves.length < 2) return reset(s.scene)
        return spin(s.spin.bans.slice(0, 3), s.moves.slice(0, 1))
      case 'rlThreat':
        return spin([A, s.moves[0], value], s.moves.slice(0, 1))
      case 'rlAll': {
        const legal = s.data.graphs[s.scene].bans.filter(
          (n) => !s.moves.length || !s.spin.bans.slice(0, 3).includes(n),
        )
        return show(
          'Cloud9 · turn ' + (s.moves.length ? 16 : 14),
          `<div class="rlPaper"><p>Choose any of the ${legal.length} legal bans. Players’ role histories limit picks only.</p>
     <div class="rlGridList">${legal.map((n) => plain(ctx, 'rlBan', champ(n), n)).join('')}</div></div>`,
          true,
        )
      }
      case 'rlEdges': {
        const b = s.data.graphs[s.scene]
        return show(
          'The river test',
          `<div class="rlPaper">${rule('Liquid　 /　 ' + b.edges.length + ' pairs')}
     <p>After Liquid bans Ambessa and Kennen, ${b.pairs.length} Cloud9 pairs can contest river. Each has at most ${b.starts} ways in and ${b.reach} backline threat. Every linked Liquid pair matches both counts and neither champion can be taken by these river plans.</p>
     ${b.edges.map((e, i) => `<div class="rlProofRow">${champ(b.seats[i][0].Top)} ${champ(b.seats[i][0].Jungle)}<b>${e.some((n) => s.moves.includes(n)) ? 'Cut' : 'Open'}</b></div>`).join('')}
     <p>The minimum is ${b.covers[0].length} bans. ${b.covers.map(pair).join(' or ')}. Cutting the links still leaves the side plan to check.</p>
     <details><summary>All river pairs</summary><p>${b.pairs.map(pair).join(' · ')}</p></details>
     <p>Each tick around the rim is one legal ban at turn 14. The five longer marks are the champions in this diagram, ordered with the others alphabetically.</p></div>`,
        )
      }
      case 'rlRoles':
        return show(
          'Who plays Poppy?',
          `<div class="rlPaper">${rule('Liquid　 /　 role permissions')}<p>Morgan played her top three times in the 2024 LCK. Josedeodo has five earlier jungle starts and one in 2026 at MSI. Either player could have dropped the pick.</p>
     ${['jungle', 'top', 'flex', 'zyra'].map((k) => `<div class="rlProofRow">${plain(ctx, 'rlScene', scenes[k] + next, k)}<b>${s.data.graphs[k].first.map(title).join(' · ') || 'No common ban'}</b></div>`).join('')}
     <p>Turn 14 after Ambessa. These are the only bans that keep both plans available against every later choice. Switching a role restarts this exercise.</p></div>`,
        )
      case 'rlCost':
        return show(
          'Change the early ban',
          `<div class="rlPaper">${rule('Cloud9　 /　 turn 05')}<p>Hold turns 6–12 fixed. Of ${Object.keys(s.data.early).length} legal choices, three secure both plans even before Liquid bans Ambessa. Release Akali to test one. Poppy stays open in both roles.</p>
    ${['early', 'early-gragas', 'early-ksante', 'flex'].map((k) => `<div class="rlProofRow">${plain(ctx, 'rlScene', champ(s.data.graphs[k].prefix[4]) + next, k)}<b>${s.data.graphs[k].first.map(title).join(' · ') || 'No complete answer'}</b></div>`).join('')}
    <p>Right column shows Cloud9’s safe ban at 14 if Liquid bans Ambessa. The three edits all give two plans against 21 of 24 third picks with Viktor fixed.</p>
    <p>Liquid can change its earlier picks. With Maokai banned, Quid taking Akali instead of Viktor still leaves the Taliyah–Ezreal line intact. Annie, Azir and Galio break it. Quid taking Taliyah at nine denies the pick.</p>
    </div>`,
        )
      case 'rlPosition':
        return show('The position', position(ctx, s), true)
      case 'rlInspect':
        return show('Player evidence', nodeDialog(ctx, s, value))
      case 'rlArchive':
        if (ctx.guide) return show('Field guide', ctx.guide(), true)
        return show(
          'All studies',
          `<div class="rlPaper rlLibrary">${[
            ['wave', 'The June draft'],
            ['wave/flex', 'Gragas in two roles'],
            ['qiyana', 'Who stops Qiyana?'],
            ['may', 'Who bans Gnar?'],
            ['lab', 'Draft lab'],
            ['series', 'Fearless series'],
            ['forecast', 'Scout'],
            ['motion', 'Film room'],
            ['evidence', 'Evidence'],
            ['practice', 'Practice room'],
          ]
            .map(([slug, label]) => `<a href="#${slug}">${label}${next}</a>`)
            .join('')}</div>`,
        )
    }
  }
  document.addEventListener('keydown', (event) => {
    if (active() && event.target.matches?.('.rlMark')) {
      const direction = { ArrowLeft: -1, ArrowRight: 1, ArrowDown: 0, ArrowUp: 0, Home: 0, End: 0 }[event.key]
      if (direction === undefined) return
      event.preventDefault()
      const group = event.target.closest('.rlMatrix'),
        r = event.target.closest('.rlAxisRow')
      const ring = [...r.querySelectorAll('.rlMark')]
      const x =
        event.key === 'Home'
          ? 0
          : event.key === 'End'
            ? ring.length - 1
            : (ring.indexOf(event.target) + ring.length + direction) % ring.length
      const rows = [...group.children],
        delta = event.key === 'ArrowUp' ? -1 : event.key === 'ArrowDown' ? 1 : 0
      const row = rows[(rows.indexOf(r) + delta + rows.length) % rows.length]
      const next = row.querySelectorAll('.rlMark')[x]
      group.querySelectorAll('.rlMark').forEach((node) => (node.tabIndex = node === next ? 0 : -1))
      next.focus()
      return
    }
    if (!active() || !event.target.matches?.('.rlDot')) return
    const group = [...event.target.parentNode.querySelectorAll('.rlDot')]
    const direction = { ArrowLeft: -1, ArrowRight: 1, Home: 0, End: 0 }[event.key]
    if (direction === undefined) return
    event.preventDefault()
    const i =
      event.key === 'Home'
        ? 0
        : event.key === 'End'
          ? group.length - 1
          : (group.indexOf(event.target) + group.length + direction) % group.length
    group.forEach((node, j) => (node.tabIndex = i === j ? 0 : -1))
    group[i].focus()
  })
  return { start, view, act }
}
