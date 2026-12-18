# Ban him. Keep him.

[Open the ban comparison](http://127.0.0.1:8765/#switch) · [Prepare all branches](http://127.0.0.1:8765/#prep)

At turn 14 of the [June 13 draft](WAVE.md), fix Liquid's later fourth pick as Wukong for the example. Which job should Blaber prepare for Xin Zhao?

## Change one Liquid ban

| TL at 15 | C9 at 16 | TL at 17 | One covered answer | Qualification |
| --- | --- | --- | --- | --- |
| Jayce | Xin Zhao | Wukong | APA Annie, Blaber Vi | A prior role pair. Thanatos has just one earlier top Twisted Fate start. |
| Annie | Gragas | Wukong | Thanatos Gwen, Blaber Xin Zhao | No prior co-start. Twisted Fate must clear mid and rotate. |

Use the same objective in both arms. First cover every modeled fourth with an assignment that withstands every opposing last. Then minimize distinct unseen closing pairs in those roles. Break cost ties by number of duty plans. Keep every tied ban. **Jayce was actually banned.** Cloud9 then banned Jax, Liquid chose Naafiri and the remaining three picks were different. The two lines in the table are computed exercises.

After Jayce, Xin Zhao is the one ban that lets the staff use only co-started pairs. The two Annie plans cover 16 of 17 fourths each. A Vi pick by Liquid requires Wukong instead. The actual Jax ban leaves Gragas, K’Sante and Xin Zhao fourth needing a new pairing. See [the closing search](HINGE.md). After Annie, Gragas is the only ban that preserves any complete response. Into Wukong all three passing pairs use Xin Zhao. The one extra peel credit over Pantheon matters. Gwen is one of three passing tops locally. It becomes unique **under a one-new-pair constraint before either ban**, a different optimization over [one common practice menu](WHOLE_BOOK.md).

## How often does the switch occur?

The [registered retrospective diagnostic](SWITCH_PROTOCOL.md) checked every supported fourth and every champion. Under sequential clearance, Wukong and Xin Zhao are the **only** reversal. The same pair appears if the first cost is number of plans and the second is new pairs. Merely demanding coverage leaves no reversal. Removing a practice cost makes the first ban a choice.

- In 133 of 138 [patch-eligible incoming bans](ROSTERS.md) (23 of 28 distinct effects), Xin Zhao is the sole optimum and Wukong can still be picked fourth. This includes a single action-equivalent group of 111 names. These counts do not estimate pick likelihood.
- Annie is the only incoming ban that forces the opposite job under all tied optima and every passing plan against Wukong.
- The other four are Gragas and K’Sante, where two responses tie, Wukong, where that fourth pick becomes illegal, and Xin Zhao himself. Counting the Wukong ban would give 134 sole optima and change the question.

Only three of the 13 staff rules preserve this switch under the first cost order. Sequential clearance, allowing Yunara to clear, and crediting Ambessa with engage all do. Gragas losing engage or requiring two previous Liquid games admits other bans. Requiring two starts by every player removes the fragile Twisted Fate top. Crediting Jax with engage destroys the repair after Annie. The 13 rules are sensitivity tests chosen for this study. They carry no independent statistical weight.

## Reproduce

`python3 -m metis.switch` emits the three objectives and rule sensitivity. `python3 -m tools.verify_switch` reconstructs all 18,906 ordered literal ban choices from 379 distinct unordered effects. The verifier only shares the draft sequence, the evidence and the policy for admitting champions. It tries all role permutations, fixes each duty assignment before the opponent's last, compares tools directly, and enumerates one and two-card solutions. It rules out larger cheaper menus by permitting all cards using each cheaper set of unseen pairs at once. For the joint question, it enumerates up to four cards and separately tests all prior cards plus each unseen pair. It compares with the primary solvers after building its answers. It found six tied minimal sets for each of the two global objectives.

Roster readiness, private scrim practice, the value of trading objectives, positional reach and actual cooldowns are outside this proof. A coach may reasonably prefer a top answer to Jax or decline the Twisted Fate flex. In that case, drop the policy and inspect the exposed replies.
