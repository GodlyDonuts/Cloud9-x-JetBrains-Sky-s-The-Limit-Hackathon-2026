import { portrait } from './map.js'
import { label, quantify, lineup, artwork, shortDay, club } from './partners.js'
import { video, link } from './proof.js'

export const criteria = {
  familiar: ['Fewest new pairs', 'Minimize unseen closing pairs in these roles, then duty plans.'],
  compact: ['Fewest plans', 'Minimize assigned duty plans first, then unseen pairs.'],
  cover: ['Coverage alone', 'Keep every ban that allows a complete answer. Ignore practice cost.'],
}
export const assumptions = {
  sequential: ['Clear, then rotate', 'Twisted Fate can clear mid before leaving.'],
  default: ['Separate jobs', 'The wave holder and the player rotating must be different.'],
  yunara_clear: ['Yunara clears', 'Give Yunara the wave and require a different player to rotate.'],
  jax_start: ['Jax can engage', 'Add Jax as a starter against the four.'],
  ambessa_start: ['Ambessa can engage', 'Add Ambessa as a starter against the four.'],
  both_top_starts: ['Both tops engage', 'Both Jax and Ambessa can start the fight.'],
  player_two: ['Two role starts', 'One previous start no longer admits a role, including top Twisted Fate.'],
  opponent_two: ['Two Liquid picks', 'Require two earlier team picks for each new Liquid champion.'],
  xin_no_reset: ['No Xin peel', 'Remove the reset from Crescent Guard.'],
  gragas_no_start: ['No Gragas engage', 'Remove Gragas’s engage credit.'],
  viktor_start: ['Viktor can engage', 'Count Viktor as a starter.'],
  duelist_veto: ['Reject a side threat', 'Veto side pressure if Liquid can field any duelist.'],
  lower_team_gate: [
    'One Cloud9 pick',
    'Require just one prior Cloud9 pick, but keep the wave and rotation duties separate.',
  ],
}
const goal = (s) => criteria[s.objective]
const effect = (a, n) => a.find((x) => x.name === n) || a.find((x) => x.name === 'Other')
const group = (s) => effect(s.test.arms, s.first)
const cardName = (c) => c.pair.join(' + ')
const trial = (s) => s.d.row.replies.find((c) => c.fourth === s.fourth)
const inGroup = (a, k) => k.groups.includes(a.name)
const matches = (card, champ) => card.covers.find((row) => row.fourth === champ)
const pool = (s) => s.d.row[s.objective === 'compact' ? 'minimumBook' : 'book']
const available = (s) => pool(s)?.cards.filter((x) => matches(x, s.fourth)) || []
const availableCount = (s) =>
  s.d.final.filter((r) => r.fourths && !r.gaps.length).reduce((a, r) => a + r.count, 0)
const held = (s) => s.d.row.fourths > 0 && !s.d.row.gaps.length
const winning = (s) => s.d.line?.answers.filter((a) => a.works) || []
const governed = (s) => group(s).optimal && inGroup(effect(s.d.final, s.second), group(s))
const proofLine = (s) => {
  const real = s.d.row
  const arm = group(s)
  const pick = trial(s)
  const best = governed(s)
  const plan = available(s)[0]
  const fallback = winning(s)[0]
  const previous = s.d.row.playedGaps
  const open = winning(s)
  const shared =
    pick?.passing > 0 && open.length ? open[0].pair.filter((n) => open.every((r) => r.pair.includes(n))) : []
  const entry = s.test.reversals.find((q) => q.fourth === s.fourth && q.need.includes(arm.name))
  const pivot = entry && shared.includes(entry.champion) ? entry.champion : null
  const plans = pool(s)
  if (!real.fourths)
    return {
      heading: 'No supported <em>fourth.</em>',
      art: s.first,
      copy: 'These pools leave no recognized fourth pick. An empty menu cannot pass.',
    }
  if (!held(s))
    return {
      heading: `${real.gaps.length === 1 ? 'One opening' : real.gaps.length + ' openings'} <em>exposed.</em>`,
      art: real.gaps[0],
      copy: `${availableCount(s) ? 'This ban fails.' : 'No final ban covers every fourth.'} ${real.gaps.slice(0, 2).join(' and ')}${real.gaps.length > 2 ? ' and ' + (real.gaps.length - 2) + ' more' : ''} ${real.gaps.length === 1 ? 'has' : 'have'} no passing answer.`,
    }
  if (!best)
    return {
      heading: `Ban <em>${s.second}?</em>`,
      art: s.second,
      copy: `${previous.length ? quantify(previous.length, 'fourth pick needs', 'fourth picks need') + ' an unfamiliar pair.' : 'Prior pairs can answer every fourth.'} The best ban under this objective is ${arm.reply}${arm.optimal > 1 ? ' or one of ' + (arm.optimal - 1) + ' tied alternatives' : ''}.`,
    }
  if (pivot && plan)
    return {
      heading: `Keep <em>${pivot}.</em>`,
      art: pivot,
      copy: `${s.fourth} fourth leaves ${quantify(new Set(open.map(cardName)).size, 'passing pair')}. ${open.length > 1 ? 'Every one needs' : 'It needs'} ${pivot}. ${availableCount(s) === 1 ? `Only banning ${arm.sole} keeps all ${real.fourths} fourth picks covered.` : 'The need survives every tied ban.'}`,
    }
  if (arm.optimal > 1)
    return {
      heading: `${arm.optimal} bans <em>tie.</em>`,
      art: plan?.mapping.Jungle || fallback?.pair[0] || s.second,
      copy: `${s.second} is one option. ${s.objective === 'cover' ? 'Coverage alone leaves the staff free to choose among these bans.' : 'No single ban is necessary under this rule.'}`,
    }
  return {
    heading: `Ban <em>${s.second}.</em>`,
    art: s.second,
    copy:
      s.objective === 'cover'
        ? `The only ban covering all ${real.fourths} fourth picks under this rule.`
        : s.objective === 'familiar' && plans?.newPairs === 0
          ? `Only one of ${arm.eligible} bans covers every fourth pick with pairs these players have used together.`
          : `The only optimum among ${arm.eligible} final bans. It takes ${quantify(plans.plans, 'plan')} and ${quantify(plans.newPairs, 'new pair')}.`,
  }
}

function posture(ctx, s) {
  const { button, icon } = ctx
  const r = trial(s)
  const plan = available(s)[0]
  const where = (post) => `<span>${String(post).padStart(2, '0')}</span>`
  const literal = (buttonName, who, what, c, i) =>
    button(
      buttonName,
      `${where(i)}<small>${who}　/　${what}</small>${label(c)}${icon('down', 16)}`,
      'plain swTurn',
    )
  const line = plan
    ? plan.mode === 'river'
      ? 'Group for river'
      : plan.holder === plan.mover
        ? `${plan.holder} clears, then rotates`
        : `${plan.holder} clears · ${plan.mover} moves`
    : ''
  return `<div class="swBench">
  <div class="lpMeta">Cloud9　×　Team Liquid　/　G3 · Model</div>
  <h2>Change <em>one ban.</em></h2>
  <div class="swToggle" role="group" aria-label="Team Liquid final ban">${['Jayce', 'Annie'].map((c) => `<button data-do="swIncoming" data-val="${c}" aria-pressed="${s.first === c}">${portrait(c)}${c}</button>`).join('')}</div>
  <div class="swPath">
    ${literal('swFirst', 'TL', 'ban', s.first, 15)}
    ${literal('swSecond', 'C9', 'ban', s.second, 16)}
    ${s.fourth ? literal('swFourth', 'TL', 'pick', s.fourth, 17) : '<p>No supported pick.</p>'}
  </div>
  ${
    plan
      ? button(
          'swRole',
          `<span><small>18 – 19　/　C9’s answer</small><b>${plan.pair.map(label).join(' + ')}</b></span>${icon('arrow', 18)}`,
          'plain swEnd',
          plan.id,
        ) +
        `<p class="swPlan">${line} · ${plan.earlier.length ? quantify(plan.earlier.length, 'prior co-start') : 'No prior co-start'}</p>`
      : r
        ? button(
            'swLine',
            r.passing ? 'Inspect this partial answer' : 'Show why it fails',
            'textlink',
            s.fourth,
          )
        : ''
  }
 </div>`
}
function panel(ctx, s) {
  const proof = proofLine(s),
    { button, icon } = ctx
  const one = available(s)[0]
  const top = s.d.visibleRoles.F['Twisted Fate']?.find((a) => a.role === 'Top')
  const risk = one?.mapping.Top === 'Twisted Fate' && top?.starts === 1
  return `<div class="swArt sw-${proof.art.replace(/[^a-zA-Z]/g, '')} ${held(s) ? '' : 'swBreak'}">
    ${artwork(proof.art)}
    <div class="swCall">
     <p class="lpMeta">Cloud9　/　${goal(s)[0]}</p>
     <h1>${proof.heading}</h1>
     <p class="swIntro">${proof.copy}</p>
     ${risk ? button('swRisk', icon('Top', 16) + ' Twisted Fate top · One prior start ' + icon('arrow', 14), 'plain') : button('swSecond', `${availableCount(s)} of ${s.d.legal.second.length} bans ${availableCount(s) === 1 ? 'covers' : 'cover'} every fourth ${icon('arrow', 14)}`, 'plain')}
    </div>
  </div>`
}
function ribbon(ctx, s) {
  const { button, icon } = ctx
  const d = s.d.row
  const plays = d.replies
  const full = plays.length - d.gaps.length
  const total = d.fourths
  const focused = trial(s)
  const states = plays.map((m) => (m.passing === 0 ? 'out' : m.played ? 'prior' : 'new'))
  const current = states[plays.indexOf(focused)]
  const explanation =
    focused &&
    (current === 'prior'
      ? 'Prior pair available'
      : current === 'new'
        ? 'New pair required'
        : 'No plan passes')
  return `<section class="swLineup">
   <div class="swRow"><h3>${full} <em>of ${total}</em> fourth picks covered</h3>
     <div class="swKey"><span>Prior pair</span><span>New pair</span><span>No plan</span></div>
     ${button('swBook', pool(s) ? 'See ' + quantify(pool(s).plans, 'assigned plan') + ' ' + icon('arrow', 15) : 'Inspect the gaps ' + icon('arrow', 15), 'textlink')}
   </div>
   <div class="swChoices" role="group" aria-label="Change Liquid’s fourth pick">${plays
     .map(
       (
         q,
         i,
       ) => `<button aria-pressed="${q === focused}" data-do="swSelect" data-val="${q.fourth}" class="plain swReply ${states[i]}" title="${q.fourth}">
     ${portrait(q.fourth)}<span>${q.fourth}</span><small class="srOnly">${q.passing ? (q.played ? 'Prior pair available' : 'New pair required') : 'Uncovered'}</small>
   </button>`,
     )
     .join('')}</div>
   ${
     focused
       ? `<div class="swRow swHint">
     <span>${s.fourth}　·　${explanation}</span>${button('swLine', 'Test the last picks ' + icon('arrow', 15), 'textlink', s.fourth)}
     ${button('swPair', 'Explore every pair ' + icon('arrow', 15), 'plain', s.fourth)}
   </div>`
       : ''
   }
 </section>`
}
function decisions(ctx, s) {
  const { button, icon } = ctx,
    d = s.d
  return `<div class="lpMast swMast">
  <a href="#wave">${icon('back', 16)} Match study</a>
  <div class="lpMeta">Turn 14　/　13 JUN 2026　/　Patch ${d.patch}</div>
  ${button('swContext', 'The draft', 'plain')}
  ${button('swRules', assumptions[s.variant][0] + icon('down', 15), 'plain')}
  ${button('swReset', icon('reset', 14) + ' Reset', 'plain')}
 </div>
 <div class="swBody">${panel(ctx, s)}${posture(ctx, s)}</div>
 ${ribbon(ctx, s)}
 <div class="swBelow">
    ${button('swProof', 'Audit all ' + s.test.legal + ' Liquid bans ' + icon('arrow', 15), 'plain')}
    ${button('swSecond', 'Compare final bans', 'plain')}
    ${button('swRules', goal(s)[0] + ' ' + icon('down', 15), 'plain')}
    ${button('swPrep', 'Plan before their ban ' + icon('arrow', 17), 'primary')}
 </div>`
}

function openers(ctx, s) {
  const { button } = ctx,
    x = s.d
  return `<div class="lpNotes swNotes">
  <p class="lpMeta">LCS lower final　/　Game 3　/　${x.patch}</p>
  <h3>Before Liquid bans</h3>
  <p>Cloud9 chose first on red. The study freezes at the Renekton ban. All six later actions here are choices, including Wukong as a common fourth pick for comparison.</p>
  ${[
    [7, 10, 11],
    [8, 9, 12],
  ]
    .map(
      (turns, i) =>
        `<div class="lpTeam"><b>${i ? 'TL' : 'C9'}</b>${turns.map((j) => label(x.prefix[j - 1])).join('')}</div>`,
    )
    .join('')}
  <p>Opening bans · ${x.prefix.slice(0, 6).join(', ')}. Second bans so far · ${x.prefix.slice(12).join(', ')}.</p>
  <h4>${x.locked.length} earlier picks locked</h4><div class="lpTeam">${x.locked.map(label).join('')}</div>
  <h4>What actually happened</h4>
  <p>Liquid banned Jayce and Cloud9 banned Jax. ${link(video('SO-B2H9Pko4', 258), 'Check both bans')} or <a href="#last">call the actual last pick</a>. Public data only. Every role assignment is a testable assumption.</p>
  ${button('swPlayed', 'Test the recorded bans', 'primary')}
 </div>`
}

function menus(ctx, s, i) {
  const { button, icon, choices } = ctx
  const first = i === 15
  const d = s.d
  const arm = group(s)
  const rows = first
    ? s.test.arms
    : [...d.final].sort(
        (a, b) =>
          Number(inGroup(b, arm)) - Number(inGroup(a, arm)) ||
          a.gaps.length - b.gaps.length ||
          a.playedGaps.length - b.playedGaps.length ||
          a.name.localeCompare(b.name),
      )
  const current = first ? s.first : s.second
  const submit = first ? 'swIncoming' : 'swOutgoing'
  const menu = first ? d.legal.first : d.legal.second
  return `<section class="lpNotes swNotes">
 <p class="lpMeta">${first ? 'Team Liquid' : 'Cloud9'}　/　Turn ${i} · ${goal(s)[0]}</p>
 <h3>${menu.length} legal bans</h3>
 <p>${first ? 'Each choice recomputes Cloud9’s answer.' : 'Liquid bans ' + s.first + '. ' + (arm.optimal ? quantify(arm.optimal, 'Cloud9 ban meets', 'Cloud9 bans meet') + ' the objective.' : 'No response covers every fourth.')} ${goal(s)[1]}</p>
 <label>Choose any champion<select id="${first ? 'swFirstSelect' : 'swSecondSelect'}">${choices(menu, current)}</select></label>
 <p>${rows.length} distinct effects. Other groups champions outside every role-complete finish. A click uses the named example.</p>
 <div class="swBans ${first ? '' : 'swMore'}">
  <div class="swLabels"><span>Ban</span>${first ? '<span>Best reply</span><span>Full answers</span>' : '<span>Covered</span><span>New pairs¹</span><span>Plans²</span>'}</div>
  ${rows
    .map((a) => {
      const c = a.name === 'Other' ? a.example : a.name
      const same = effect(rows, current) === a
      const text = first
        ? `<span>${a.sole || (a.optimal ? a.optimal + ' tied' : 'None')}</span><span>${a.covered} / ${a.eligible}</span>`
        : `<span>${a.fourths - a.gaps.length} / ${a.fourths}</span><span>${a.minNew ?? '—'}</span><span>${a.minPlans ?? '—'}</span>`
      return button(
        submit,
        `<span>${label(same ? current : c)}${a.name === 'Other' ? '<small>Other · ' + a.count + '</small>' : ''}${!first && inGroup(a, arm) ? '<small>Optimal</small>' : ''}</span>${text}`,
        'plain' + (same ? ' ptSeen' : ''),
        same ? current : c,
      )
    })
    .join('')}
 </div>
 <p>${first ? 'Full answers count C9 bans leaving every supported fourth covered.' : '¹ Fewest new pairs with any number of plans. ² Fewest plans with any number of new pairs. These minima can require different answers.'}</p>
 ${button('swRules', 'Change objective ' + icon('arrow', 14), 'textlink')}
 </section>`
}

function rules(ctx, s) {
  const { button } = ctx
  const row = (k, v, current, action) =>
    button(
      action,
      `<span><b>${v[0]}</b><small>${v[1]}</small></span><span>${current === k ? 'Active' : '→'}</span>`,
      'plain ptRow' + (current === k ? ' ptSeen' : ''),
      k,
    )
  return `<div class="lpNotes swNotes">
 <p class="lpMeta">Turn 14　/　Staff assumptions</p>
 <h3>What should the ban protect?</h3>
 <p>Every objective first requires an answer to every fourth, holding every modeled last. Changing the objective or a rule recomputes Cloud9’s best ban.</p>
 ${Object.entries(criteria)
   .map(([k, v]) => row(k, v, s.objective, 'swObjective'))
   .join('')}
 <h3>Try to break the plan</h3>
 <p>Use one rule at a time. Each rule inherits sequential clearance except separate jobs, one Cloud9 pick and Yunara clearing.</p>
 ${Object.entries(assumptions)
   .map(([k, v]) => row(k, v, s.variant, 'swVariant'))
   .join('')}
 <p>Base pools require a start by the player in role and two team picks for a new Cloud9 champion. Liquid needs one. These are eligibility rules chosen for this study. Earlier starts come from the frozen LCS file.</p>
 </div>`
}
function risk(ctx, s) {
  const d = s.d
  return `<div class="lpNotes"><p class="lpMeta">Observed · 23 May 2026</p>
 <h3>The only top start</h3>
 <p>Thanatos played Twisted Fate top against FlyQuest in game three. Blaber was on Ambessa, APA on Hwei. This gives him one start in the archive before ${d.cutoff}.</p>
 <p>${link(video('TsVtvUHDtZg'), 'Game three broadcast')}　${link('https://gol.gg/game/stats/78678/page-game/', 'Lineups')}</p>
 <h4>Raise the floor</h4><p>Require two earlier player starts in each role for both teams. Other one-offs leave the pool as well. Twisted Fate remains available mid. See which incoming ban now makes a complete answer impossible.</p>
 ${ctx.button('swVariant', 'Require two starts', 'primary', 'player_two')}
 </div>`
}
function replies(ctx, s) {
  const { button, icon } = ctx,
    d = s.d.row
  return `<div class="lpNotes">
  <p class="lpMeta">Turn 17　/　${d.fourths} fourth picks</p>
  <h3>What does Liquid take?</h3>
  <p>Each plan fixes the five roles and map jobs before Liquid makes the last pick. Keep an unseen pair only if you’re willing to practice it.</p>
  ${d.replies.map((x) => button('swSelect', `<span><b>${label(x.fourth)}</b><small>${x.played ? quantify(x.played, 'plan') + ' with prior pair' : x.passing ? 'New pair needed' : 'No answer'}</small></span><span>${x.passing} pass ${icon('arrow', 14)}</span>`, 'plain ptRow' + (s.fourth === x.fourth ? ' ptSeen' : ''), x.fourth)).join('')}
 </div>`
}
function book(ctx, s) {
  const { button, icon } = ctx
  const d = s.d.row,
    b = pool(s)
  if (!b) return replies(ctx, s)
  const best =
    s.objective === 'cover'
      ? 'One possible menu'
      : s.objective === 'compact'
        ? 'Fewest plans'
        : 'Fewest new pairs'
  return `<div class="lpNotes swNotes">
  <p class="lpMeta">After ${s.first} and ${s.second}　/　${best}</p>
  <h3>${quantify(b.plans, 'plan')}, ${quantify(b.newPairs, 'new pair')}</h3>
  <p>These answers cover all ${d.fourths} fourth picks, including every supported reply at 20. The same pair can answer several fourths. A co-start refers to the closing two players in these roles, in any earlier pick order.</p>
  ${b.cards
    .map((c) =>
      button(
        'swRole',
        `<span><b>${c.pair.map(label).join(' + ')}</b>
   <small>${c.mode === 'river' ? 'River collapse' : 'Side pressure'} · ${quantify(c.earlier.length, 'prior co-start')}</small></span><span>${c.covers.length} / ${d.fourths} ${icon('arrow', 15)}</span>`,
        'plain ptRow',
        c.id,
      ),
    )
    .join('')}
  ${d.minPlans < d.newPlanCount ? `<p>With these bans the shortest menu takes ${quantify(d.minimumBook.plans, 'plan')} and ${quantify(d.minimumBook.newPairs, 'new pair')}. The lowest practice exposure needs ${quantify(d.book.plans, 'plan')}.</p>` : ''}
  <p>${d.playedGaps.length ? 'Using only prior pairs exposes ' + d.playedGaps.join(', ') + '.' : 'Prior pairs alone can cover all the fourths.'}</p>
  ${button('swCompare', 'Compare the two menus', 'textlink')}
 </div>`
}
function compare(ctx, s) {
  const d = s.d.row
  return `<div class="lpNotes"><h3>Two budgets, same bans</h3>
  ${[
    ['Fewest new pairs', d.book],
    ['Fewest plans', d.minimumBook],
  ]
    .map(
      ([label, b]) => `<div class="lpRecord"><h4>${label}</h4>
   <p>${quantify(b.plans, 'plan')} · ${quantify(b.newPairs, 'new pair')}</p>
   ${b.cards.map((c) => ctx.button('swRole', `<span><b>${cardName(c)}</b><small>${c.mapping.Top} top　/　${c.mapping.Jungle} jungle</small></span><span>${c.covers.length} fourths →</span>`, 'plain ptRow', c.id)).join('')}</div>`,
    )
    .join('')}
  <p>This comparison fixes both bans. Re-running a different objective earlier may also change which ban Cloud9 would choose.</p>
 </div>`
}
function card(ctx, s, i) {
  const { button, icon } = ctx
  const r = s.d.row
  const c = [...r.book.cards, ...r.minimumBook.cards].find((a) => a.id === i)
  const not = r.replies.filter((g) => !matches(c, g.fourth))
  return `<section class="lpNotes swNotes">
  <div class="lpMeta">Cloud9　/　${c.mode === 'river' ? 'River collapse' : 'Side pressure'}</div>
  <h3>${cardName(c)}</h3>
  ${lineup(ctx, c.mapping, s.d.players.F, c.pair)}
  <p>${c.mode === 'river' ? 'Group and use ' + c.tools.start.join(' and ') + ' for first contact.' : c.solo + ' plays side. ' + (c.mover === c.holder ? c.mover + ' clears, then rotates.' : c.holder + ' clears while ' + c.mover + ' rotates.')}</p>
  <h4>Past starts by this pair</h4>
  ${c.earlier.map((g) => `<div class="lpLog"><span>${shortDay(g.at)} · ${club(g.vs)} G${g.game}</span><span>${g.patch}</span><span>Turns ${c.pair.map((n) => g.turns[n]).join(' + ')}</span></div>`).join('') || '<p>No co-start for these two players in these roles before the cutoff. That says nothing about private practice.</p>'}
  ${not.length ? `<h4>Requires another answer</h4><div class="lpTeam">${not.map((a) => button('swLine', label(a.fourth), 'plain', a.fourth)).join('')}</div>` : ''}
  <h4>${c.covers.length} fourths covered</h4>
  ${c.covers.map((t) => button('swLine', `<span>${label(t.fourth)}</span><span>${quantify(t.lasts.length, 'last pick')} ${icon('arrow', 14)}</span>`, 'plain ptRow', t.fourth)).join('')}
  ${button('swBook', 'All assigned plans', 'textlink')}
 </section>`
}
const lastCounter = (r) => {
  const t = r.trials.find((a) => a.reasons.length)
  if (!t) return 'Holds against all ' + r.trials.length
  const desc = t.reasons.includes('exit')
    ? 'peel falls short'
    : t.reasons.includes('duel')
      ? 'side threat'
      : 'river stopped'
  return t.last + ' last · ' + desc
}
function detail(ctx, s) {
  const { button, icon } = ctx
  const options = s.d.line.answers,
    works = winning(s)
  const joint = options.filter((a) => a.assignments.some((p) => p.earlier.length))
  const failed = joint.filter((a) => !a.works)
  const list = (arr) =>
    arr
      .map((c) =>
        button(
          'swRoute',
          `<span><b>${cardName(c)}</b><small>${c.assignments.some((a) => a.earlier.length) ? 'Prior pair' : 'New pair'} · ${c.mode}</small></span><span>${lastCounter(c)} ${icon('arrow', 16)}</span>`,
          'plain ptRow',
          c.id,
        ),
      )
      .join('')
  return `<section class="lpNotes swNotes">
 <div class="lpMeta">Counterfactual　/　${s.first} and ${s.second} banned</div>
 <h3>${s.fourth} at 17</h3>
 <p>${new Set(works.map(cardName)).size} distinct pairs have a passing assignment. ${s.d.line.denied.length} plans were removed by bans, this pick or the lack of an opposing last.</p>
 ${button('swPair', 'Try all legal pairs ' + icon('arrow', 15), 'primary', s.fourth)}
 <h4>Plans that hold</h4>${list(works) || '<p>No passing plan.</p>'}
 ${failed.length ? `<h4>Previous pairs with a failed plan</h4>${list(failed)}` : ''}
 <h4>Other tests that fail</h4>${list(options.filter((c) => !c.works && !failed.includes(c))) || '<p>No other failure.</p>'}
 </section>`
}
function route(ctx, s, id) {
  const c = s.d.line.answers.find((x) => x.id === id),
    a = c.assignments.find((v) => v.earlier.length) || c.assignments[0]
  const side = c.mode === 'side'
  return `<div class="lpNotes swNotes">
  <div class="lpMeta">Against ${s.fourth}　/　${c.mode}</div><h3>${cardName(c)}</h3>
  ${lineup(ctx, a.mapping, s.d.players.F, c.pair)}
  <p>${side ? `${a.solo} is away. The four need at least one reset per opposing engage. Resets from ${c.tools.reset.join(', ') || 'nobody'}.` : `C9 require more engage than enemy peel or more reach than anchors. Engage from ${c.tools.start.join(', ') || 'nobody'}. Reach from ${c.tools.reach.join(', ') || 'nobody'}.`}</p>
  ${c.trials
    .map(
      (t) => `<div class="lpRecord">
   <h4>${label(t.last)}<span>${t.reasons.length ? 'Fails · ' + t.reasons.map((n) => ({ exit: 'peel', duel: 'duel', river: 'river' })[n]).join(' and ') : 'Holds'}</span></h4>
   <p>${side ? 'Engage · ' + (t.tools.start.join(', ') || 'none') + (s.variant === 'duelist_veto' ? '　/　Side · ' + (t.tools.side.join(', ') || 'none') : '') : 'Resets · ' + (t.tools.reset.join(', ') || 'none') + '　/　Anchors · ' + (t.tools.anchor.join(', ') || 'none')}</p>
  </div>`,
    )
    .join('')}
  ${ctx.button('swLine', 'Compare plans', 'textlink', s.fourth)}
 </div>`
}

function proof(ctx, s, report) {
  const { button, icon } = ctx,
    test = s.test
  const rows = report.audit.filter((a) => a.objective === s.objective)
  const observed = test.reversals.find((q) => q.champion === 'Xin Zhao' && q.fourth === 'Wukong')
  const withSupport = rows.filter((x) => x.kept)
  return `<div class="lpNotes swNotes">
 <div class="lpMeta">Retrospective test　/　${goal(s)[0]}</div>
 <h3>When does a ban become a pick?</h3>
 <p>We tested every supported fourth. After one Liquid ban, a champion must be Cloud9’s only optimal ban. After another, against the same fourth, every working pair must include that champion. A tie, a missing fourth or an empty answer never forces a pick.</p>
 <div class="swFinding">
  <strong>${quantify(test.reversals.length, 'reversal')}</strong>
  <p>${test.legal} incoming bans × ${test.legal - 1} responses. ${test.effects} distinct incoming effects. ${test.arms.find((g) => g.name === 'Other')?.count || 0} champions behave alike because neither team can use them here.</p>
  ${test.reversals
    .map(
      (r) => `<h4>${label(r.champion)} against ${label(r.fourth)}</h4>
    <p>Ban after ${r.banCount} incoming names (${r.ban.length} effects). Need the champion with ${r.fourth} fourth after ${r.need.join(' or ')}.</p>`,
    )
    .join('')}
 </div>
 ${observed && s.variant === 'sequential' ? `<p>Wukong, Xin Zhao, K’Sante, Gragas and Annie are the five names outside the ${observed.banCount}. Wukong and Xin cannot be picked if banned. K’Sante and Gragas produce tied options. Annie changes which side needs Xin.</p>` : ''}
 <h4>Challenge the Jayce–Annie switch</h4>
 <p>${withSupport.length} of ${rows.length} specific rules preserve it against Wukong. The rule changes are related and carry no statistical weight. “Exposed” counts incoming names without any complete answer.</p>
 <div class="swAudit">
  <div><span>Assumption</span><span>Exposed</span><span>Switch</span></div>
  ${rows.map((row) => button('swVariant', `<span>${assumptions[row.variant][0]}</span><b>${row.missing}</b><span>${row.kept ? 'Holds' : 'Gone'} ${icon('arrow', 14)}</span>`, 'plain' + (row.variant === s.variant ? ' ptSeen' : ''), row.variant)).join('')}
 </div>
 <p>The published board prompted this test. The search can prove a property of this model. It cannot tell us what Liquid would have done, or which ban wins a game.</p>
 ${button('swRules', 'Change the preparation objective', 'textlink')}
 </div>`
}

const clean = () => ({ variant: 'sequential', objective: 'familiar', first: 'Jayce', fourth: 'Wukong' })
export function switchDesk({ api, ctx, active, render, show, close, focus, fail, partners, practice }) {
  let s = { ...clean() },
    version = 0,
    busy = false,
    error = '',
    audit = null
  const cache = new Map()
  async function read(route, body) {
    const key = route + JSON.stringify(body)
    if (cache.has(key)) return cache.get(key)
    const result = await api(route, body)
    if (cache.size > 20) cache.clear()
    cache.set(key, result)
    return result
  }
  async function load(query, drawer = '', top = true) {
    const token = ++version
    const next = { ...s, ...query }
    const { variant, objective, first } = next
    busy = true
    try {
      const test = await read('switch', { variant, objective })
      const arm = effect(test.arms, first)
      const last = s.first === first ? s.second : null
      // Keep the original ban as a failure witness if changing assumptions
      // removes ALL complete solutions. Unrelated champions can share an effect.
      let second = query.second || (!arm.optimal && last ? last : arm.reply)
      if (second === first) second = arm.reply
      const req = { variant, first, second }
      let d = await read('hinge', req)
      const all = d.row.replies.map((x) => x.fourth)
      const fourth = all.includes(next.fourth) ? next.fourth : d.row.witnessFourth
      if (fourth) d = await read('hinge', { ...req, fourth })
      if (version !== token) return
      s = { variant, objective, first, second, fourth, test, d }
      error = ''
      if (!active()) return
      close()
      render()
      if (top) {
        window.scrollTo(0, 0)
        focus('h1')
      }
      if (drawer) show(drawer, detail(ctx, s), true)
    } catch (e) {
      if (token === version) {
        error = e.message
        fail(e)
        if (active() && !s.d) render()
      }
    } finally {
      if (token === version) busy = false
    }
  }
  function view() {
    if (!s.d && error) return `<p class="load">${ctx.esc(error)} ${ctx.button('swReset', 'Retry')}</p>`
    if (!s.d) {
      if (!busy) load(clean())
      return '<p class="load">Testing the last two bans…</p>'
    }
    return `<article class="swDesk">${decisions(ctx, s)}<footer><span>MĒTIS　/　Closing bans · Model</span>${ctx.button('about', 'Sources & assumptions　↗', 'plain')}</footer></article>`
  }
  function start({
    variant = 'sequential',
    first = 'Jayce',
    second,
    fourth = 'Wukong',
    objective = 'familiar',
  } = {}) {
    close()
    s = clean()
    error = ''
    load({ variant, first, second, fourth, objective })
    if (!active()) location.hash = 'switch'
  }
  async function act(k, v) {
    const wide = (t, h) => show(t, h, true)
    if (k === 'swReset') return load(clean())
    if (!s.d) return
    switch (k) {
      case 'swIncoming':
      case 'swFirstSelect':
        return load({ first: v, fourth: 'Wukong' })
      case 'swOutgoing':
      case 'swSecondSelect':
        return load({ second: v })
      case 'swSelect':
        return load({ second: s.second, fourth: v }, '', false)
      case 'swVariant':
        return load({ variant: v })
      case 'swObjective':
        return load({ objective: v })
      case 'swPlayed':
        return load({ first: 'Jayce', second: 'Jax', fourth: 'Gragas' })
      case 'swFirst':
        return wide('Liquid’s ban', menus(ctx, s, 15))
      case 'swSecond':
        return wide('Cloud9’s ban', menus(ctx, s, 16))
      case 'swFourth':
        return wide('Liquid’s fourth', replies(ctx, s))
      case 'swContext':
        return wide('The opening', openers(ctx, s))
      case 'swBook':
        return wide('Prepared answers', book(ctx, s))
      case 'swRole':
        return wide('Player evidence', card(ctx, s, +v))
      case 'swCompare':
        return wide('Preparation trade-off', compare(ctx, s))
      case 'swRisk':
        return wide('The role behind the answer', risk(ctx, s))
      case 'swRules':
        return wide('Staff assumptions', rules(ctx, s))
      case 'swProof': {
        const token = ++version
        try {
          audit ??= await read('switch', { audit: true })
          if (active() && version === token) wide('All incoming bans', proof(ctx, s, audit))
        } finally {
          if (token === version) busy = false
        }
        break
      }
      case 'swLine':
        if (!v || v === s.fourth) return wide('Last-pick tests', detail(ctx, s))
        return load({ second: s.second, fourth: v }, 'Last-pick tests', false)
      case 'swRoute':
        return wide('Assigned duties', route(ctx, s, +v))
      case 'swPair':
        return partners({
          branch: { first: s.first, second: s.second, variant: s.variant, fourth: v || s.fourth },
        })
      case 'swPrep':
        return practice(s.variant)
    }
  }
  return { act, view, start }
}
