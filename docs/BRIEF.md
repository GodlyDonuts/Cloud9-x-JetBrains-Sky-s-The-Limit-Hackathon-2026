# One opening, two endings

A coach has one practice block left before a Fearless series. Can Cloud9 draft an opening that makes the opponent commit before Cloud9 has to? Which reply defeats it? What should the team rehearse?

## The decisive interaction

1. Select an opponent, roster, date cutoff and series state. Show the unavailable champions and the evidence behind player pools. Let the coach correct those pools.
2. Discover two playable continuations sharing a public opening. They should differ in how they win on the map. Show the exact turn at which the opponent must act, what they can see and how long the ambiguity lasts. Never give either team information from a later turn.
3. Let the coach take the opposing seat. Pick, ban or hedge. Reveal the surviving continuation with the macro evidence behind it. If a reply kills both lines, show it. Compare with committing early and with a conventional flexible opening under the same constraints.
4. Break the plan through plausible replies and legal worst cases. Minimize the sequence responsible for failure, retaining a legal replay. Change one assumption and recompute. Turn the result into a bounded practice plan with a testable objective, a failure criterion and an alternative if the budget shrinks.
5. Rewind to a real historical cutoff and reveal what happened later. Separate feasibility, predicted utility, observed behavior and causal claims. A null result is useful.

## Research directions

Treat these as hypotheses to investigate. Keep the methods that earn their place in the coach's decision.

- Learn macro behavior from trajectories, rotations, objective setup and resource allocation. Find substitutes that preserve a job across champions. Show aligned evidence and counterexamples.
- Mine cross-region adaptations and forgotten strategies. Account for patch, roster, role, sample size and opportunity. Explore unusual viable compositions with quality-diversity search or a better alternative.
- Infer opponent preferences from observed trade-offs. Identify when behavior changes. Test different opponent policies, including a hedge. Show how prior games might change beliefs. Label inferred beliefs as estimates.
- Measure what an opening reveals about the eventual plan. Search for distinct strategies with overlapping prefixes and conflicting opponent responses. Check that both are achievable against intervening picks and bans. Compare against mixed commitments where relevant. A high entropy score alone proves little.
- Automate hypothesis generation, falsification and independent validation. Track failed tests and multiple comparisons. Combine adversarial draft testing, minimal reproductions and budgeted practice allocation. Treat practice outcomes as conditional on coach approval.

## Evidence standard

Use chronological splits by entire series, freeze all features at the cutoff and exclude invalid feeds. Test draft legality, flexible roles, current-game bans versus series locks, missing observations, leakage and deterministic replay. Report denominators, uncertainty, failures, baselines and runtime. If testing early discovery, fix the candidate universe, adoption threshold and horizon before opening the holdout. Count misses and false alarms. A later appearance cannot establish that a strategy works.

## Art direction

Aim for a scientific instrument a coach can operate in seconds. Start with the decision. Let the same visible opening separate into two paths. Use timing, space and typography to expose information as it becomes available. If trajectories appear, they should explain a real decision. Support keyboard navigation, reduced motion, readable contrast and a projector-sized display. Cut anything that competes with the reveal.

The demo should fit three minutes. Give the judge a meaningful choice, let them try to defeat the plan, then show exactly what the coach would change tomorrow.
