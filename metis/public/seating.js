// Each visible ribbon belongs to at least one injective assignment. A row of
// individually eligible roles alone can imply a lineup that cannot be played.
import { portrait } from './map.js'
const count = (n, word) => n + ' ' + word + (n === 1 ? '' : 's')
const words = (values) => new Intl.ListFormat('en').format(values)
const teamKey = (D, seat) => ((D.first === 'Cloud9') === (seat === 'F') ? 'F' : 'S')

export function benchReview(D, seat, ctx) {
  const bench = teamKey(D, seat),
    g = D.gap[bench]
  const { button, icon } = ctx
  const desc = g.supported ? count(g.placements.length, 'lineup') : count(g.cost, 'gap')
  const control = g.picks.length
    ? button('rgOpen', desc + ' ' + icon('arrow', 13), 'plain rgInspect', bench)
    : ''
  const header = `<div class="rgHead ${g.supported ? '' : 'rgMissing'}"><div class="eyebrow">${g.team} · ${seat === 'F' ? 'First' : 'Second'}</div>${control}</div>`
  const row = (name) => {
    const roles = g.roles[name] || []
    const member = g.witness.includes(name)
    const caption = member ? 'Review' : roles.length ? words(roles) : ''
    const markers = member ? icon('arrow', 15) : roles.map((r) => icon(r, 15)).join('')
    return `${portrait(name)}<div class="rgName">${name}</div>${caption ? `<button class="plain rgFit ${member ? 'rgMissing' : ''}" data-do="rgOpen" data-val="${bench}" title="${caption}" aria-label="${name} · ${caption}, inspect role assignments">${markers}</button>` : ''}`
  }
  return { header, row }
}

function supported(ctx, bench, index) {
  const { D, M, C, button, icon, esc } = ctx
  const g = D.gap[bench],
    scout = D.scouts[bench],
    roles = g.placements[index]
  const size = g.placements.length
  const y = (i) => 10 + 20 * i
  const ribbon = g.picks
    .flatMap((name, i) =>
      g.roles[name].map((role) => {
        const j = M.roles.indexOf(role)
        const path = `M0 ${y(i)}C42 ${y(i)} 58 ${y(j)} 100 ${y(j)}`
        return `<path vector-effect="non-scaling-stroke" class="${roles[i] === role ? 'rgCurrent' : 'rgOther'}" d="${path}"/>`
      }),
    )
    .join('')
  const picked = g.picks
    .map((name, i) => {
      const role = roles[i],
        starts = scout.played[role][name] || 0
      const flexible = g.roles[name].length > 1
      const staff = !!C.edits?.[bench]?.[role]?.[name]
      const title = `${name} · ${role} · ${esc(scout.lineup[role] || 'Unassigned')} · ${count(starts, 'prior start')}`
      return `<button class="plain rgPill" data-do="rgHistory" data-val="${bench}-${i}" title="${title}">
      ${portrait(name)}<span>${esc(name)}<small>${count(starts, 'start')}${staff ? ' · Edited' : ''}${flexible ? ' · Flex' : ''}</small></span><span class="srOnly">${role} · ${esc(scout.lineup[role]||'Unassigned')}. Check earlier draft availability.</span></button>`
    })
    .join('')
  const team = M.roles
    .map((role) => {
      const at = roles.indexOf(role)
      const player = esc(scout.lineup[role] || 'Unassigned')
      return `<div class="rgPosition ${at < 0 ? 'rgFree' : ''}">
       ${icon(role, 20)}<span>${role} · ${player}<small>${at < 0 ? 'Open' : esc(g.picks[at])}</small></span>
      </div>`
    })
    .join('')
  return `<div class="rgOptions">
     ${
       size === 1
         ? '<strong>One assignment</strong>'
         : `<div role="group" aria-label="Change role assignment">
        ${button('rgShift', icon('back', 16) + ' Previous', 'plain', bench + '-' + ((index + size - 1) % size))}
        <b aria-live="polite">${index + 1} of ${size}</b>
        ${button('rgShift', 'Next ' + icon('arrow', 16), 'plain', bench + '-' + ((index + 1) % size))}
       </div>`
     }
   </div>
   <div class="rgFlow">
     <div>${picked}</div>
     <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${ribbon}</svg>
     <div>${team}</div>
   </div>
   <p>Each gold line gives one pick a different role. ${size > 1 ? 'Faint lines are other possible roles. Cycle through the full assignments. ' : ''}Starts count earlier games by the displayed player on that champion in that role. Select a champion to check earlier drafts.</p>`
}

function blocked(ctx, bench) {
  const { D, button, icon, esc } = ctx,
    g = D.gap[bench]
  const why = g.slots.length
    ? `${words(g.witness)} need ${g.witness.length} different roles. Their combined pool offers only ${words(g.slots)}.`
    : `${g.witness[0]} has no approved role in this lineup.`
  return `<p>${why} These picks are legal. They don’t fit this bench yet.</p>
    <p>Current rules · ${count(bench==='F'?D.minimum:D.opponentMinimum,'team pick')} outside the first six selections${D.playerMinimum?' and '+count(D.playerMinimum,'start')+' for that player in role':', with catalog roles'}. Staff edits override the rules.</p>
    <h4>${count(g.cost, 'approval')} needed</h4>
    <p>These are the smallest pool edits that would seat every current pick. Treat each as a what-if. ${g.repairCount > g.repairs.length ? `Showing the first ${g.repairs.length} of ${g.repairCount} sets in role and pick order.` : ''}</p>
    <div class="rgRemedies">${g.repairs
      .map(
        (edges, i) =>
          `<div><div>${edges
            .map(
              (r) =>
                `<div class="rgEdge">${portrait(r.champion)}<span>${r.champion} · ${r.role}<small>${esc(r.player || 'Unassigned')} · ${count(r.starts, 'prior start')} · ${count(r.team_starts, 'team pick')}</small></span></div>`,
            )
            .join(
              '',
            )}</div>${button('rgApply', 'Test ' + icon('arrow', 15), 'plain', bench + '-' + i)}</div>`,
      )
      .join('')}</div>`
}

export function seatReview(ctx, bench, index = 0, changed = false) {
  const { D, button, icon, esc } = ctx,
    g = D.gap[bench]
  if (!g?.picks.length) throw Error('Make a pick before reviewing assignments.')
  const title = !g.supported
    ? 'Who has no seat?'
    : g.placements.length === 1
      ? 'One way to line up.'
      : 'Where can they flex?'
  return `<section class="lpNotes rgReview">
    <div class="lpMeta">${esc(g.team)}　/　${count(g.picks.length, 'pick')}　/　Game ${D.games.length}</div>
    <h3>${title}</h3>
    ${changed ? `<div class="rgApplied" role="status">Pool edit applied. No starts added. ${button('rgUndo', icon('back', 15) + ' Undo test', 'plain', bench)}</div>` : ''}
    ${g.supported ? supported(ctx, bench, index) : blocked(ctx, bench)}
    <div class="rgActions">${button('close', 'Back to draft', 'primary')}${button('rgEdit', 'Edit pool ' + icon('arrow', 15), 'textlink', bench)}</div>
    <p>Only picks already on the board count. Remaining picks, matchup quality and future games need separate checks.</p>
  </section>`
}
