// Replay only public assumptions and actions. Never put scrim notes in
// a URL, browser storage or a request to the loopback server.
import { readFifth, writeFifth } from './fifth-play.js'
import { fifthCase } from './fifth-solver.js'
import { canPin, presetPin } from './relay-cross.js'
import { blank, flags, unit } from './relay-budget.js'
import { scenes, A, G } from './relay-ui.js'
import { pickCall } from './relay-rift.js'

import { feature, agenda, isStudy, select } from './relay-response.js'
import { exampleClock, clockCase } from './relay-clock.js'
import { frames } from './relay-film.js'
const routes = ['', 'tree', 'rift', 'practice', 'last', 'clock', 'film', 'pressure', 'wall', 'fifth']
const omit = (params, k, value, base) => {
  if (value !== base) params.set(k, value)
}
const range = (v, start, end, otherwise) => {
  const i = Number(v)
  return v !== null && Number.isSafeInteger(i) && i >= start && i <= end ? i : otherwise
}
const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key)

export function route(s) {
  const q = new URLSearchParams()
  omit(q, 'role', s.scene, 'flex')
  if (s.moves.length) {
    q.set('first', s.moves[0])
    if (s.moves.length > 1) q.set('second', s.moves[1])
    omit(q, 'attack', s.spin.bans[2], 'Kennen')
  }
  const d = s.line
  if (s.page === 9 || (s.page && fifthCase(d))) writeFifth(q, s.fifth)
  if (s.page !== 0 && s.page !== 9 && d) {
    q.set('case', d.case)
    if (s.fixed && (clockCase(d) || fifthCase(d))) q.set('fixed', '1')
    if (s.wall)
      q.set('wall', ['angle', 'radius', 'move', 'tolerance', 'watch'].map((k) => s.wall[k]).join(','))
    if (s.page === 7) {
      omit(q, 'phase', s.phase, 'late')
      omit(q, 'target', s.target, 'Pantheon')
      omit(q, 'intent', s.intent, 'reserve')
    }
    if (s.page === 6) {
      omit(q, 'frame', s.clip, 0)
      omit(q, 'chart', s.clipMap, 0)
    }
    if (s.page === 5) {
      omit(q, 'phase', s.phase, 'early')
      if (s.reverse) q.set('order', 'top')
    }
    if (isStudy(d)) {
      if (s.page !== 4) q.set('late', '1')
      omit(q, 'call', s.call || 'open', 'open')
    }
    omit(q, 'mid', d.mid, 'Viktor')
    omit(q, 'c9', d.opener, 'Taliyah')
    omit(q, 'tl', d.third, 'Ezreal')
    q.set('bans', d.bans.join(','))
    if (d.fourth) q.set('fourth', d.fourth)
    if (s.detail) q.set('end', '1')
    if (s.trial != null) q.set('pair', s.trial)
    if (s.seat) q.set('seat', s.seat)
    if (s.last) q.set('last', s.last)
    if (s.layer) q.set('view', s.layer)
    if (s.step) q.set('stage', s.step)
    omit(q, 'limit', s.plan.budget, 1)
    omit(q, 'priority', s.plan.priority, 'river')
    if (s.plan.tests.length) q.set('test', s.plan.tests.join(','))
    for (const lineup of s.plan.veto) q.append('omit', lineup)
  }
  return '#relay' + (s.page ? '/' + routes[s.page] : '') + (q.toString() ? '?' + q : '')
}
export const currentHash = () => location.hash || '#relay/fifth'
export function install(s, lastPage, historyStep = false) {
  const hash = route(s)
  if (hash !== currentHash()) {
    const move = lastPage !== s.page && historyStep ? 'pushState' : 'replaceState'
    try {
      history[move](null, '', hash)
    } catch {
      // Some file viewers disallow pushState for local paths.
      location.replace(hash)
    }
  }
  return currentHash()
}
export async function recover(fragment, data, query) {
  const [path, params] = fragment.slice(1).split('?')
  const q = new URLSearchParams(params)
  const page = Math.max(0, routes.indexOf(path.split('/')[1]))
  const scene = own(scenes, q.get('role')) ? q.get('role') : 'flex'
  const moves = []
  let spin = null
  if (q.has('first')) {
    moves.push(q.get('first'))
    if (q.has('second')) moves.push(q.get('second'))
    const forced = [A, moves[0], q.get('attack') || 'Kennen', ...moves.slice(1)]
    // Other responses are accepted only if they are the actual automatic
    // continuation. This keeps arbitrary text out of graph labels.
    const trial = await query({ case: scene, bans: forced.slice(0, 2) })
    if (
      forced[2] !== trial.bans[2] &&
      !(scene.startsWith('early') && moves[0] === 'Poppy' && ['Kennen', 'Zyra'].includes(forced[2]))
    )
      throw Error('Invalid reply for the exercise.')
    spin = await query({ case: scene, bans: forced })
  }
  if (!page) return { page, spin, scene, moves }
  if (page === 9) return { page, spin, scene, moves, fifth: readFifth(q, data) }
  const opts = q.has('case')
    ? {
        case: q.get('case'),
        mid: q.get('mid') || 'Viktor',
        third: q.get('tl') || 'Ezreal',
        bans: q.get('bans')?.split(',') || [],
        ...(q.get('c9') ? { opener: q.get('c9') } : {}),
        ...(q.has('fourth') ? { fourth: q.get('fourth') } : {}),
      }
    : page === 7
      ? exampleClock('pin', 'Pantheon', null)
      : page === 6 || page === 8
        ? exampleClock('pin', 'Pantheon', 'Poppy')
        : page === 5
          ? exampleClock('pin', ['late', 'program'].includes(q.get('phase')) ? 'Pantheon' : "K'Sante")
          : page === 4
            ? feature()
            : page === 1
              ? { case: 'full' }
              : { case: 'early', bans: data.practice.bans, fourth: G }
  if ([4, 5, 6, 7, 8].includes(page) || q.get('late') === '1') opts.goal = 'react'
  // Limit the browser view to the comparison grid. The solver API also
  // permits free experiments beyond the published set.
  const test = data.cases[opts.case]
  const opener =
    opts.opener ||
    (opts.case.startsWith('fifth-') ? 'Annie' : opts.case.startsWith('tf') ? 'Twisted Fate' : 'Taliyah')
  if (
    !own(data.cases, opts.case) ||
    !own(test, opener) ||
    !test[opener].replies.includes(opts.third || 'Ezreal') ||
    (opts.mid && opts.mid !== 'Viktor' && (opener !== 'Taliyah' || opts.third !== 'Ezreal'))
  )
    throw Error('Unknown draft comparison.')
  const line = await query(opts)
  if ((page === 7 || page === 5) && !clockCase(line)) throw Error('Unknown turn-16 study.')
  const target = q.get('target') || 'Pantheon'
  const intent = q.get('intent') || 'reserve'
  if (
    page === 7 &&
    (!line.available.includes(target) ||
      !['reserve', 'deny', 'open'].includes(intent) ||
      (intent === 'reserve' && line.bans[3] !== target))
  )
    throw Error('Invalid ban objective.')
  const accepted = new Set(line.sheet.entries.map((e) => unit(e.mapping)))
  if (isStudy(line)) for (const t of line.trials) for (const a of t.seats) accepted.add(unit(a.mapping))
  const plan = {
    ...blank(),
    priority: q.get('priority') === 'side' ? 'side' : 'river',
    budget: range(q.get('limit'), 1, 3, 1),
    tests: [...new Set((q.get('test') || '').split(',').filter((k) => own(flags, k)))],
    veto: [...new Set(q.getAll('omit').filter((k) => accepted.has(k)))],
  }
  const chosen = range(q.get('pair'), 0, line.trials.length - 1, null)
  const choice =
    chosen === null && (page === 2 || page === 3)
      ? pickCall(line, 'side', plan) || pickCall(line, 'river', plan)
      : null
  const trial = chosen ?? choice?.trial ?? null
  const row = line.trials[trial]
  const seat = range(q.get('seat'), 0, (row?.seats.length || 0) - 1, choice?.seat || 0)
  const last = row?.lasts.includes(q.get('last')) ? q.get('last') : null
  const call = isStudy(line) && agenda.includes(q.get('call')) ? q.get('call') : 'open'
  const fixed = (clockCase(line) || fifthCase(line)) && q.get('fixed') === '1'
  const selection =
    page === 6 || page === 8
      ? select({ line, trial, seat, last, plan, fixed }, call === 'open' ? 'react' : call, last || "K'Sante")
      : page === 4
        ? select({ line, trial, seat, last, plan, fixed }, call, last)
        : { trial, seat, last, call }
  if (
    page === 8 &&
    !canPin(line, line.trials[selection.trial]?.seats[selection.seat]?.mapping, selection.last)
  )
    throw Error('Needs Taliyah mid against Poppy.')
  const [angle, radius, move, tolerance, watch] = q.get('wall')?.split(',').map(Number) || []
  const wall = q.has('wall') || page === 8 ? presetPin({ angle, radius, move, tolerance, watch }) : null
  return {
    page,
    fixed,
    ...(fifthCase(line) ? { fifth: readFifth(q, data) } : {}),
    wall,
    clip: range(q.get('frame'), 0, frames.length - 1, 0),
    clipMap: range(q.get('chart'), 0, 1, 0),
    reverse: page === 5 && q.get('order') === 'top',
    ...(page === 7 ? { target, intent } : {}),
    phase:
      page === 7 && q.get('phase') !== 'early'
        ? 'late'
        : page === 5 && ['late', 'program'].includes(q.get('phase'))
          ? q.get('phase')
          : 'early',
    scene,
    moves,
    spin,
    line,
    plan,
    ...selection,
    detail: !!line.fourth && q.get('end') === '1',
    step: range(q.get('stage'), 0, 2, 0),
    layer: range(q.get('view'), 0, 2, 0),
  }
}
