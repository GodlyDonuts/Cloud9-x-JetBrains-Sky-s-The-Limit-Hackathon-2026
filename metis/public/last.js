import { portrait } from './map.js'
import { gallery } from './riot/gallery.js'
import { link, video } from './proof.js'

const source = (seconds, label, earlier = false) =>
  link(video(earlier ? 'hErVp3fXIEc' : 'SO-B2H9Pko4', seconds), label)
const when = (g) =>
  new Date(g.at.slice(0, 10) + 'T12:00Z').toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  })
const team = (name) =>
  ({
    'Team Liquid': 'TL',
    Cloud9: 'C9',
    'Shopify Rebellion': 'SR',
    FlyQuest: 'FLY',
    Sentinels: 'SEN',
    Dignitas: 'DIG',
  })[name] || name
const priorIndex = (d) =>
  d.old.slice().sort((a, b) => a.blocked.game - b.blocked.game || a.blocked.turn - b.blocked.turn)
const artist = (name, cls = '') =>
  gallery[name] ? `<img class="${cls}" src="riot/${gallery[name]}" alt="" draggable="false">` : ''
const detail = (row) => row.at20.chosen + ' / ' + row.at20.open
const plate = (name) => `<span class="lpUnit">${portrait(name)}${name}</span>`
const pin = `<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M5 11h14v10H5zM8 11V7a4 4 0 018 0v4M12 14v4"/></svg>`
const out = `<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="9"/><path d="M5 19L19 5"/></svg>`

function lost(d, r) {
  const b = r.blocked
  return `G${b.game} · ${team(b.seat === 'F' ? d.firsts[b.game - 1] : d.firsts[b.game - 1] === d.first ? d.second : d.first)} ${b.kind === 'ban' ? 'ban' : 'pick'}`
}

function mast(ctx, s) {
  const { button, icon, date } = ctx,
    d = s.d
  return `<div class="lpMast">
  <a href="#wave">${icon('back', 15)} Match study</a>
  <div class="lpLineup">${d.first} <em>vs</em> ${d.second}</div>
  <div class="lpMeta">LCS PLAYOFFS　/　${date(d.at)}　/　G${d.game}<span>　/　${d.patch}</span></div>
  <a href="#read">Two names ${icon('arrow',15)}</a>
  ${button('lpDraft', icon('book', 17) + ' Full draft', 'plain')}
  ${s.choice || s.reveal || s.depth === 2 ? button('lpReset', icon('reset', 15) + ' Reset', 'plain') : ''}
 </div>`
}
function picks(d, s) {
  const row = (seat, ids) =>
    `<div><b>${seat}</b>${ids.map((i) => `<span title="Turn ${i} · ${d.prefix[i - 1]}">${portrait(d.prefix[i - 1])}<span class="srOnly">${d.prefix[i - 1]}</span></span>`).join('')}${ids.length === 4 ? (s.reveal ? plate(s.reveal) : `<i class="lpUnknown" aria-label="Last pick open">?</i>`) : ''}</div>`
  return `<div class="lpFullFives">${row('C9', [7, 10, 11, 18, 19])}${row('TL', [8, 9, 12, 17])}</div>`
}
function missing(ctx, d) {
  const { button, icon } = ctx
  const older = priorIndex(d)
  const fourth = d.prefix[16]
  return `<div class="lpFrieze">
  <div class="lpLead">${artist(fourth)}
  <div class="lpCaption">
   <div class="lpMeta">${d.players.Jungle}　/　${fourth}</div>
   <h1>The fourth<br><em>partner.</em></h1>
  </div></div>
  <div class="lpBlades">${older
    .map(
      (r, i) => `<button class="lpBlade lpBlade${i + 1} plain" data-do="lpMissing" data-val="${r.name}">
    ${artist(r.name)}<span class="lpNumber">0${i + 1}</span>
    <span class="lpSlash"><i></i>${r.blocked.kind === 'ban' ? out : pin}<i></i></span>
    <span class="lpBladeText"><b>${r.name}</b><span>${lost(d, r)}</span></span>
  </button>`,
    )
    .join('')}</div>
  </div>
  <div class="lpPremise">
   <p>${d.priorFourth.length === 4 ? 'Four' : d.priorFourth.length} earlier games on Naafiri. Morgan paired her with ${older.length === 3 ? 'three' : older.length} tops. <strong>All three were gone before Liquid picked her.</strong></p>
   ${button('lpMissing', 'Trace the picks ' + icon('arrow', 16), 'textlink')}
  </div>`
}
function select(ctx, s) {
  const d = s.d
  const { button, icon } = ctx
  const arr = s.depth === 2 ? s.thin.candidates : d.candidates
  const selected = arr.find((c) => s.choice === c.name)
  const count = arr.length
  return `<section class="lpCall">
  <div class="lpAsk">
    <div class="lpMeta">${icon('Top', 18)} Morgan　/　Turn 20</div>
    <h2>Who goes top?</h2>
    <div class="lpFilter">Min. team picks
     ${[1, 2].map((n) => `<button data-do="lpDepth" data-val="${n}" aria-pressed="${s.depth === n}">${n}</button>`).join('')}
     ${button('lpMethod', 'Pool rules', 'plain')}
    </div>
  </div>
  <div class="lpSlate">
   <div class="lpFaces" aria-label="Eligible last picks" role="group" data-count="${count}">${arr.map((r) => `<button class="plain lpChoice" aria-pressed="${s.choice === r.name}" data-do="lpChoose" data-val="${r.name}"><span>${portrait(r.name)}</span>${r.name}</button>`).join('')}</div>
   <div class="lpDetail" role="status">${selected ? button('lpScout', `<b>${selected.name}</b>  ·  ${selected.starts.length} Morgan start${selected.starts.length !== 1 ? 's' : ''}  ·  ${selected.last} at turn 20 ${icon('arrow', 14)}`, 'plain', selected.name) : `<span>${arr.length} eligible tops · Each has at least one Morgan start.</span>`}</div>
  </div>
  <div class="lpButtons">
   ${selected ? button('lpReveal', `Lock ${selected.name} ${icon('arrow', 17)}`, 'primary') : button('lpScout', 'See the evidence ' + icon('arrow', 17), 'primary')}
   ${selected ? button('lpScout', 'Compare the field', 'textlink') : button('lpSkip', 'Reveal without a call', 'plain')}
  </div>
 </section>`
}

function scout(ctx, s, name) {
  const { button, icon } = ctx
  const d = s.d,
    selected = d.candidates.find((c) => c.name === name)
  const shown = s.depth === 2 ? s.thin.candidates : d.candidates
  return `<div class="lpNotes">
  <p class="lpMeta">Team Liquid　/　${d.theirGames} earlier LCS games　/　${d.theirSeries} series</p>
  <h3>The case for each top</h3>
  <p>Compare the players’ actual starts, how often Liquid took the champion at the last turn when still available, and who Liquid banned late in its previous series.</p>
  <div class="lpCompare">
   <div><span>Champion</span><span>Morgan starts</span><span>At 20</span><span>TL last / open</span><span>Recent bans</span></div>
   ${shown.map((r) => button('lpScout', `<span>${plate(r.name)}</span><b>${r.starts.length}</b><b>${r.last}</b><b>${detail(r)}</b><b>${r.priorBans}</b>`, 'plain' + (r === selected ? ' lpSeen' : ''), r.name)).join('')}
  </div>
  <p class="lpAside">“Open” counts games among ${d.theirSecond} second-selection drafts where the champion was still free at turn 20, including games with top already filled. Select a row for its game records.</p>
  ${
    selected
      ? `<div class="lpRecord">
    <h3>${plate(name)}</h3>
    <p>${selected.at20.unreleased ? selected.at20.unreleased + ' games predate the champion. ' : ''}${selected.at20.locked} series locks and ${selected.at20.earlier} earlier actions left ${name} open ${selected.at20.open} times. Liquid took ${name} last ${selected.at20.chosen} time${selected.at20.chosen === 1 ? '' : 's'}.</p>
    ${selected.starts.map((g) => `<div class="lpLog"><span>${when(g)} · ${team(g.vs)} G${g.game}</span><span>Pick ${g.turns[name]}</span><span>Jungle　${plate(g.teammates.Jungle)}</span></div>`).join('')}
    ${selected.lateBans.length ? `<h4>Liquid’s own late bans of ${name}</h4>${selected.lateBans.map((g) => `<div class="lpLog"><span>${when(g)} · ${team(g.vs)} G${g.game}</span><span>Ban ${g.turns[name]}</span><span>${g.seat === 'S' ? 'Second' : 'First'} selection</span></div>`).join('')}` : ''}
    ${!s.reveal && shown.some((r) => r.name === selected.name) ? button('lpChoose', 'Call ' + name + ' ' + icon('arrow', 15), 'primary', name) : ''}
  </div>`
      : ''
  }
  ${button('lpHistory', 'Compare the earlier openings ' + icon('arrow', 16), 'textlink')}
 </div>`
}

function old(ctx, d, name) {
  const { button, icon } = ctx
  return `<div class="lpNotes"><p class="lpMeta">Josedeodo　×　Morgan</p>
  <h3>Four games, three tops</h3>
  <p>Before this series, all four Liquid Naafiri picks came in the first pick phase. In this game she arrives at turn 17, after all ten bans.</p>
  ${priorIndex(d)
    .filter((r) => !name || r.name === name)
    .map(
      (r) => `<div class="lpRecord">
    <h4>${plate(r.name)}<span>${lost(d, r)} · Turn ${r.blocked.turn}</span></h4>
    ${r.games.map((g) => `<div class="lpLog"><span>${when(g)} · ${team(g.vs)} G${g.game}</span><span>Naafiri ${g.turns.Naafiri}</span><span>${r.name} ${g.turns[r.name]}</span></div>`).join('')}
  </div>`,
    )
    .join('')}
  <p>Game one and two picks remove champions from both teams’ pools. The earlier bans expire. The third top, Renekton, fell to Cloud9’s own ban.</p>
  ${name ? button('lpMissing', 'Show all three tops', 'textlink') : button('lpDraft', 'See the turn order ' + icon('arrow', 15), 'textlink')}
 </div>`
}
const earlierCue = { 2: 3301, 3: 5475, 4: 7544 }
function previous(ctx, s) {
  const { button, icon } = ctx
  const d = s.d
  return `<div class="lpNotes">
   <div class="lpMeta">Earlier LCS evidence　/　before ${d.cutoff}</div>
   <h3>What did Liquid face?</h3>
   <p>${d.similar.length} of ${d.theirGames} earlier games shared at least two of Cloud9’s opening three. Only ${d.similar.filter((g) => g.sameSeat && g.samePatch).length} also shared the patch and selection order.</p>
   ${d.similar
     .map(
       (
         g,
       ) => `<div class="lpRecord"><h4>${when(g)} · ${team(g.vs)} G${g.game} <span>${g.patch}　/　TL ${g.seat === 'S' ? 'second' : 'first'}</span></h4>
    <p class="lpTeam">${g.them
      .slice(0, 3)
      .map((c) => `<span class="${g.shared.includes(c) ? 'lpSeen' : ''}">${plate(c)}</span>`)
      .join('')}</p>
    <p>TL opened ${g.us.slice(0, 3).join(', ')}. Their late bans were ${g.bans.join(' and ')}.</p></div>`,
     )
     .join('')}
   <h3>The previous series</h3>
   ${d.prior.map((g) => `<div class="lpLog"><span>${when(g)} · ${team(g.vs)} G${g.game}</span><span>${g.bans.join(' · ')}</span><span>${earlierCue[g.game] ? source(earlierCue[g.game], 'Check bans', true) : 'First game'}</span></div>`).join('')}
   <p>This is the full series before the Cloud9 game. All four games enter the comparison. A ban might reflect what Liquid feared facing or which flex they wanted to keep. We can’t infer intent.</p>
   ${button('lpScout', 'Compare the tops ' + icon('arrow', 14), 'textlink')}
  </div>`
}
function draft(ctx, s) {
  const d = s.d
  const order = 'FSFSFSFSSFFSSFSFSFFS'
  const turns = [...d.prefix, ...(s.reveal ? [s.reveal] : [])]
  return `<div class="lpNotes"><div class="lpMeta">LCS game ${d.game}　/　Patch ${d.patch}</div><h3>${d.first} <em>vs</em> ${d.second}</h3>
 <p>Cloud9 chose first on red. Liquid had the very last pick on blue. ${d.locks.length} champions left both pools after games one and two.</p>
 <div class="lpTurnLog">${Array.from(
   { length: 20 },
   (_, i) => `<div>
 <small>${String(i + 1).padStart(2, '0')}</small>
 <b>${order[i] === 'F' ? 'C9' : 'TL'}</b>
 <span>${i < 6 || (i >= 12 && i < 16) ? 'Ban' : 'Pick'}</span>
 ${turns[i] ? plate(turns[i]) : '<em>Withheld</em>'}
 </div>`,
 ).join('')}</div>
 <h4>Shared locks</h4><div class="lpTeam">${d.locks.map(plate).join('')}</div>
 <p>Public draft log · ${ctx.date(d.at)}. ${source(s.reveal ? 337 : 302, s.reveal ? 'See all ten picks' : 'Open video · spoilers')}</p>
 </div>`
}
function method(ctx, s) {
  return `<div class="lpNotes">
  <h3>Who makes the list?</h3>
  <p>The board stops at the nineteenth action of a real LCS draft. The eligible tops come from all complete role assignments compatible with Liquid’s four champions, using the starters last seen before this series.</p>
  <p>The base rule requires a previous start by the same player in that role, plus one earlier team pick. Raise that to two team picks to see how much the slate depends on one-offs. Either rule can miss new practice.</p>
  <p>Each partner in the lead image is a top that Morgan actually played with Josedeodo’s Naafiri. This question came from studying the recorded draft. It’s a blind exercise for the viewer and provides no test of predictive accuracy.</p>
  <p>Prior evidence excludes the entire series, late games and a six-hour buffer. The opening is observed. Candidate pools and ban changes are computed.</p>
  ${ctx.button('lpScout', 'Compare the evidence', 'primary')}
 </div>`
}

function answer(ctx, s) {
  const { button, icon } = ctx
  const d = s.d
  const chosen = s.reveal
  const r = d.candidates.find((c) => c.name === chosen)
  const bans = d.prior.filter((g) => g.bans.includes(chosen))
  const opponent = d.similar.find((g) => g.sameSeat && g.samePatch)
  const matching = opponent.shared.join(' and ')
  return `<section class="lpReveal">
   <div class="lpRevealArt">
     ${artist(chosen)}
     <div class="lpCaption">
      <div class="lpMeta">${portrait(chosen)} ${s.choice ? `Your call　/　${s.choice}　·　${s.choice === chosen ? 'Match' : 'Miss'}` : 'Recorded draft　/　Turn 20'}</div>
      <h1>It was <em>${chosen}.</em></h1>
      <p>Morgan’s first ${chosen} game with Naafiri in this LCS sample. Both earlier ${chosen} starts came at the last pick.</p>
      ${source(337, 'Watch the reveal')}
     </div>
   </div>
   <div class="lpSequence">
    <div class="lpMeta">Seven days earlier　/　Liquid vs ${team(opponent.vs)}</div>
    <h2>They’d just banned him <em>three games in a row.</em></h2>
    <div class="lpChain">${bans.map((g) => `<div>${portrait(chosen)}<b>G${g.game}</b>Ban ${g.turns[chosen]}</div>`).join('')}</div>
    <p>In game ${opponent.game}, Liquid had already picked Naafiri. Facing ${matching}, they banned ${chosen}. Same patch, same seat, new answer.</p>
    ${button('lpHistory', 'Compare the drafts ' + icon('arrow', 16), 'textlink')}
   </div>
  </section>
  <div class="lpPivot">
   <div><div class="lpMeta">Change Cloud9’s final ban</div><h2>Take ${chosen} away?</h2></div>
   <div><p>You give ${d.original} back. Hold the following three picks fixed to see what else changes.</p>
   ${button('lpScout', `${r.last} last picks · ${r.at20.open} opportunities　↗`, 'plain', chosen)}</div>
   ${button('lpSwap', 'Ban ' + chosen + ' ' + icon('arrow', 17), 'primary', chosen)}
  </div>
  <p class="lpAside">This case was selected after review. The ban sequence is a scouting clue. It doesn’t establish intent or predictive accuracy.</p>`
}
function trade(ctx, s) {
  const { button, icon, choices } = ctx
  const r = s.swap
  const d = s.d
  const removed = r.prefix[15]
  const opens = r.candidates.filter((a) => !d.candidates.some((b) => b.name === a.name))
  const closes = d.candidates.filter((a) => !r.candidates.some((b) => b.name === a.name))
  const additions = opens[0]
  const current = r.candidates
  const n = current.length - d.candidates.length
  const observed = removed === d.original
  const newLead = observed ? s.reveal : additions?.name || d.original
  return `<section class="lpTrade">
   <div class="lpTradeArt">
   ${artist(newLead)}
   <div class="lpCaption">
    <div class="lpMeta">${observed ? 'Observed board' : 'What if'}　/　Turn 16 · C9 bans ${removed}</div>
    <h1>${observed ? 'Back to' : newLead + ' is'} <em>${observed ? d.original + '.' : 'open.'}</em></h1>
    <p>${additions ? `Morgan has ${additions.starts.length} earlier ${newLead} starts. ${additions.last} came at the last turn. ${additions.priorTogether ? 'He has played it with Naafiri.' : 'None came beside Naafiri.'}` : 'The original board leaves the recorded top available.'}</p>
   </div>
   </div>
   <div class="lpCost">
    <label for="lpBan" class="lpMeta">Replace the ${d.original} ban</label>
    <div class="lpSwap">${portrait(removed)}<select id="lpBan">${choices(r.bans, removed)}</select>
    ${button('lpSwap', 'Restore ' + d.original, 'textlink', d.original)}</div>
    <p>Hold ${d.prefix.slice(16).join(', ')} fixed. This leaves ${r.bans.length} legal ban choices including the original.</p>
    <h2>${d.candidates.length} <span>→</span> ${current.length} tops</h2>
    <div class="lpTeam">${current.map((c) => `<span class="${opens.includes(c) ? 'lpGain' : ''}">${plate(c.name)}</span>`).join('')}</div>
    <p>${opens.length ? 'Opens ' + opens.map((r) => r.name).join(', ') + '. ' : ''}${closes.length ? 'Removes ' + closes.map((r) => r.name).join(', ') + '. ' : ''}${observed ? 'Original board.' : n ? 'The slate changes size.' : 'Same number of candidates.'}</p>
    ${removed !== s.reveal ? button('lpSwap', 'Ban ' + s.reveal + ' again', 'textlink', s.reveal) : ''}
   </div>
  </section>
  <div class="lpPivot">
    <div><div class="lpMeta">Release the next three picks</div><h2>What if Liquid pivots?</h2></div>
    <p>Allow all ${r.bans.length + 3} legal bans. After ${removed}, Liquid has ${r.alternatives.length} alternatives to Naafiri that leave both teams a full lineup.</p>
    ${button('lpBranch', 'Examine fourth picks ' + icon('arrow', 17), 'primary')}
  </div>
  ${button('lpBack', 'Back to the reveal', 'textlink')}`
}
function pivots(ctx, s) {
  const { button, icon } = ctx
  const d = s.swap
  return `<div class="lpNotes"><p class="lpMeta">Counterfactual　/　C9 bans ${d.prefix[15]}</p>
 <h3>Liquid can switch</h3>
 <p>Each row leaves a complete assignment for both sides. The counts use the same player pools as the replay. A partner is an earlier teammate champion played together by these players in these roles, still available now.</p>
 ${d.alternatives.some((c) => c.shown) ? button('lpFork', 'Can we take both their partners? ' + icon('arrow', 15), 'primary', d.alternatives.find((c) => c.shown).fourth) : ''}
 <div class="lpTurnLog lpPivots">${d.alternatives.map((c) => button('lpFork', `<span>${plate(c.fourth)}</span><span>${c.partners.length} prior</span><span>${c.lasts} open ${icon('arrow', 13)}</span>`, 'plain', c.fourth)).join('')}</div>
 ${button('lpDraft', 'Review the original board ' + icon('arrow', 15), 'textlink')}
 </div>`
}

export function lastDesk({ api, active, render, show, close, focus, ctx, fail, partners }) {
  let s = { d: null, thin: null, depth: 1, choice: '', reveal: '', swap: null },
    token = 0,
    loading = false,
    error = ''
  async function boot() {
    if (loading || error) return
    loading = true
    try {
      const [d, thin] = await Promise.all([api('last'), api('last', { depth: 2 })])
      s.d = d
      s.thin = thin
    } catch (e) {
      error = e.message
      fail(e)
    } finally {
      loading = false
      if (active()) render()
    }
  }
  function paint(title = false) {
    close()
    if (!active()) return
    render()
    if (title) {
      window.scrollTo(0, 0)
      focus('h1')
    }
  }
  function view() {
    if (error) return `<p class="load">${ctx.esc(error)} ${ctx.button('lpRetry', 'Retry')}</p>`
    if (!s.d) {
      boot()
      return '<p class="load">Reading the first nineteen actions…</p>'
    }
    const d = s.d
    const content = s.swap ? trade(ctx, s) : s.reveal ? answer(ctx, s) : missing(ctx, d) + select(ctx, s)
    return `<article class="lastDesk">
     ${mast(ctx, s)}
     ${content}
     <div class="lpUnder">
       ${s.swap ? '<span class="lpRecorded">Recorded</span>' : ''}${picks(d, s)}
       ${ctx.button('lpDraft', 'Recorded board ' + ctx.icon('arrow', 15), 'plain')}
       ${ctx.button('lpMethod', 'Evidence rules', 'plain')}
       <a href="#switch" class="swPortal">The Xin Zhao switch ${ctx.icon('arrow', 15)}</a>
       <a href="#wave">Replay the bans ${ctx.icon('arrow', 15)}</a>
     </div>
     <footer><span>MĒTIS　/　Last pick</span>${ctx.button('about', 'Sources & assumptions　↗', 'plain')}</footer>
   </article>`
  }
  async function act(key, value) {
    const t = ++token
    const d = s.d
    if (key === 'lpRetry') {
      error = ''
      await boot()
      return
    }
    if (!d) return
    if (key === 'lpDraft') return show('Turn by turn', draft(ctx, s), true)
    if (key === 'lpMethod') return show('Evidence rules', method(ctx, s))
    if (key === 'lpMissing') return show('Missing partners', old(ctx, d, value))
    if (key === 'lpScout') {
      show('Morgan’s top picks', scout(ctx, s, value), true)
      if (value) {
        const record = document.querySelector('dialog .lpRecord h3')
        if (record) {
          record.tabIndex = -1
          record.focus({ preventScroll: true })
          record.scrollIntoView({ block: 'center' })
        }
      }
      return
    }
    if (key === 'lpHistory') return show('Earlier openings', previous(ctx, s), true)
    if (key === 'lpDepth') {
      s.depth = Number(value)
      if (s.depth === 2 && !s.thin.candidates.some((c) => c.name === s.choice)) s.choice = ''
      paint()
      return
    }
    if (key === 'lpChoose') {
      if (!d.candidates.some((r) => r.name === value) || s.reveal) return
      s.choice = value
      paint()
      if (innerWidth <= 780) document.querySelector('.lpButtons')?.scrollIntoView({ block: 'nearest' })
      return
    }
    if (key === 'lpReveal' || key === 'lpSkip') {
      if (!s.choice && key !== 'lpSkip') return
      const data = await api('last-record', { id: d.id })
      if (t !== token || !active()) return
      s.reveal = data.last
      paint(true)
      return
    }
    if (key === 'lpSwap' || key === 'lpBan') {
      const r = await api('last', { id: d.id, ban: value })
      if (t !== token || !active()) return
      s.swap = r
      paint(key !== 'lpBan')
      return
    }
    if (key === 'lpFork')
      return partners({
        branch: { id: d.id, first: s.swap.prefix[14], second: s.swap.prefix[15], fourth: value },
      })
    if (key === 'lpBranch') return show('Alternative fourth picks', pivots(ctx, s), true)
    if (key === 'lpBack') {
      s.swap = null
      paint(true)
      return
    }
    if (key === 'lpReset') {
      Object.assign(s, { depth: 1, choice: '', reveal: '', swap: null })
      paint(true)
    }
  }
  function fromRead(answer) {
    token++
    Object.assign(s, { depth: 1, choice: '', reveal: answer, swap: null })
  }
  return { view, act, fromRead }
}
