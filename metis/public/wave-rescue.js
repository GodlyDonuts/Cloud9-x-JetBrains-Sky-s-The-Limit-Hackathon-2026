// A single explicit departure from the local role pool. Keep every
// setting in the request and every selected trial in the staff brief.
import { portrait } from './map.js'
import { link } from './proof.js'
import { art } from './wave-proof.js'

const switches = ['permit', 'reset', 'start']
const title = { side: 'Side pressure', river: 'River collapse' }
const old = () =>
  `${link('https://gol.gg/game/stats/47129/page-game/', 'EG · Win')} ${link('https://gol.gg/game/stats/47609/page-game/', 'CLG · Loss')} ${link('https://www.youtube.com/watch?v=jEd9P8myNjQ', 'Watch EG')}`
const together = (p) => p.pair.join(' + ')
const selected = (r) => r.drills[r.which]
const count = (r) => Object.keys(r.responses).length - r.policy.missing.length
const totals = (r) => Object.keys(r.responses).length
const pairName = (card) => [card.assignment.mapping.Top, card.assignment.mapping.Jungle].join(' + ')
const lineName = (c, i, menu) =>
  Object.keys(menu.cards[0].use).length === 1
    ? i === 0
      ? 'They take ' + Object.keys(c.use)[0]
      : 'Any other fourth'
    : Object.keys(c.use).length + ' fourth picks'

export async function grant(api, s, action) {
  const current = s.reserve
  const request = { variant: s.ruling.variant, permit: false, reset: true, start: true }
  if (action) {
    if (!switches.includes(action)) throw Error('Choose a listed role or ability.')
    for (const k of switches) request[k] = k === action ? !current[k] : current[k]
  }
  const r = await api('wave-salvage', request)
  const last = current?.last
  const pin = current && selected(current)?.play
  const which = Math.max(
    0,
    r.drills.findIndex((a) => pin && together(a.play) === together(pin)),
  )
  return choose({ ...r }, which, last)
}

export function choose(r, which, last) {
  const play = r.drills[which]?.play
  const trial = play?.trials.find((t) => t.last === last) || play?.trials[0]
  if (r.covered && !trial) throw Error('Choose an approved matched timing trial.')
  return { ...r, which, last: trial?.last || '' }
}

export function timingCase(s) {
  const r = s.reserve
  const drill = selected(r)
  if (!r.covered || !drill) throw Error('A response is still missing. Review the role or ability.')
  const { play, alternative, menu } = drill
  const last = play.trials.find((t) => t.last === r.last)
  if (!last || last.reasons.length) throw Error('Choose a legal last pick for this drill.')
  const cask = play.assignments[0].mapping.Jungle === 'Gragas'
  const scope = `${r.permit ? 'Staff exception · allow Blaber on jungle Gragas.' : 'Use the local roster.'} ${r.start ? 'Count Gragas as engage in draft.' : 'Do not count Gragas as engage on either team.'}`
  const exit = cask
    ? `${r.opportunity.starts} starts in ${r.games} local games. Check the clear. Stop if Cask is spent before the exit.`
    : 'Check Crescent Guard against the challenged target.'
  const fallback = menu.cards.find((c) => !c.use[r.fourth])
  const rule =
    fallback && Object.keys(fallback.use).length === totals(r) - 1
      ? `For any other fourth, play ${pairName(fallback)}.`
      : ''
  const exception = [
    scope,
    exit,
    rule,
    r.permit && r.start ? 'Rule out jungle Gragas and top Kennen for Liquid first.' : '',
  ]
    .filter(Boolean)
    .join(' ')
  return {
    d: s.data,
    play,
    alternative,
    possible: false,
    plan: null,
    changed: s.ruling.changed,
    last,
    fourth: r.fourth,
    first: r.first,
    second: r.second,
    exception,
    permissions: switches.map((k) => r[k]),
  }
}

function artCase(r) {
  return `<div class="rcArchive">
    ${art(r.opportunity.champion)}
    <div>
      <span class="rcStamp">LCS · Spring 2023</span>
      <strong>Blaber <em>on<br>Gragas.</em></strong>
      <p>Two older starts. Check his jungle clear on this patch before booking a scrim.</p>
      <div class="rcLinks">${old()}</div>
    </div>
  </div>`
}

function policy(ctx, r, menu) {
  return `<div class="rcPolicy">
    ${menu.cards
      .map((c, i) => {
        const who = c.assignment.mapping
        const hero = c.pair.includes('Gragas') ? 'Gragas' : who.Top
        const fourth = Object.keys(c.use)[0]
        return `<button class="plain rcCard ${c.assignment.mode}" data-do="wvBranch" data-val="${fourth}">
        ${art(hero)}
        <span class="rcStamp">${lineName(c, i, menu)} ${ctx.icon('arrow', 15)}</span>
        <span class="rcCardPair">${[who.Top, who.Jungle].map(portrait).join('')}${pairName(c)}</span>
        <strong>${title[c.assignment.mode]}</strong>
      </button>`
      })
      .join('')}
  </div>`
}

export function reserveFigure(ctx, s) {
  const r = s.reserve
  const menu = selected(r)?.menu
  const line = r.covered
    ? `${menu.minimum} lineups · ${menu.terminals} checked endings`
    : `${count(r)} of ${totals(r)} fourth picks covered`
  return `<div class="rcFigure">
    <div class="prHead"><span>${line}</span>
      ${ctx.button('wvTrials', 'Inspect every fourth ' + ctx.icon('arrow', 16), 'plain')}</div>
    ${menu ? policy(ctx, r, menu) : artCase(r)}
    <div class="rcStrip" role="group" aria-label="Liquid fourth picks after the Jax ban">
     ${Object.entries(r.responses)
       .map(([champ, row]) => {
         const card = menu?.cards.find((c) => c.use[champ])
         const route = card?.assignment.mode
         const hint =
           champ +
           ' fourth · ' +
           (card ? pairName(card) : row.answers ? row.answers + ' answers' : 'No answer')
         return `<button class="plain ${route || (!row.answers ? 'missing' : '')}" data-do="wvBranch" data-val="${champ}" title="${hint}" aria-label="${hint}">${portrait(champ)}</button>`
       })
       .join('')}
    </div>
    <div class="prPrior">${
      r.covered
        ? `<strong>${count(r)} of ${totals(r)} covered.</strong> ${menu.cards.map((c) => `<span class="${c.assignment.mode}">${Object.keys(c.use).length} · ${title[c.assignment.mode]}</span>`).join(' ')}`
        : `<strong>${r.policy.missing.join(', ')} breaks the plan.</strong> ${r.start && !r.reset && r.permit ? 'Cask is unavailable. Lulu must stop two engages alone.' : `Even adding all ${r.priorGrants} roles with prior player starts leaves ${r.priorGranted.covering} covering bans.`}`
    }</div>
  </div>`
}

function switchButton(r, k, name, hint) {
  return `<button class="plain" data-do="wvGrant" data-val="${k}" aria-pressed="${r[k]}">
    <span>${name}<small>${hint}</small></span><b>${r[k] ? 'On' : 'Off'}</b>
  </button>`
}

export function reserveDecision(ctx, s) {
  const r = s.reserve
  const { button, icon } = ctx
  const player = r.opportunity
  const cask = selected(r)?.play.pair.includes('Gragas')
  const change = `${s.ruling.changed.join(' + ')} as engage`
  const summary = !r.start
    ? 'With Gragas off engage, Cloud9 can cover Jax with the local roster. Try Xin Zhao.'
    : !r.permit
      ? `Ban Jax to leave Gragas open. Blaber played jungle Gragas in ${player.starts} of the ${r.games} earlier Cloud9 games here.`
      : !r.reset
        ? 'The four have lost one way out. Giving Blaber Gragas buys nothing if he has to spend Cask first.'
        : `Jax is the only ban that covers all ${totals(r)} fourths. ${r.responses.Wukong.answers === 1 ? 'Take Ambessa and Gragas to deny both.' : 'Every answer to Wukong needs Blaber on Gragas.'}`
  const oppose = r.covered && r.start && r.permit && r.reset
  const main =
    !r.permit && !r.covered
      ? button('wvTryGrant', 'Try Blaber on Gragas ' + icon('arrow'), 'primary', 'permit')
      : !r.covered
        ? button('wvTryGrant', 'Keep Cask for the exit ' + icon('arrow'), 'primary', 'reset')
        : button(
            'wvRunGrant',
            `Test ${cask ? 'Gragas' : 'Xin Zhao'} into ${r.last} ${icon('arrow')}`,
            oppose ? 'textlink' : 'primary',
          )
  return `<div class="eyebrow">${change}　/　Model</div>
    <h2>${!r.covered && r.permit ? 'No second <em>exit.</em>' : !r.start ? 'Keep <em>Xin Zhao?</em>' : !r.permit ? 'Bring back <em>Gragas?</em>' : 'Ban <em>Jax.</em>'}</h2>
    <p>${summary}</p>
    <div class="rcSwitch" role="group" aria-label="Gragas assumptions">
      ${switchButton(r, 'permit', 'Blaber can jungle Gragas', 'Staff exception')}
      ${switchButton(r, 'reset', 'Keep Cask for peel', 'Cloud9 only')}
      ${switchButton(r, 'start', 'Gragas can start a fight', 'Both teams')}
    </div>
    <div class="wvActions">
      ${oppose ? button('wvOppose', 'Give Liquid the same test ' + icon('arrow'), 'primary', 'Gragas') : ''}
      ${main}
      ${r.covered ? button('wvSelectDrill', 'Change pair or last pick ' + icon('down', 15), 'textlink') : button('wvTrials', 'Why does Wukong get through?', 'textlink')}
      ${oppose ? '' : button('wvBack', 'Back to Liquid’s response', 'textlink')}
    </div>`
}

const join = (a) => a.join(' + ') || 'None'

export function drillPicker(ctx, s) {
  const r = s.reserve
  const play = selected(r).play
  const label = play.assignments[0]
  return `<div class="eyebrow">Annie and Jax banned · Wukong fourth</div>
   <h3>Fix Cloud9’s pair.</h3>
   <p>Only pairs with the same roster, roles and legal last picks across both wave assignments qualify. Each one must pass against every available last pick.</p>
   <div class="prBans">${r.drills
     .map(
       (
         { play: a },
         i,
       ) => `<button data-do="wvPin" data-val="${i}" class="plain" aria-pressed="${i === r.which}">
    ${portrait(a.assignments[0].mapping.Top)} ${pairName({ assignment: a.assignments[0] })}
    <small>${a.trials.length} last picks</small>${i === r.which ? '✓' : ''}</button>`,
     )
     .join('')}</div>
   <h3>Choose Liquid’s last pick.</h3>
   <p>Keep ${label.solo} top and ${label.mapping.Jungle} jungle. Compare the two mid clears into the same five champions.</p>
   <div class="prBans">${play.trials
     .map(
       (
         t,
       ) => `<button data-do="wvDrillLast" data-val="${t.last}" aria-pressed="${t.last === r.last}" class="plain">
   ${portrait(t.last)} ${t.last}<small>${t.tools.start.length} starts</small>${ctx.icon('arrow', 15)}</button>`,
     )
     .join('')}</div>`
}

function inspectFails(r) {
  const inspect = (a) => a.trials.filter((t) => t.fail.includes('exit'))
  return `<h3>Who can stop the four?</h3>
    <p>These are the side plans with Xin Zhao or Gragas against ${r.fourth}. Each row commits before Liquid picks last. The last column lists every response that leaves the four short on peel.</p>
    <div class="tablewrap"><table class="prAudit"><thead><tr><th>Cloud9 pair</th><th>Peel</th><th>Liquid stops it with</th></tr></thead>
    <tbody>${r.probe
      .map((a) => {
        const lost = inspect(a)
        return `<tr><td>${together(a)}</td><td>${join(a.reset)}</td><td class="rcWrap">${lost.length === a.trials.length ? 'All ' + lost.length + ' last picks' : lost.length ? lost.map((t) => t.last).join(', ') : 'None'}</td></tr>`
      })
      .join('')}</tbody></table></div>`
}

function stance(c) {
  const job = c.assignment
  return c.assignment.mode === 'side'
    ? `${job.solo} pressures top. ${job.holder === job.mover ? job.holder + ' clears mid before moving.' : job.holder + ' clears while ' + job.mover + ' moves.'} Keep ${join(c.tools.reset)} for the exit.`
    : `Group for river. Start with ${join(c.tools.start)}. Keep the second engage for their exit.`
}

function archive(r) {
  return `<h3>What does the archive support?</h3>
   <p>Blaber played Gragas jungle ${r.opportunity.starts} times in ${r.games} earlier Cloud9 games. The earlier LCS sample has ${r.opportunity.leagueStarts} jungle Gragas starts. Even adding the ${r.priorGrants} extra role assignments with an earlier start by the Cloud9 player gives ${r.priorGranted.covering} covering ${r.priorGranted.covering === 1 ? 'ban' : 'bans'}.</p>
   <p>After the search we checked two of his games with this pick in spring 2023. They show prior experience. The patch, jungle clear and current form still need review.</p>
   <div class="rcLinks">${old()}</div>`
}

export function trials(ctx, s) {
  const r = s.reserve
  const plan = selected(r)?.menu
  const rows = Object.entries(r.responses).sort(
    ([a, x], [b, y]) => x.answers - y.answers || a.localeCompare(b),
  )
  return `<div class="eyebrow">Model · Annie and Jax banned</div>
    <h3>${count(r)} of ${totals(r)} fourth picks covered.</h3>
    <p>${r.allowed.covering} of ${r.allowed.total} available Cloud9 bans answer every Liquid fourth. ${
      r.covered
        ? `The minimum is ${r.policy.minimum} fixed lineups. There are ${r.policy.alternatives} shortest menus across ${r.policy.choices} eligible assignments. This menu checks ${plan.terminals} complete draft endings independently of which last pick Liquid chooses.`
        : `With Jax banned, ${r.policy.missing.join(' and ')} still gets through. Each count below requires one answer to hold against every remaining last pick.`
    } </p>
    ${!r.covered ? inspectFails(r) : `<p>Each lineup fixes two picks, all five roles and map jobs. The menu keeps your Wukong response, then favors proven roles and fewer player changes. Select a fourth pick to inspect its last picks.</p>`}
    <div class="prBans">${rows
      .map(([name, response]) => {
        const c = plan?.cards.find((p) => p.use[name])
        return `<button class="plain" data-do="wvBranch" data-val="${name}">
         ${portrait(name)} ${name}<small>${c ? pairName(c) : response.answers === 1 ? '1 answer' : response.answers + ' answers'}</small>${ctx.icon('arrow', 15)}
      </button>`
      })
      .join('')}</div>
    ${r.covered ? inspectFails(r) : ''}
    ${archive(r)}`
}

export function fourthProof(ctx, s, pick) {
  const r = s.reserve
  const row = r.responses[pick]
  const menu = selected(r)?.menu
  const c = menu?.cards.find((card) => card.use[pick])
  if (!row) throw Error('Select a legal fourth pick.')
  const label = `<div class="eyebrow">Model · after Annie and Jax bans</div>
    <h3>${row.answers === 1 ? '1 answer' : row.answers + ' answers'} to ${pick}.</h3>
    <p>Passing plans by route · ${row.side} side, ${row.river} river. Each pair must hold against every available last pick.</p>`
  const back = ctx.button('wvTrials', 'Inspect every fourth ' + ctx.icon('arrow', 16), 'textlink')
  if (!c) return label + (!row.answers ? inspectFails(r) : '') + back
  const roles = ['Top', 'Jungle', 'Mid', 'Bot', 'Support']
  const side = c.assignment.mode === 'side'
  const starts = c.tools.start.length
  const reach = c.tools.reach.length
  return `${label}
    <h3>${pairName(c)}</h3><p>${stance(c)}</p>
    <p>${c.together} earlier Cloud9 games with this pair. This exact plan answers ${c.covers.length} fourths. Remove it from this menu and ${c.necessary.join(', ')} ${c.necessary.length === 1 ? 'gets' : 'get'} through.</p>
    <div class="tablewrap"><table class="prAudit"><thead><tr><th>Role</th><th>Player</th><th>Champion</th><th>Prior starts</th></tr></thead>
    <tbody>${roles.map((k) => `<tr><td>${k}</td><td>${s.data.players.F[k]}</td><td>${portrait(c.assignment.mapping[k])} ${c.assignment.mapping[k]}</td><td>${c.starts[k]}</td></tr>`).join('')}</tbody></table></div>
    <h3>${c.use[pick].length} legal last picks</h3>
    <p>${side ? `The four need at least one way out for each engage. They have ${c.tools.reset.length} here.` : `Cloud9 has ${starts} starts and ${reach} ways to dive. Require more starts than Liquid’s resets or more dive threats than frontliners.`}</p>
    <div class="tablewrap"><table class="prAudit"><thead><tr><th>Liquid last</th><th>${side ? 'Engage' : 'Resets'}</th><th>${side ? 'Peel left' : 'Frontliners'}</th></tr></thead>
    <tbody>${c.use[pick]
      .map((last) => {
        const tools = r.lastTools[pick][last]
        return `<tr><td>${portrait(last)} ${last}</td><td class="rcWrap">${join(side ? tools.start : tools.reset)}</td><td>${side ? c.tools.reset.length - tools.start.length : join(tools.anchor)}</td></tr>`
      })
      .join('')}</tbody></table></div>
    <div class="row">${back} ${pick === r.fourth ? ctx.button('wvSelectDrill', 'Choose a rehearsal', 'primary') : ''}</div>`
}
