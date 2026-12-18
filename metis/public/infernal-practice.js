import { judgement } from './infernal-model.js'
import { portrait } from './map.js'
import { video } from './proof.js'

const calls = ['Finish', 'Turn', 'Give']
const heading = (s) => (s.call >= 0 && s.call !== null ? calls[s.call] : 'Open')
const asInt = (x) => x.toLocaleString('en-US')
function margin(d) {
  if (!d.precision.probes.length) return ''
  const band = d.precision.bands.find((b) => b.order.join() === 'Smite,Rend')
  if (!band) return ' No whole HP start passes with Smite into Rend.'
  const interval = band.low === band.high ? asInt(band.low) : asInt(band.low) + '–' + asInt(band.high)
  return ' Smite into Rend passes only at ' + interval + ' starting HP in the model.'
}
const setup = (d) =>
  `${d.clock} · ${asInt(d.hp)} HP. Two-drake test, ${asInt(d.settings.damage)} physical and magic including ${asInt(d.settings.rend)} Rend${d.settings.lost ? ' (withdrawn)' : ''}. Add ${asInt(d.settings.fixed)} other true. C9 Smite ${asInt(d.settings.smite)}, KC ${asInt(d.settings.enemy)}. ${d.settings.access ? 'Allow Vi one reply.' : 'Exclude Vi in the model.'}`
const lens = (s) =>
  s.call === 0
    ? 'Ask for the final hit and who keeps Vi out. Abort if either job is lost.'
    : s.call === 1
      ? 'Call off damage together. Check whether Vi can still reach the drake before the team can restart.'
      : s.call === 2
        ? 'Mark the exit before contact. Track deaths and the next setup separately from the drake.'
        : 'Ask for the first call before disclosing Vi’s access.'

export function protocol(s) {
  const d = s.data
  const withdrawn = d.settings.lost || d.settings.frame === 1
  const rows = [
    {
      title: 'Vi denied',
      what: 'Hold the approach until the last allied hit. Verify Vi’s first possible Smite in the replay. A knockup alone gives no credit.',
    },
    {
      title: 'Vi returns',
      what: 'Bring Vi into sight and range during the finish. Give her the declared charge. If she gets a lethal window, mark it even if she loses the Smite.',
    },
  ]
  return {
    now: heading(s),
    lens: lens(s),
    rows,
    setup: setup(d) + margin(d),
    fixed: `Blaber owns Smite and the finish call. Thanatos reports Vi’s access. ${withdrawn ? 'No new Rend. Keep Tactical out of reach in both trials.' : 'Tactical reports the measured Rend or calls it lost. Keep his availability the same in both trials.'}`,
    summary: judgement(d).join('. '),
    target: `The physical and magic target at two drakes is ${asInt(d.soul.target)} HP for a lethal soul-point total. The credited amount is ${asInt(d.available)}.`,
  }
}
const fields = [
  ['call', 'Final call', calls],
  ['access', 'Vi had room to Smite during the finish', ['Yes', 'No', 'No finish', 'Unknown']],
  ['owner', 'Drake', ['Cloud9', 'KC', 'Neither', 'Unknown']],
  ['loss', 'Cloud9 deaths before reset', ['None', 'One or more', 'Unknown']],
]
export function grade(row) {
  if (!fields.every(([key, , options]) => options.includes(row[key]))) throw Error('Check the trial record.')
  if (row.access === 'Yes') return 'Exposed'
  if (row.access === 'Unknown' || row.loss === 'Unknown' || row.owner === 'Unknown') return 'Review'
  if (row.loss === 'One or more') return 'Exit cost'
  if (row.call === 'Finish') return row.access === 'No' && row.owner === 'Cloud9' ? 'Secured' : 'Review'
  return row.access === 'No finish' ? 'No finish or deaths' : 'Review'
}
const summary = (r) =>
  r
    ? `${grade(r)} · ${r.call} · Vi window ${r.access} · Drake ${r.owner} · Deaths ${r.loss}${r.at ? ' · First access ' + r.at : ''}${r.hp ? ' · Exposed at ' + r.hp + ' HP' : ''}`
    : 'Call __________　 Vi window ______　 Drake ______　 Deaths ______'
export function entry(s, ctx, index) {
  const { rows } = protocol(s)
  return `<div class="inNotes">
 <span class="inLabel">Staff record　/　${rows[index].title}</span>
 <p>Log only an actual rehearsal. Review the recording for a positive health value within Vi’s available Smite tier while she had sight and range. Record unknown if the evidence is unclear.</p>
 <div class="inLog">${fields.map(([key, title, options]) => `<label>${title}<select id="inLog-${key}" required><option value="">Select</option>${options.map((name) => `<option>${name}</option>`).join('')}</select></label>`).join('')}
     <label>First Vi access (optional)<input id="inLog-at" type="text" maxlength="6" autocomplete="off" placeholder="mm:ss" pattern="[0-9]{1,3}:[0-5][0-9]"></label>
     <label>First exposed HP (optional)<input id="inLog-hp" type="number" min="1" max="1400" step="1" inputmode="numeric"></label></div>
 <p class="inMessage" role="alert"></p>
 <p>One row per rep. Saved only in this tab until reload. Export the log before leaving.</p>
 ${ctx.button('inLog', 'Record trial', 'primary', index)}
 </div>`
}
export function readTrial(enemy) {
  const record = {}
  for (const [k] of fields) {
    const el = document.querySelector('#inLog-' + k)
    if (!el.reportValidity()) return null
    record[k] = el.value
  }
  const at = document.querySelector('#inLog-at')
  const hp = document.querySelector('#inLog-hp')
  const error = document.querySelector('.inMessage')
  if (!at.reportValidity() || !hp.reportValidity()) return null
  if (at.value && !/^[0-9]{1,3}:[0-5][0-9]$/.test(at.value)) {
    error.textContent = 'Use the game clock in minutes and seconds.'
    return null
  }
  if (record.access === 'Yes' && !enemy) {
    error.textContent = 'The setup gives Vi no Smite. Check the selected tier before scoring an exposure.'
    return null
  }
  if (hp.value && (record.access !== 'Yes' || Number(hp.value) > enemy)) {
    error.textContent = 'Enter exposed HP only for a Vi window at or below her chosen Smite tier.'
    return null
  }
  record.at = at.value
  record.hp = hp.value ? Number(hp.value) : null
  return record
}
export function notes(s) {
  return (
    [
      'MĒTIS   /   Infernal drill   /   Staff entries only',
      'The exercise was inspired by Worlds 2026, game 2. These staff records are not historical match results.',
      'Review rules and assumptions in docs/INFERNAL.md.',
      ...s.log.map((r, i) =>
        ['', `Trial ${i + 1}   /   ${r.script}`, `Initial call · ${r.initial}`, r.setup, summary(r)].join(
          '\n',
        ),
      ),
    ].join('\n') + '\n'
  )
}
export function practice(s, ctx) {
  const { button, icon } = ctx
  const p = protocol(s)
  return `<section class="inPractice">
  <div class="inField">
    <div>${portrait('Vi')}<span class="inLabel">Change only Vi’s access</span></div>
    <h2>Who can <em>finish?</em></h2>
    <p>${p.fixed}</p>
    <p>${p.lens}</p>
    <div class="inRuling">
       <span class="inLabel">Conditional result　/　${p.now} call</span>
       <p>${p.summary}</p>
       <p>${p.target}</p>
       ${button('inBack', 'Edit the damage test ' + icon('arrow', 16), 'plain')}
    </div>
  </div>
  <div class="inPaper">
    <span class="inLabel">Proposed 15 minutes　/　Staff</span>
    <p>Use the same lineups, HP and spell charges in both trials. Keep Vi’s instruction private. Swap order in the next block.</p>
    ${p.rows.map((r, i) => `<div class="inScript"><div><b>0${i + 1}　 ${r.title}</b>${button('inEntry', 'Log a rep ' + icon('arrow', 15), 'plain', i)}</div><p>${r.what}</p></div>`).join('')}
    ${button('print', 'Print the practice sheet ' + icon('arrow', 17), 'inPrimary')}
  </div>
 </section>
 <div class="inBottom"><p>${p.setup}</p>${button('inModel', 'Review the inputs ' + icon('arrow', 16), 'plain', 'keep')}</div>
 <section class="inSession">
    <div><h2>Staff <em>log.</em></h2>${s.log.length ? button('inSave', 'Export ' + s.log.length + ' ' + (s.log.length === 1 ? 'rep' : 'reps') + ' ' + icon('arrow', 16), 'plain') : ''}</div>
    ${s.log.length ? s.log.map((r, i) => `<div class="inRecord"><strong>${i + 1} / ${r.script}</strong><div><b>${summary(r)}</b><p>${r.setup}</p></div>${i === s.log.length - 1 ? button('inUndo', 'Undo last', 'plain') : ''}</div>`).join('') : '<p>No trials recorded. Only staff entries appear here.</p>'}
    <p>A finish with a Vi window is exposed, regardless of the last hit. Exiting alive and securing the drake are separate outcomes. Unknowns need review. This tab forgets the log on reload.</p>
 </section>`
}
export function sheet(s) {
  const p = protocol(s)
  const group = (c, cs) =>
    `<div class="sheetFive"><div class="sheetRoute"><b>${c}</b></div>${cs.map(([name, champ]) => `<div><small>${name}</small><b>${champ}</b></div>`).join('')}</div>`
  return `<div id="coachSheet">
   <div class="sheetbrand"><span><img src="mark.svg" alt=""> MĒTIS</span><small>LoL / Infernal Drake</small><small>Practice · Proposed 15 min</small></div>
   <div class="sheethead"><div><small>Worlds · Cloud9 vs Karmine Corp · Game 2 · Patch 26.20</small>
      <h2>The second life <em>of Vi.</em></h2></div><small>Initial call · ${p.now}</small></div>
   ${group('Cloud9', [
     ['Thanatos', 'Camille'],
     ['Blaber', 'Wukong'],
     ['Loki', 'Akali'],
     ['Tactical', 'Kalista'],
     ['Vulcan', 'Renata Glasc'],
   ])}
   ${group('KC', [
     ['Canna', 'Jayce'],
     ['Yike', 'Vi'],
     ['Kyeahoo', 'Cassiopeia'],
     ['Caliste', 'Varus'],
     ['Busio', 'Vel’Koz'],
   ])}
   <div class="pageDecision">
      <div><small>Observed · 15 Oct 2026</small><h3>Vi returns at the pit.</h3><p>At 34:05 the drake shows 3,716 HP as Vi resurrects. Tactical dies at 34:09. At 34:16 the drake shows about 1,802. Yike steals it. We do not know the spell readiness.</p></div>
      <div><small>Test assumptions · HP</small><h3>${judgement(s.data)[0]}.</h3><p>${p.setup}</p></div>
   </div>
   <div class="sheetNote"><small>Controlled comparison</small><p>${p.target} The same physical and magic hits land at 55/70 strength with three drakes. Keep other true damage fixed. ${judgement(s.data)[1]}</p></div>
   <div class="sheetkey"><small>Two trials · Staff only</small><small>Withhold the access cue from the caller</small></div>
   <section class="sheetDrill"><h3>00–03 · Set up</h3><p>${p.fixed} ${p.lens}</p></section>
   ${p.rows.map((r, i) => `<section class="sheetDrill"><h3>${i ? '08–13' : '03–08'} · ${r.title}</h3><div><p>${r.what}</p><p>${summary()}</p><p>First access　____ : ____　　First exposed HP　________　　Clip　____________</p></div></section>`).join('')}
   <section class="sheetDrill"><h3>13–15 · Review</h3><p>Check first access, both final casts, and deaths before reset. Mark any overlap with enemy Smite range even on a won last hit. Reverse the order next block. Recheck mechanics on the practice patch.</p></section>
   <div class="sheetend"><p>Staff worksheet · No trial pre-filled · <a href="${video('iFmz2yFuQbw', 13819)}">LoL Esports Latinoamérica · 3:50:19</a> · <a href="https://gol.gg/game/stats/83599/page-timeline/">Event timeline</a> · <a href="https://www.leagueoflegends.com/en-us/news/game-updates/patch-26-1-notes/">Riot mechanics</a> · docs/INFERNAL.md</p></div>
 </div>`
}
