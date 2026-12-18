import { gallery } from './riot/gallery.js'
import { portrait } from './map.js'
import { eventName, club, person, selection, study, credits } from './returns-audit.js'

const labels = (d, prior = false) =>
  (d.seat === 1) !== (prior && d.swapped) ? [d.other, d.club] : [d.club, d.other]
const rank = (order, c) => order.indexOf(c) + 1
const ip = (i, n = 2) => String(i).padStart(n, '0')
const gameId = () => location.hash.match(/^#returns\/(\d+)$/)?.[1]
const hero = (d, answer, { icon }) => {
  const tie = d.full[0] === d.history[0]
  const feature = (c, model) => {
    const line = tie ? 'Both models agree' : model ? 'With earlier bans' : 'History alone'
    const picked = answer && answer.choice === c
    const caption = answer
      ? answer.picks.includes(c)
        ? 'Picked by ' + club(d.club)
        : answer.opposing.includes(c)
          ? 'Taken by ' + club(d.other)
          : 'Outside the opening'
      : 'Choose ' + c
    const call = `<span class="rtModel">${line}</span><span class="rtName" style="--letters:${c.length}">${c}</span>
        <span class="rtChoose">${caption} ${answer ? (picked ? '· Your call' : '') : icon('arrow', 20)}</span>`
    const content = `<img alt="" src="riot/${gallery[c]}" fetchpriority="high" draggable="false"><span class="rtShade"></span>
        <span class="rtType">${call}</span>`
    const pos = `rtPrint ${model ? 'rtLeft' : 'rtRight'} ${answer ? (answer.picks.includes(c) ? 'rtPicked' : 'rtMiss') : ''}`
    return answer
      ? `<div class="${pos}">${content}</div>`
      : `<button class="plain ${pos}" data-do="rtCall" data-val="${c}">${content}</button>`
  }
  return `<div class="rtHero ${tie ? 'rtSolo' : 'rtDouble'} ${answer ? 'rtAfter' : ''}">${feature(d.full[0], true)}${tie ? '' : feature(d.history[0], false)}</div>`
}

function bans(d, ctx) {
  const { button, icon } = ctx
  const groups = (prior) => {
    const teams = labels(d, prior)
    return (prior ? d.previous_bans : d.current_bans)
      .map(
        (group, i) => `<div class="rtBanRow">
        <span class="rtTeam">${club(teams[i])}</span>${group
          .map((c) => {
            const free = prior && d.released[i].includes(c)
            return `<span class="rtBan ${prior ? (free ? 'rtFree' : 'rtAgain') : ''}">${person(c)}${free ? '<i>Open</i>' : ''}</span>`
          })
          .join('')}</div>`,
      )
      .join('')
  }
  const n = d.released.flat().length
  return `<div class="rtLedger">
      <div class="rtIntro">
        <span class="rtLabel">Previous opening bans</span>
        <h2>${n} of 6 <em>open.</em></h2>
        <p>${d.swapped ? 'First selection changed teams.' : club(labels(d)[0]) + ' kept first selection.'} Bans expire between games.</p>
        ${button('rtLocks', d.prior_picks.length + ' Fearless locks ' + icon('arrow', 14), 'plain')}
      </div>
      <div class="rtGroup"><div class="rtLabel">Game ${d.game - 1}　·　First six bans</div>${groups(true)}</div>
      <div class="rtGroup"><div class="rtLabel">Game ${d.game}　·　Current bans</div>${groups(false)}</div>
   </div>`
}
const reason = (d, c) => {
  const g = d.signals[c],
    k = g.own || g.own_late ? d.club : g.opposing || g.opposing_late ? d.other : null
  return [
    k && club(k) + ' · ' + (g.own_late || g.opposing_late ? 'late' : 'opening'),
    g.earlier_count && g.earlier_count + ' earlier',
  ]
    .filter(Boolean)
    .join(' + ')
}
function memory(d, ctx) {
  const { button, icon } = ctx
  const named = d.full.filter((c) => d.signals[c])
  const candidate = d.projection[0]
  const first = d.full[0]
  const erased = d.mask.length
  const col = (t, v) =>
    `<div><div class="rtLabel">${t}</div><ol>${v
      .slice(0, 5)
      .map((name, i) => `<li><span>${ip(i + 1)}</span>${person(name)}</li>`)
      .join('')}</ol></div>`
  return `<section class="rtMemory" aria-label="Recompute the ranks">
       <div class="rtIntro">
         <div class="rtLabel">Sensitivity test</div>
         <h2>Erase a <em>ban.</em></h2>
         <p>Hide a champion’s earlier bans from the model. The draft and fitted weights stay fixed. See who rises to first.</p>
         <p>${first} ranks <b>${rank(d.without, first)}</b> with all earlier bans masked and <b>1</b> with all of them visible.</p>
         ${button('rtDetail', 'How the models differ ' + icon('arrow', 15), 'plain')}
       </div>
       <div class="rtSignal">
         <div class="rtLabel"><span>Remember earlier bans</span>${button('rtAll', erased ? 'Restore all' : 'Erase all', 'plain')}</div>
         <div class="rtSignals">${named
           .map(
             (
               c,
             ) => `<button class="plain rtSwitch" data-do="rtMask" data-val="${c}" aria-pressed="${!d.mask.includes(c)}">
             ${person(c)} <span>${reason(d, c)}</span><i aria-hidden="true"></i></button>`,
           )
           .join('')}</div>
       </div>
       <div class="rtExperiment">${col('Full model', d.full)}${col(erased ? 'After erasing ' + erased : 'Your test', d.projection)}
         <p role="status">${erased ? (first === candidate ? first + ' stays first.' : candidate + ' replaces ' + first + '.') : 'Choose a ban to test.'} This test leaves the study scores unchanged.</p>
       </div>
    </section>`
}

function reveals(d, r, ctx) {
  const { button, icon } = ctx
  const top = d.warnings.ban_history[0]
  const line = (
    name,
    picks,
    focus,
  ) => `<div class="rtActual"><div class="rtLabel">${club(name)}　·　${selection(focus ? d.seat : 1 - d.seat)} selection</div>
       <div>${picks.map((c) => `<span class="${r.choice === c ? 'rtMine' : ''}">${person(c)}</span>`).join('')}</div></div>`
  const title = r.choice
    ? r.correct
      ? club(d.club) + ' took ' + r.choice + '.'
      : r.opposing.includes(r.choice)
        ? club(d.other) + ' got ' + r.choice + '.'
        : r.choice + ' missed.'
    : 'The opening six.'
  const paired =
    r.example === 'gain'
      ? 'See the biggest miss'
      : r.example === 'loss'
        ? 'See the biggest gain'
        : 'Open the featured pair'
  return `<div class="rtResult">
     <div class="rtPlays"><div class="rtIntro">
       <span class="rtLabel">Observed　·　${r.choice ? 'Your call' : 'ChainCC draft'}</span>
       <h2 tabindex="-1">${title}</h2></div>
       ${line(d.club, r.picks, true)}${line(d.other, r.opposing, false)}
     </div>
     <div class="rtRead"><div>
        <p>${r.example ? `<b>Largest ${r.example === 'gain' ? 'correction' : 'new miss'}.</b> ${d.full[0]} climbed from ${rank(d.history, d.full[0])} to 1. ` : ''}Prior bans with history as a tiebreaker named <b>${top}</b>${r.hits.ban_history ? ' and hit.' : ' and missed.'} Across all ${d.total} decisions that rule scored ${r.totals.ban_history}, the series model ${r.totals.series}.</p>
        ${credits(r)}
        ${r.missing ? '<p>One actual pick was outside the ranking pool. It stayed in the denominator.</p>' : ''}
     </div>
     <div class="rtMove">${d.ref === 'LOLTMNT02_479631' ? `${button('rtGo', paired, 'plain', d.partner)}<a class="rtInfernal" href="#infernal">Test the Vi finish ${icon('arrow', 18)}</a>` : button('rtStudy', 'Study results', 'plain') + button('rtGo', paired + ' ' + icon('arrow', 18), 'primary', d.partner)}</div></div>
   </div>`
}

function cover(d, r, ctx) {
  const { icon, button, date } = ctx
  const a = club(d.club),
    b = club(d.other),
    c = d.full[0],
    same = d.history[0] === c
  const num = rank(d.history, c)
  const info = d.swapped
    ? 'moved to ' + selection(d.seat).toLowerCase() + ' pick'
    : 'kept ' + selection(d.seat).toLowerCase() + ' pick'
  const patch = d.patch.replace(/^16\./, '26.')
  return `<article class="rtRoom">
    <div class="rtMeta">
      <div class="inkDate">${eventName(d.event)} 2026<i></i>${date(d.at).replace(' 2026', '')} UTC<i></i>Game ${d.game}<i></i>Patch ${patch}</div>
      <div class="rtControls">
      ${button('rtMenu', 'All ' + d.total + ' decisions ' + icon('down', 15), 'plain')}
      ${button('rtStudy', icon('book', 15) + ' Study results', 'plain')}
      <a href="#forecast">LCS scouting ${icon('arrow', 15)}</a>
      </div>
    </div>
    <div class="rtTitle">
        <div><h1>${d.club} <em>vs</em> ${d.other}</h1>
          <p>${a} ${info} on ${d.color.toLowerCase()} side. ${same ? 'Both models agree on one name.' : `Series bans move <b>${c}</b> from ${num} to <b>1</b> of ${d.choices}.`}</p>
        </div>
        <div class="rtBrief"><span class="rtLabel">${r ? 'Historical replay' : 'Your call'}</span><p>${r ? 'Opening picks revealed.' : 'Name one of ' + a + '’s first three picks.'}</p></div>
    </div>
    ${hero(d, r, ctx)}
    ${
      r
        ? reveals(d, r, ctx)
        : `<div class="rtBar">
        <p>${d.featured ? 'Featured reversal' : 'Decision ' + d.id + ' of ' + d.total}　<span>·</span>　After six bans, before any picks</p>
        <div>${button('rtOwn', 'Name another champion', 'plain')}${button('rtReveal', 'Reveal picks ' + icon('arrow', 16), 'plain')}</div>
    </div>`
    }
    ${bans(d, ctx)}
    ${memory(d, ctx)}
    <div class="rtEnd">
       <p>${eventName(d.event)}　/　${a} vs ${b}　/　Game ${d.game}　·　ChainCC, CC BY 4.0</p>
       <div>${button('rtDetail', 'Source & method', 'plain')}${button('rtMenu', 'Choose another draft ' + icon('arrow', 17), 'plain')}</div>
    </div></article>`
}

const note = (d, { date, button }) => `<div class="rtDossier">
  <div class="eyebrow">${eventName(d.event)}　/　${d.ref}</div>
  <h3>What changed?</h3>
  <p>History alone learns from earlier series. The other model was fitted separately with extra information about which team banned each champion earlier in this series. In both, we removed the six opening bans and all ${d.prior_picks.length} previous picks from consideration.</p>
  <p>Counts froze at the start of game one on ${date(d.freeze)} UTC. The latest start in the eligible history was ${date(d.latest)} UTC. Earlier games in this series enter separately. The selection order is independent of map side.</p>
  <p>Erasing a name zeros out that champion’s earlier ban signals for this series only. It keeps the same weights and the same ${d.choices} candidates. That can differ from training without the signals. For ${d.full[0]}, the two ranks are ${rank(d.without, d.full[0])} and ${rank(d.history, d.full[0])}.</p>
  <p>Rank one means the first champion to prepare for. It gives no odds of winning. This replay was constructed after the games from public ChainCC data under CC BY 4.0.</p>
  ${button('rtStudy', 'Compare all nine rules', 'primary')}
</div>`
const searchList = (d, { button }) => `<div class="rtDossier">
  <p>One name from ${d.choices} available candidates. Choose a champion to open the actual picks.</p>
  <input type="search" class="rtSearch" aria-label="Find a champion" placeholder="Search champions" autocomplete="off">
  <div class="rtNames">${[...d.full]
    .sort()
    .map((c) => button('rtCall', person(c), 'plain', c))
    .join('')}</div>
  <p class="rtNoMatches" hidden>No available champion matches this search.</p></div>`
const locked = (
  d,
) => `<div class="rtDossier"><p>Either team’s picks in earlier games are unavailable for the rest of this series. The old bans expire. Current bans still apply.</p>
    <div class="rtNames">${d.prior_picks.map(person).join('')}</div>
    <h3 class="subhead">Game ${d.game} · Selection order</h3>
    ${labels(d)
      .map((c, j) => `<p>${selection(j)}　·　${c} banned ${d.current_bans[j].join(', ')}.</p>`)
      .join('')}
    <h3 class="subhead">Game ${d.game - 1} · Previous bans</h3>
    ${labels(d, true)
      .map(
        (c, j) =>
          `<p>${selection(j)}　·　${c} banned ${d.previous_bans[j].join(', ')} in the opening and ${d.prior_late[j].join(', ')} later.</p>`,
      )
      .join('')}
  </div>`

function catalogue(rows, d, { button, date, icon }, opened) {
  const query = `<input type="search" class="rtSearch" aria-label="Find an event, team or game" autocomplete="off" placeholder="Search teams, event, game…">`
  return `<div class="rtDossier">
       <div class="row">${button('rtFeature', 'Featured pair', 'plain')}${button('rtGo', 'Companion draft ' + icon('arrow', 17), 'plain', d.partner)}</div>
       <p>Each team gets its own call before any picks. Opening the same game from the other bench can give away the answer. Featured games are the largest reversals.</p>
       ${query}
       <div class="rtMenu">${rows
         .map(
           (
             r,
           ) => `<button data-do="rtGo" class="plain ${r.id === d.id ? 'rtSelected' : ''}" data-val="${r.id}" data-alias="${club(r.club)} ${club(r.other)}">
        <span>${ip(r.id, 3)}</span>
        <span><b>${r.club}</b> vs ${r.other} <small>${eventName(r.event)} · ${date(r.at)} · Game ${r.game} · ${selection(r.seat)} pick</small></span>
        <span>${r.id === d.id ? 'Here' : opened.has(r.ref) ? 'Seen' : icon('arrow', 18)}</span>
       </button>`,
         )
         .join('')}</div>
       <p class="rtNoMatches" hidden>No matching drafts.</p></div>`
}

const clean = (raw) =>
  raw
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[^a-z0-9ø]+/g, '')
export function returnDesk({ api, show, close, render, focus, active, save, ctx }) {
  let d = null,
    current = null,
    answer = null,
    error = '',
    loading = '',
    request = 0,
    menu = null,
    summary = null
  const seen = new Map(),
    opened = new Set()
  const busy = (token) => token !== request || !active()
  async function load(id) {
    const token = ++request
    loading = id
    error = ''
    try {
      const r = await api('returns', id === 'feature' ? {} : { id: +id })
      if (token !== request) return
      d = r
      current = id
      answer = seen.get(d.id) || null
      if (active()) {
        render()
        focus('.rtTitle h1', false)
      }
    } catch (e) {
      if (token === request) {
        error = e.message
        if (active()) render()
      }
    } finally {
      if (token === request) loading = ''
    }
  }
  const dest = () => gameId() || 'feature'
  function view() {
    const id = dest()
    if (error)
      return `<div class="load">${ctx.esc(error)} ${ctx.button('rtFeature', 'Featured game', 'primary')}</div>`
    if (!d || id !== current) {
      if (loading !== id) load(id)
      return '<p class="load">Opening the frozen draft…</p>'
    }
    return cover(d, answer, ctx)
  }
  function openSearch(title, html) {
    show(title, html, true)
    document.querySelector('.rtSearch').focus({ preventScroll: true })
  }
  function search(el) {
    const root = el.closest('.rtDossier'),
      words = el.value.toLowerCase().trim().split(/\s+/).map(clean)
    let n = 0
    for (const btn of root.querySelectorAll('.rtNames button,.rtMenu button')) {
      const tags = (btn.textContent + ' ' + (btn.dataset.alias || '')).split(/\s+/).map(clean)
      if (btn.dataset.do === 'rtCall') tags.push(clean(btn.dataset.val))
      btn.hidden = !words.every((w) => tags.some((t) => t.includes(w)))
      if (!btn.hidden) n++
    }
    root.querySelector('.rtNoMatches').hidden = n > 0
  }
  async function act(key, value) {
    const { button } = ctx
    if (key === 'rtFeature' || key === 'rtGo') {
      close()
      error = ''
      const to = key === 'rtGo' ? '#returns/' + value : '#returns'
      if (location.hash !== to) {
        location.hash = to
      } else {
        render()
        window.scrollTo(0, 0)
        focus('.rtTitle h1', false)
      }
      return
    }
    if (!d) return
    const token = ++request
    switch (key) {
      case 'rtOwn':
        return openSearch('Your call for ' + club(d.club), searchList(d, ctx))
      case 'rtMenu': {
        menu ??= (await api('returns', { mode: 'menu' })).rows
        if (!busy(token)) openSearch('All ' + menu.length + ' decisions', catalogue(menu, d, ctx, opened))
        return
      }
      case 'rtLocks':
        return show(d.prior_picks.length + ' shared locks', locked(d))
      case 'rtStudy': {
        summary ??= await api('returns', { mode: 'audit' })
        if (!busy(token)) show('The scorecard', study(summary, d, answer, button), true)
        return
      }
      case 'rtDetail':
        return show('Behind the call', note(d, ctx))
      case 'rtExport':
        return save('metis-opening-audit.json', JSON.stringify(summary, null, 2) + '\n')
      case 'rtMask':
      case 'rtAll': {
        const mask =
          key === 'rtAll'
            ? d.mask.length
              ? []
              : Object.keys(d.signals)
            : d.mask.includes(value)
              ? d.mask.filter((c) => c !== value)
              : [...d.mask, value]
        const next = await api('returns', { id: d.id, mask })
        if (busy(token)) return
        d = next
        render()
        return
      }
      case 'rtReveal':
      case 'rtCall': {
        const choice = key === 'rtCall' ? value : null
        const r = await api('returns', { mode: 'reveal', id: d.id, choice })
        if (busy(token)) return
        close()
        seen.set(d.id, r)
        opened.add(d.ref)
        answer = r
        render()
        focus('.rtResult h2', true)
        return
      }
    }
  }
  return { view, act, search }
}
