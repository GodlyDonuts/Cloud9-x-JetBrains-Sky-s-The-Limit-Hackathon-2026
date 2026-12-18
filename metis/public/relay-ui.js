import { asset } from './asset.js'
import { portrait } from './map.js'
import { gallery } from './riot/gallery.js'

export const K = "K'Sante",
  X = 'Xin Zhao',
  A = 'Ambessa',
  P = 'Poppy',
  G = 'Gragas',
  Z = 'Zyra',
  M = 'Maokai'
export const title = (s) => s.replaceAll("'", '’')
export const pair = (names) => names.map(title).join(' + ')
export const icon = (c) => portrait(c)
export const champ = (c) => `<span class="rlChampion">${portrait(c)}${title(c)}</span>`
export const caps = (s) => `<div class="rlCaps">${s}</div>`
export const rule = (s) => `<div class="rlKicker">${s}</div>`
export const face = (c, alt = '') =>
  `<img alt="${alt}" src="${asset('riot/' + gallery[c])}" draggable="false">`
export const lead = (s) => `<h1 tabindex="-1">${s}</h1>`
export const num = (n) => String(n).padStart(2, '0')
export const count = (n, noun) => n + ' ' + noun + (n === 1 ? '' : 's')
export const back = `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M20 11H4M10 5l-6 6 6 6"/></svg>`
export const next = `<svg viewBox="0 0 26 21" width="26" height="21" fill="none" stroke="currentColor" stroke-width="1.45" aria-hidden="true"><path d="M1 10.5h23m-7-7 7 7-7 7"/></svg>`
export const chevron = `<svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M2 5l5 5 5-5"/></svg>`
export const diamond = `<svg width="15" height="19" viewBox="0 0 15 19" aria-hidden="true"><path d="M7.5 0 10 7 15 9.5 10 12 7.5 19 5 12 0 9.5 5 7Z" fill="currentColor"/></svg>`
export const redo = `<svg width="17" height="17" viewBox="0 0 20 20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M4 9a6.5 6.5 0 1 1 .8 5M3 4v5h5"/></svg>`
export const plain = (ctx, key, s, arg = '', extra = '') => ctx.button(key, s, 'plain rlText ' + extra, arg)
export const cta = (ctx, key, s, arg = '', extra = '') =>
  ctx.button(key, s + next, 'primary rlCta ' + extra, arg)
export const link = (href, title) =>
  `<a href="${href}" rel="noopener noreferrer" target="_blank">${title} ↗</a>`
export const indexLink = (ctx, i, heading) =>
  `<button data-do="rlPage" data-val="${i}" class="plain rlIndexLink">${heading}${next}</button>`
export const format = (s) => s.map(title).join(', ')
export const unique = (values) => Array.from(new Set(values))
export const phrase = (a) =>
  a.length === 1 ? title(a[0]) : format(a.slice(0, -1)) + ' or ' + title(a.at(-1))
export const countText = (a) => a.both.length + ' / ' + a.replies.length
export const modeTitle = {
  river: 'River fight',
  side: 'Side pressure',
  both: 'Two plans',
  either: 'At least one',
  same: 'Same five',
  react: 'Call after last',
}
export const teamName = { F: 'Cloud9', S: 'Liquid' }
export const stages = ['The ban', 'Draft tree', 'The Rift', 'Practice', 'Last pick']
export const scenes = {
  flex: 'Both roles',
  top: 'Top only',
  jungle: 'Jungle only',
  zyra: 'Neither role',
  early: 'Maokai',
  'early-gragas': 'Gragas',
  'early-ksante': 'K’Sante',
}
export const sourceNames = {
  ...Object.fromEntries(
    Array.from({ length: 32 }, (_, i) => [
      'fifth-' + i,
      'Annie · ' +
        (i & 1 ? 'Skarner' : 'two starts') +
        (i & 16 ? ' + Lillia' : '') +
        (i & 14 ? ' · ' + i : ''),
    ]),
  ),
  full: '2026 · two starts',
  signal: 'Poppy jungle · Xin initiates',
  pin: 'Poppy can pin',
  'pin-ksante': 'K’Sante starts and peels',
  'pin-init': 'K’Sante only starts',
  'pin-top': 'Morgan Poppy',
  'pin-both': 'Both objections',
  'pin-shove': 'Shove spent',
  'pin-zone': 'No Taliyah zone',
  'pin-split': 'Separate jobs',
  'pin-senior': 'Senior games only',
  'pin-no-poppy': 'No Poppy exception',
  zyra: 'Allow Blaber Zyra',
  top: 'Poppy top only',
  jungle: 'Poppy jungle only',
  flex: 'Poppy in both roles',
  early: 'Ban Maokai early',
  'early-ksante': 'Ban K’Sante early',
  'early-gragas': 'Ban Gragas early',
  senior: 'Exclude development',
  three: 'Three starts',
  one: 'One start',
  split: 'Separate clear and move',
  shove: 'No Taliyah shove',
  zone: 'No Taliyah zone',
  xin: 'Xin Zhao can initiate',
  ambessa: 'No Ambessa initiation',
  jax: 'No Jax initiation',
  neither: 'Neither top can initiate',
  fresh: 'Remove series locks',
  galio: 'Flex + Frog Galio',
  ivern: 'Allow Blaber Ivern',
  maokai: 'Allow Blaber Maokai',
  kennen: 'Senior + Kennen',
  roots: 'No Zyra exit',
  'zyra-xin': 'Zyra + Xin initiates',
  'zyra-shove': 'Zyra · no shove',
  'zyra-split': 'Zyra · separate tasks',
  'zyra-senior': 'Zyra · senior only',
  'duo-anchor': 'Galio + no Poppy anchor',
  tf: 'Loki Twisted Fate',
  'tf-zyra': 'Twisted Fate + Zyra',
  archive: 'Both 2024–25 pools',
}
export const roleCaption = (n) =>
  ({ [G]: 'Top', [K]: 'Top', [X]: 'Jungle', [M]: 'Jungle', [P]: 'Top or jungle' })[n]
export const cutoffs = {
  cloud: 'https://cloud9.gg/teams/league-of-legends/',
  liquid: 'https://teamliquid.com/games/league/lcs',
  coach:
    'https://www.sheepesports.com/en/articles/c9-iwdominate-right-now-were-losing-the-fights-that-we-should-win/en',
  december: 'https://www.kmib.co.kr/en/article/20261204500368',
  elder:
    'https://www.sheepesports.com/fr/articles/lyon-get-revenge-on-cloud9-and-advance-to-lcs-2026-summer-finals/en',
  timeline: 'https://gol.gg/game/stats/83295/page-timeline/',
  vod: 'https://lolesports.com/en-US/vod/115565004607949423/4/5nGQj4T6pEg',
  cloudgame: 'https://gol.gg/game/stats/79297/page-fullstats/',
  origin: 'https://chaincc.lol/free/data',
  lcs: 'https://lolesports.com/en-US/lolesports/news/lcs-2027-split-1-',
  patch:
    'https://www.leagueoflegends.com/en-ph/news/dev/tldw-season-1-2027-dev-update---lol-website-article-lollol27-s1225r001/',
}
export function caption(q) {
  if (q.startsWith('fifth-')) {
    const i = Number(q.slice(6))
    return [
      'Two 2026 starts per role. Liquid can play Poppy in both roles. Xin Zhao and Poppy can start or peel.',
      i & 1 ? 'Josedeodo can take Skarner.' : '',
      i & 2 ? 'Allow his older Nidalee.' : '',
      i & 4 ? 'Exclude Challengers and promotion games.' : '',
      i & 8 ? 'K’Sante only peels.' : 'K’Sante can also start.',
      i & 16 ? 'Allow Blaber’s Lillia.' : '',
    ]
      .filter(Boolean)
      .join(' ')
  }
  if (q === 'pin-no-poppy')
    return 'Two starts per player and role. Xin Zhao can start or stop a fight. Remove the exception for Josedeodo’s Poppy.'
  if (q.startsWith('pin-'))
    return (
      caption('pin') +
      ' ' +
      {
        'pin-ksante': 'K’Sante can initiate as well as peel.',
        'pin-init': 'K’Sante can initiate, with no disengage credit.',
        'pin-top': 'Allow Morgan’s three 2024 Poppy starts in top.',
        'pin-both': 'Allow Morgan Poppy top. Credit K’Sante with initiation as well as peel.',
        'pin-shove': 'Remove Taliyah’s Shove as a way out.',
        'pin-zone': 'Withhold Taliyah’s fight control.',
        'pin-split': 'Separate players must handle the wave and rotation.',
        'pin-senior': 'Exclude Challengers and promotion games from both pools.',
      }[q]
    )
  if (q === 'signal' || q === 'pin')
    return (
      'Two 2026 starts in role. Add Josedeodo’s Poppy in jungle. Give Xin Zhao both initiation and disengage. ' +
      (q === 'pin' ? 'Poppy can also initiate with a wall stun.' : 'Poppy is credited with disengage only.')
    )
  if (q === 'full')
    return 'At least two 2026 starts in the assigned role for each player on both teams. Count Ambessa and Jax as engage. One player can clear then rotate.'
  if (q === 'archive')
    return '2026 plus every available role with two starts in the 2024–25 archive, applied to both rosters. Earlier starts are hypotheses about present readiness.'
  if (q === 'zyra')
    return 'Start with two 2026 appearances per player and role. Add Blaber’s older Zyra. No extra Poppy roles for Liquid.'
  if (q === 'jungle' || q === 'top' || q === 'flex')
    return (
      'Add Blaber’s Zyra. Liquid can play Poppy ' +
      { flex: 'in top or jungle', top: 'top only', jungle: 'in jungle only' }[q] +
      '. These are staff permissions.'
    )
  if (q.startsWith('early'))
    return (
      'With Zyra and both Liquid Poppy roles allowed, replace the Akali ban with ' +
      scenes[q] +
      '. Hold intervening choices fixed unless a mid response is selected.'
    )
  return {
    senior: 'Keep the two-start filter but exclude LCK Challengers and CBLOL Promotion on both sides.',
    one: 'Allow one 2026 role start on both teams. A wider opposing pool can offset a new Cloud9 option.',
    three:
      'Require three starts. Liquid can exhaust its measured bot pool by banning Ezreal and Corki. An empty pool fails the guarantee.',
    split:
      'Require different players to clear mid and rotate to the fight. A player away on side cannot help the four.',
    shove: 'Taliyah spends her shove to clear or cannot reach the threat. Remove her exit credit.',
    zone: 'Do not credit Taliyah with control of the fight area. She can still shove, clear and rotate.',
    xin: 'Give Xin Zhao initiation on both sides in addition to his existing disengage.',
    ambessa: 'Keep Jax as engage. Do not count Ambessa as a fight starter on either team.',
    jax: 'Keep Ambessa as engage. Do not count Jax as a fight starter on either team.',
    neither: 'Withhold initiation credit from both Jax and Ambessa, for both teams.',
    fresh:
      'Keep the same ten actions but release all twenty previous game picks. This is an artificial first-game control.',
    galio:
      'With Zyra and both opposing Poppy roles, grant Frog his one-start Galio. Test the cost of admitting one more top.',
    ivern: 'Give Blaber Ivern instead of Zyra. His three recorded 2024 starts are historical evidence only.',
    maokai: 'Give Blaber his single 2026 Maokai start. Keep the two-start threshold otherwise.',
    kennen: 'Exclude development and promotion leagues. Permit Frog Kennen from four LCK Challengers starts.',
    roots: 'Allow Blaber Zyra but remove her exit credit. A late root cannot stop the entry.',
    'zyra-xin': 'Approve Blaber Zyra and let Xin Zhao initiate on either team.',
    'zyra-shove': 'Allow Zyra. Taliyah has no shove left after clearing or rotating.',
    'zyra-split': 'Approve Zyra but require different players to clear mid and rotate.',
    'zyra-senior': 'Allow Zyra but drop LCK Challengers and CBLOL Promotion appearances for both teams.',
    'duo-anchor':
      'With Zyra, Galio and both Poppy roles, withhold Poppy’s front line credit on both sides. This is a sensitivity check.',
    tf: 'Give Loki his September 2025 Twisted Fate start. Frog can still take Twisted Fate top.',
    'tf-zyra': 'Permit Loki Twisted Fate and Blaber Zyra from earlier seasons. No extra Liquid roles.',
  }[q]
}
