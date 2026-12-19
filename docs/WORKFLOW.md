# One pair, three endings and a trap in the checker

**MĒTIS · JetBrains workflow story · League of Legends**

[See the checker in the film](https://www.youtube.com/watch?v=V49lAx-C-4w&t=93s) · [Coaching question](FIFTH.md) · [Python checker](../tools/verify_fifth.py) · [Regression test](../tests/test_fifth.py)

A coach has one turn to commit and three ways the opponent could finish. Finding an answer for each ending sounds useful until you realize the coach would need to see the last pick first.

I used OpenAI Codex to help build the solver and write adversarial tests. I wanted an independent way to check its answer. I used **JetBrains PyCharm Community Edition 2025.2.6.5** to inspect, profile and test a second implementation. I ran the IDE’s command-line inspector, profiler helper and unittest runner. Codex ran separately from PyCharm.

![The two profiler runs as shown in the film. The revised checker makes 11,340 matchup evaluations across 502,320 histories.](figures/pycharm.png)

## The question the profiler answered

The browser solver uses bit masks. A second implementation in Python uses sets and enumerates legal replies independently. I profiled the five-pair case with Skarner available to Liquid using PyCharm’s Python profiler helper. It recorded **455,648 calls** to `Audit.win`. Different ban orders were asking the same matchup question.

I kept the ban loop. For each third and fourth pick, the checker now remembers the last picks a Cloud9 pair leaves legal and which of them would defeat it. After the bans, three things have to hold.

1. Both champions in the pair are still available.
2. Liquid has at least one legal last pick.
3. No surviving last pick beats that same pair under the stated tactical rules.

The second condition is easy to miss. Python’s `all([])` is true. Without an explicit nonempty check, an impossible draft could pass as a perfect defense. I included the exhausted pool in a regression comparing the cached answers with direct tests across all **422** third and fourth pick orders.

| Same five-pair case | Original | Revised |
| --- | ---: | ---: |
| Ordered pick and ban histories | 502,320 | 502,320 |
| Groups after collapsing irrelevant bans | 5,965 | 5,965 |
| Matchup evaluations | 455,648 | 11,340 |

**97.51% fewer matchup checks.** This measures work in the verifier. It says nothing about the speed of a coach’s browser. I repeated both profiles on December 19 and got the same counts.

## What else changed

PyCharm’s inspector flagged two possible uses before assignment and five shadowed names in the checker. The assignments already had a guard. Moving the output inside that guard made the dependency explicit. I clarified the names and checked that both inspection categories cleared for this file.

All ten case tests passed in PyCharm’s unittest runner with the pinned public 2026 inputs. In a separate cross-check, both versions of the checker agreed with the browser search across all 32 model configurations, including both archive bounds. The 24,517,080 histories include overlap across configurations.

On December 19 I ran the wider regression suite with PyCharm’s unittest runner on the local application build including the checker update. With pinned public snapshots, full recomputation and PyArrow 23.0.0 available, **560 tests passed with no skips**. With those optional inputs disabled, 543 passed and 17 skipped. The standalone coaching app needs none of those inputs.

**The decision stayed the same.** Give Liquid Skarner and none of the four-pair plans survive. Keep Cloud9’s original four, add Jayce and Wukong, and the featured line covers Corki, Ezreal and Senna. Whether Annie can initiate independently is still a question for the scrim.

## Reproduce the check

CPython 3.13.1 on macOS arm64, PyCharm CE build PC-252.28539.186. Use a zero hash seed for comparable operation counts. The original checker short-circuits, so enumeration order matters. The browser comparison uses Node.js 22 or newer.

```sh
PYTHONHASHSEED=0 python3.13 -m tools.profile_fifth
python3.13 -m unittest tests.test_fifth
python3.13 -m tools.verify_fifth --all --client
```

<details>
<summary>Run the original PyCharm checks on macOS</summary>

The [profile comparison](../tools/profile_fifth.py) keeps the original loop. Standard Python uses cProfile. To repeat the JetBrains run on a Mac, point the commands below at your PyCharm installation. The bundled helpers are optional. The archive reconstruction skips unless `METIS_RELEASE_SNAPSHOTS` points to the pinned 2026 public files described in [the evidence notes](FIFTH.md#data-and-reproduction).

```sh
ide="/Applications/PyCharm CE.app/Contents"
helpers="$ide/plugins/python-ce/helpers"
work="$(mktemp -d)"
mkdir -p "$work/study/metis" "$work/study/tests" "$work/study/tools" "$work/report"
cp metis/fifth.py metis/relay.py metis/clubs.py metis/draft.py "$work/study/metis"
cp tools/verify_fifth.py "$work/study/tools"
cp tests/test_fifth.py "$work/study/tests"
cp tools/inspection.xml "$work/inspect.xml"
"$ide/bin/inspect.sh" "$work/study" "$work/inspect.xml" "$work/report" -v2 -format json
PYTHONHASHSEED=0 python3.13 -m tools.profile_fifth --helpers "$helpers" --output "$work/snapshots"
PYTHONPATH="$PWD:$helpers:$helpers/pycharm" python3.13 "$helpers/pycharm/_jb_unittest_runner.py" --path tests/test_fifth.py
PYTHONPATH="$PWD:$helpers:$helpers/pycharm" python3.13 "$helpers/pycharm/_jb_unittest_runner.py" -- discover -s tests
```

The inspector produces JSON. The comparison writes two local profile snapshots and a portable summary. Raw traces can contain machine paths. Keep them local.

</details>
