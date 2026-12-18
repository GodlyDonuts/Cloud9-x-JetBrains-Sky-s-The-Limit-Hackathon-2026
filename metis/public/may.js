// May 16, game 2. A tick represents one literal Liquid ban.
import { portrait } from './map.js'
import { gallery } from './riot/gallery.js'
import { link } from './proof.js'

const policy = { cloud9: 'Cloud9 only', both: 'Both teams', either: 'No restriction' }
const describe = { river: 'River', side: 'Side' }
const problem = { stolen: 'Fifth taken', theirs: 'Liquid has a plan', ours: 'Cloud9 stopped' }
const mark = (n) => `<span class="mbMark">${portrait(n)}${n}</span>`
const nOf = (n, word) => n + ' ' + word + (n === 1 ? '' : 's')
const baseline = (s) => s.mega && !s.traps && s.deny && s.familiar === 'cloud9'
const actual = (d) => d.first === 'Naafiri' && d.second === 'Gnar'
const point = (turn, r) => [250 + r * Math.sin(turn), 250 - r * Math.cos(turn)].map((x) => x.toFixed(2))
function wheel(d) {
  const names = Object.keys(d.replies)
  const slices = names.map((n, i) => {
    const a = (2 * Math.PI * i) / names.length
    const selected = n === d.second
    const [x, y] = point(a, 240)
    return `<path d="M${point(a, selected ? 197 : 208)} L${point(a, 222)}" class="${d.replies[n] ? 'yes' : 'no'}"/>${selected ? `<circle cx="${x}" cy="${y}" r="5"/>` : ''}`
  })
  return `<svg class="mbWheel" viewBox="0 0 500 500" aria-hidden="true">
  <circle class="mbRim" cx="250" cy="250" r="202"/>${slices.join('')}</svg>`
}

function dial(ctx, d) {
  const n = d.menu.target,
    m = Object.keys(d.replies).length
  return `<div class="mbDial">
    <img src="riot/${gallery.Gnar}" alt="">
    ${d.trial ? `<button class="plain mbFace" data-do="mbInspect" aria-label="Check the line after Liquid bans ${d.second}">${wheel(d)}</button>` : wheel(d)}
    <div class="mbReading"><div class="mbEyebrow">Cloud9 bans ${d.first}</div>
    <div class="mbValue"><b>${n}</b> <i>/</i> ${m}</div>
    <p>Liquid ${n === 1 ? 'ban leaves' : 'bans leave'}<br>a Cloud9 answer.</p></div>
    <div class="mbKey"><span class="held">Holds</span><span>Fails</span><span>${d.second}</span></div>
    ${ctx.button('mbAtlas', 'See all bans ' + ctx.icon('arrow', 15), 'plain')}
   </div>`
}
function ban(ctx, d, first) {
  const n = first ? d.first : d.second
  const title = first ? '15 · Cloud9 bans' : '16 · Liquid bans'
  const options = first ? Object.keys(d.totals) : Object.keys(d.replies)
  return `<label class="mbSelect">${portrait(n)}<span>${title}<b>${n}</b></span>${ctx.icon('down', 15)}
 <select aria-label="${title}" id="${first ? 'mbFirst' : 'mbSecond'}">${ctx.choices(options, n)}</select></label>`
}
function strip(ctx, d) {
  const { icon, button } = ctx
  const squad = (i) =>
    `<span>${d.opening[i].map((c) => `<span title="${c}">${portrait(c)}<span class="srOnly">${c} </span></span>`).join('')}</span>`
  return `<div class="mbStrip">
 <a href="#wave/flex">${icon('back', 15)} Gragas flex</a>
 <div>Cloud9 ${squad(0)} <em>vs</em> ${squad(1)} Liquid</div>
 <span class="mbEyebrow">LCS · 16 May 2026 · G2 · 26.10</span>
 ${button('mbFilm', 'Played draft ' + icon('arrow', 14), 'plain')}</div>`
}

function headline(ctx, d) {
  const { button, icon } = ctx
  const current = d.lines[d.selected],
    hero = d.lines[d.menu.chosen[0]]
  const total = Object.keys(d.totals).length
  const count = d.covering.length
  const intro = baseline(d.settings) && actual(d)
  let title, text, cta
  const advance = (key, name, value) => button(key, name + icon('arrow', 18), 'primary', value)
  if (intro) {
    title = 'Who bans <em>Gnar?</em>'
    text =
      'Liquid did. That was the only reply to Naafiri that let Cloud9 field a familiar duo <strong>and</strong> deny Liquid’s plan.'
    cta = advance('mbOwn', 'Ban Gnar ourselves', 'Gnar')
  } else if (count === total) {
    title = 'Any ban <em>works.</em>'
    text = 'Every Cloud9 ban covers every reply under these rules. Gnar no longer needs a ban.'
    cta = advance('mbReset', 'Restore original test')
  } else if (!count) {
    title = 'No ban <em>covers.</em>'
    text = d.settings.traps
      ? 'Give Caitlyn control of the entrance. Taking Gnar away can still leave Liquid a setup.'
      : 'Every Cloud9 ban leaves a gap. Check the contested spell or relax the pairing rule.'
    cta = advance('mbReset', 'Restore original test')
  } else if (d.covering.includes(d.first)) {
    const needsBackup = hero && !hero.active
    title = needsBackup ? 'Call the <em>backup.</em>' : 'Two lines. <em>One ban.</em>'
    text = needsBackup
      ? `Liquid removed ${d.second}. One ban can’t touch both duos. Lock the other line before Liquid shows its pair.`
      : `A single finish covers at most ${d.menu.best} replies. Use two duos with no shared picks to cover all ${total - 1}.`
    cta = needsBackup
      ? advance('mbInspect', 'Check the backup')
      : advance('mbReply', 'Let Liquid ban ' + hero.fourth, hero.fourth)
  } else {
    title = d.second === 'Gnar' ? 'Liquid bans <em>Gnar.</em>' : 'They kept <em>Gnar.</em>'
    text = `Against this Liquid ban, ${nOf(d.replies[d.second], 'fixed line')} ${d.replies[d.second] === 1 ? 'holds' : 'hold'}. Try taking Gnar away before Liquid acts.`
    cta = advance('mbOwn', 'Ban Gnar ourselves', 'Gnar')
  }
  const line = current
    ? `<button class="plain mbPlay" data-do="mbInspect">
    <span>${portrait(current.fourth)}${portrait(current.last)}</span>
    <span><small>${current.works ? 'Model · ' + describe[current.mode] : 'Blocked · model'}</small><b>${current.fourth} → ${current.last}</b></span>${icon('arrow', 16)}</button>`
    : ''
  return `<section class="mbPage" aria-live="polite"><span class="mbEyebrow">${actual(d) ? 'Recorded bans' : 'What if'}　/　15–16</span>
  <h1>${title}</h1><p>${text}</p>${line}
  ${cta}
  ${button('mbList', nOf(d.replies[d.second], 'line') + ' hold' + (d.replies[d.second] === 1 ? 's' : '') + ' here · see all ' + d.order.length, 'plain')}
  </section>`
}

function tests(ctx, d) {
  const s = d.settings
  const toggle = (key, name) =>
    `<button class="plain" data-do="mbRule" data-val="${key}" aria-pressed="${s[key]}"><i>${s[key] ? '✓' : ''}</i>${name}</button>`
  return `<section class="mbTests" aria-label="Model assumptions">
  <div><div class="mbEyebrow">Guaranteed bans</div><strong>${d.covering.length} <em>/</em> ${Object.keys(d.totals).length}</strong></div>
  <label>Prior top + jungle duo<select id="mbFamiliar">${Object.keys(policy)
    .map((k) => `<option value="${k}" ${s.familiar === k ? 'selected' : ''}>${policy[k]}</option>`)
    .join('')}</select></label>
  ${toggle('mega', 'Mega Gnar can engage')}${toggle('traps', 'Caitlyn can zone')}${toggle('deny', 'Deny Liquid’s plan')}
  ${ctx.button('mbMethod', 'Rules ' + ctx.icon('book', 15), 'plain')}
 </section>`
}
function desk(ctx, d) {
  const { button, icon } = ctx
  return `<article class="mbDesk">${strip(ctx, d)}
 <div class="mbSpread"><section class="mbLeft" aria-label="Bans leaving a fixed reply">${dial(ctx, d)}
 <div class="mbBans">${ban(ctx, d, true)}${icon('arrow', 17)}${ban(ctx, d, false)}</div>
 </section>${headline(ctx, d)}</div>
 ${tests(ctx, d)}
 <div class="mbFoot">
 ${button('mbReset', icon('reset', 15) + ' Reset', 'plain')}
 ${button('mbNote', 'Save test ' + icon('book', 15), 'plain')}
 <span>Model · earlier LCS starts · one game</span>
 <a href="#wave">June match study ${icon('arrow', 15)}</a></div>
 </article>`
}

function atlas(ctx, d) {
  const n = Object.keys(d.replies).length
  const rows = Object.keys(d.totals).map(
    (k) => `<tr><td>${mark(k)}</td>
 <td>${ctx.button('mbOwn', `<span class="srOnly">Ban ${k} for Cloud9 · </span>` + d.totals[k] + ' / ' + n, 'plain', k)}</td>
 <td>${d.first === k ? 'Banned' : ctx.button('mbReply', `<span class="srOnly">Ban ${k} for Liquid · </span>` + nOf(d.replies[k], 'line'), 'plain', k)}</td></tr>`,
  )
  return `<div class="mbNotes"><p>Each ring mark is a possible Liquid ban in alphabetical order, clockwise from the top. Gold leaves an answer. The dot is the selected ban.</p>
 <p>Choose Cloud9’s ban on the left or Liquid’s on the right. Banning their selection first exchanges the two.</p>
 <div class="tablewrap"><table><thead><tr><th>Champion</th><th>Cloud9 · covered</th><th>Liquid vs ${d.first}</th></tr></thead><tbody>${rows.join('')}</tbody></table></div></div>`
}
function plans(ctx, d) {
  return `<div class="mbNotes">
 <div class="mbEyebrow">Cloud9 bans ${d.first}　/　Liquid bans ${d.second}</div>
 <h3>${d.replies[d.second]} of ${d.order.length} hold.</h3>
 <p>Each row fixes the order, roles and map plan before Liquid picks. Select one to see every reply. Earlier games count the exact top and jungle pairing.</p>
 <div class="mbLines">${d.order
   .map((i) => {
     const c = d.lines[i]
     return ctx.button(
       'mbChoose',
       `<b>${c.works ? 'Holds' : 'Fails'}</b> ${mark(c.fourth)} ${ctx.icon('arrow', 14)} ${mark(c.last)} <small>${describe[c.mode]} · ${nOf(c.prior, 'prior game')}</small>`,
       'plain ' + (c.works ? 'mbGood' : ''),
       i,
     )
   })
   .join('')}</div></div>`
}
const list = (a) => a.join(', ') || 'None'
function inspect(ctx, d) {
  const c = d.lines[d.selected],
    t = d.trial
  const reply = t.pairs[0]
  let lead = `${c.last} stays available against all ${t.pairs.length} Liquid pairs.${d.settings.deny ? ' No Liquid plan passes.' : ''}`
  if (reply?.why === 'theirs') {
    const { mode, tools } = reply.plan
    lead = `${reply.pair.join(' and ')} give Liquid a ${describe[mode].toLowerCase()} plan. ${mode === 'river' ? `${list(tools.start)} can start against ${nOf(t.defense.reset.length, 'reset')}. ${list(tools.reach)} can reach the back line against ${nOf(t.defense.anchor.length, 'frontliner')}.` : 'Cloud9 cannot force an exit.'}`
  } else if (reply?.why === 'stolen')
    lead = `Liquid can take ${c.last} before Cloud9 gets it. Try changing the order.`
  else if (reply?.why === 'ours') lead = `Liquid’s ${reply.pair.join(' and ')} stop the Cloud9 plan.`
  const prior = t.prior.map((g) => `<li>${ctx.date(g.at)} · ${g.vs} G${g.game}</li>`).join('')
  return `<div class="mbNotes">
 <div class="mbEyebrow">${describe[c.mode]}　/　Turn 17 → Turn 20</div>
 <h3>${c.fourth} → ${c.last}</h3>
 <p>${Object.entries(t.assignment.mapping)
   .filter(([, name]) => [c.fourth, c.last].includes(name))
   .map(([key, name]) => `${t.roles[key]} · ${name} ${key.toLowerCase()}`)
   .join('　/　')}</p>
 <p>${lead}</p>
 <div class="mbTools">${c.mode === 'river' ? `<span>Cloud9 engage<b>${list(t.tools.start)}</b></span><span>Cloud9 reach<b>${list(t.tools.reach)}</b></span>` : `<span>Side<b>${t.assignment.solo}</b></span><span>Hold · Rotate<b>${t.assignment.holder} · ${t.assignment.mover}</b></span>`}</div>
 <h4>Earlier starts together</h4>${prior ? `<ul>${prior}</ul>` : '<p>No game in this window.</p>'}
 <div class="row">${ctx.button('mbList', 'Other lines', 'plain')}${ctx.button('mbMethod', 'How this works', 'textlink')}</div>
 <h4>${t.bad} of ${t.pairs.length} replies break this line</h4>
 <p>The right column counts earlier Morgan and Josedeodo starts together on those champions. Liquid sees the fourth name before choosing either pick.</p>
 <div class="tablewrap"><table><thead><tr><th>Liquid pair</th><th>Model</th><th>Earlier</th></tr></thead>
 <tbody>${t.pairs.map((x) => `<tr><td>${x.pair.join(' + ')}</td><td>${problem[x.why] || 'Holds'}</td><td>${x.together}</td></tr>`).join('')}</tbody></table></div></div>`
}
function method(ctx, d) {
  const m = d.menu
  return `<div class="mbNotes">
 <span class="mbEyebrow">Exploratory · 16 May 2026 · game 2</span>
 <h3>Can we force our setup?</h3>
 <p>The last bans are Cloud9’s, then Liquid’s. Before Liquid takes its pair, fix Cloud9’s fourth and fifth, roles and map plan. Fail if Liquid can take the fifth, stop our plan${d.settings.deny ? ' or make any plan of its own' : ''}. A pass says nothing about match odds.</p>
 <p>Banning ${d.first} covers ${m.target} replies. Waiting until both Liquid picks are visible to choose Cloud9’s fifth covers ${d.adaptive}.</p>
 ${m.count ? `<h4>${m.count} equally short ${m.count === 1 ? 'menu' : 'menus'} · one example</h4>${m.chosen.map((i) => `<p>${d.lines[i].fourth} → ${d.lines[i].last} · ${d.lines[i].covered} replies</p>`).join('')}` : ''}
 <h4>Players</h4>
 <p>Prior LCS series only. Use the last roster and require one earlier start by each player in role. Require two earlier team picks for Cloud9 and one for Liquid, except for the opening three. The duo rule also requires top and jungle to have played that exact pair together. The selected settings admit ${d.opponents} Liquid pairs before the last bans.</p>
 <h4>River and side</h4>
 <p>River needs area control, two initiators and either more engage than peel or more reach than frontliners. Side pressure needs a solo threat plus separate clear and rotation jobs with at least as much peel as opposing engage.</p>
 <p>Can ${link('https://www.leagueoflegends.com/en-us/champions/gnar/', 'Gnar')} transform and find a wall in time? Can ${link('https://www.leagueoflegends.com/en-us/champions/caitlyn/', 'Caitlyn')} trap the approach before contact? Both calls require a scrim. Switch them below the bans.</p>
 <p>These are available picks under the patch roster and recorded Fearless locks. See docs/MAY.md for the independent enumeration and limitations.</p>
 ${ctx.button('mbFilm', 'Check the played draft', 'textlink')}</div>`
}
function film(ctx, record) {
  const watch = (sec, name) => link('https://www.youtube.com/watch?v=hdwypUG8ZGc&t=' + sec + 's', name)
  return `<div class="mbNotes"><div class="mbEyebrow">Recorded · C9 vs Liquid · 16 May 2026</div>
 <h3>Liquid banned Gnar.</h3>
 <p>Cloud9 was blue. Liquid picked first. Cloud9 showed Ashe, Seraphine and Annie against Karma, Caitlyn and Ryze. Both teams had already lost the ten picks from game one.</p>
 <div class="mbFilm">${record.actions
   .slice(14)
   .map(
     (c, i) =>
       `<div><span>${i + 15}</span>${['C9 ban', 'TL ban', 'C9 pick', 'TL pick', 'TL pick', 'C9 pick'][i]}${mark(c)}</div>`,
   )
   .join('')}</div>
 <p>${watch(268, 'Before Gnar')}　${watch(283, 'After Gnar')}　${watch(359, 'Liquid’s pair')}　${watch(373, 'Final five')}</p>
 <p>The model fixes both closing picks before seeing the reply. The broadcast cannot tell us which choices Cloud9 intended.</p>
 <a href="#read/${record.key}">Forecast the real last pick ${ctx.icon('arrow', 15)}</a></div>`
}

function save(d) {
  const c = d.lines[d.selected],
    t = d.trial,
    s = d.settings
  return [
    'MĒTIS  /  CLOUD9 vs LIQUID  /  May 16, 2026 G2 · patch 26.10',
    'Model · turn 14 · changes after this point are hypothetical',
    'Cloud9 · ' + d.opening[0].join(' / '),
    'Liquid · ' + d.opening[1].join(' / '),
    'Require prior top and jungle duo · ' + policy[s.familiar],
    'Mega Gnar engages · ' + s.mega + ' / Caitlyn zones · ' + s.traps + ' / Deny Liquid · ' + s.deny,
    'Cloud9 first bans covering all replies · ' + d.covering.length + ' / ' + Object.keys(d.totals).length,
    'Cloud9 bans ' + d.first + ' · ' + d.menu.target + ' / ' + Object.keys(d.replies).length + ' covered',
    'One fixed line · ' + d.menu.best + ' at best. Waiting to decide fifth · ' + d.adaptive,
    ...d.menu.chosen.map(
      (i) => d.lines[i].fourth + ' → ' + d.lines[i].last + ' · ' + d.lines[i].covered + ' replies',
    ),
    'Liquid bans ' + d.second + ' · ' + d.replies[d.second] + ' surviving lines of ' + d.order.length,
    ...(c
      ? [
          c.fourth + ' → ' + c.last + ' · ' + describe[c.mode],
          ...t.prior.map((g) => 'Earlier duo · ' + g.at + ' ' + g.vs + ' G' + g.game),
          'Liquid pairs · ' + t.bad + ' failures / ' + t.pairs.length,
          ...t.pairs.map(
            (r) =>
              r.pair.join(' + ') +
              ' · ' +
              (problem[r.why] || 'Holds') +
              ' · earlier duo starts ' +
              r.together,
          ),
        ]
      : []),
    'Test river access with and without Mega. Repeat with Caitlyn traps in place. Record who reaches the entrance first.',
    'Exploratory · one draft · no outcome estimate. See docs/MAY.md and metis/open/NOTICE.md.',
  ].join('\n')
}
export function mayDesk({ api, active, render, show, close, save: download, ctx }) {
  let state,
    request = 0,
    busy = false,
    error = ''
  const call = async (opts, list = null) => {
    const n = ++request
    busy = true
    error = ''
    try {
      const next = await api('may-bans', opts)
      if (n !== request) return
      if (list) {
        if (active() && list.isConnected && list.closest('dialog')?.open)
          show('Check the finish', inspect(ctx, next), true)
        return
      }
      state = next
      if (active()) render()
    } catch (e) {
      if (n === request) {
        error = e.message
        if (active()) render()
      }
    } finally {
      if (n === request) busy = false
    }
  }
  function view() {
    if (error) return `<p class="load">${ctx.esc(error)} ${ctx.button('mbReset', 'Retry')}</p>`
    if (!state) {
      if (!busy) call({})
      return '<p class="load">Checking both bans…</p>'
    }
    return desk(ctx, state)
  }
  async function act(key, v) {
    if (key === 'mbReset') {
      close()
      return call({})
    }
    const d = state
    if (!d || !active()) return
    const q = { ...d.settings, first: d.first, second: d.second }
    switch (key) {
      case 'mbFirst':
      case 'mbOwn':
        if (v === q.second) q.second = q.first
        q.first = v
        break
      case 'mbSecond':
      case 'mbReply':
        q.second = v
        break
      case 'mbFamiliar':
        q.familiar = v
        break
      case 'mbRule':
        q[v] = !q[v]
        break
      case 'mbChoose':
        return call({ ...q, line: Number(v) }, document.querySelector('dialog .mbLines'))
      case 'mbFilm': {
        const record = await api('may-bans', { mode: 'record' })
        if (active() && state === d) show('Broadcast', film(ctx, record))
        return
      }
      case 'mbAtlas':
        return show('All available bans', atlas(ctx, d), true)
      case 'mbList':
        return show('Cloud9 finishes', plans(ctx, d), true)
      case 'mbInspect':
        return show('Check the finish', inspect(ctx, d), true)
      case 'mbMethod':
        return show('The May test', method(ctx, d))
      case 'mbNote':
        return download('metis-may-bans.txt', save(d))
      default:
        return
    }
    close()
    return call(q)
  }
  return { act, view }
}
