# Visible champion roles · retrospective comparison

Recorded before running the new visible-role comparison. The ordinary draft, the existing catalog repair and several example endings have already been inspected. This is an engineering audit on familiar games. It cannot qualify as a blind forecast.

## Question

If an opening falls outside the player pools, the picks through turn 16 are still public. How many more draft windows can we support by asking about the roles of those six champions alone? Does a repair widen coverage of the opponent’s actual fourth pick, or does it mostly create extra candidates?

## Fixed protocol

Use all 43 Cloud9 first-selection windows across the bundled regular and playoff replays. Freeze each archive on its existing cutoff, including previous picks in the current series as public locks. Never treat those prior games as player evidence. The strict model already supplies two routes in 12. Keep all patch, roster, turn order, utility, opponent-depth and matching rules at defaults. Never impute a player start.

Compare three permission sets using one solver.

1. **Strict** uses the earlier player and role gates directly.
2. **Catalog** allows the existing manual exception proposal in `metis.bridge.opening_approvals`. For each team with no role-complete finish, enumerate assignments of its three visible picks to distinct lanes. New edges must belong to the static catalog. Retain the union of the smallest exception sets that leave at least one full five for that team.
3. **Earlier league** uses the same procedure with a different admissibility rule for new edges. Require that at least one series in the frozen LCS history contains that champion and role on any team. Count distinct series using verified role records. Exclude catalog-only roles. Existing player-supported edges remain allowed. Never change a champion absent from the public six.

Tied minimum repairs can represent contradictory assignments. Enumerate the distinct minimum sets for each team and count opposing closing pairs available only by combining tied sets, as well as those common to every such set. A permission is a hypothesis about the role of a shown champion. Keep unsupported results visible. In interactive use preserve manual vetoes.

## Evaluation

Build each candidate menu and all legal opposing fourth picks and unordered closing pairs from the public inputs before comparing to actual selections. A scorable window has two different Cloud9 plans under the existing definition. Count a window without a plan as a miss for the primary all-window measures. Keep the playoff subgroup separate. Report for each policy

- Scorable windows, series represented, retreats from strict support, number of extra permissions and total fourth-pick candidates.
- Main outcomes of actual fourth picks covered and actual opponent closing pairs covered over all 43. Also report over supported windows. An opposing pair means both champions could be assigned together by that opponent in isolation, without conditioning on the historical intervening Cloud9 picks.
- Diagnostic accuracy of the new permissions. Where the replay itself has verified matching role labels, count how many permissions match the published champion’s role. Include both teams, including partial repairs even when a two-route plan remains unavailable. Report missing cases. The player need not match the default starter. This metric measures whether a suggested lane occurred, never player comfort.
- Sensitivity to ties for the catalog and earlier-league methods. Count windows with multiple minimum sets and show how the opposing candidate set changes. Include the first informative failure, ordered by replay ID, even if a method increases coverage.

The primary comparison is descriptive, with no pass requirement. Keep strict as the product default. Any permission change requires explicit staff action. Later labels evaluate the test only. No game outcomes, retrospective player labels, effectiveness claims or significance tests enter selection.
