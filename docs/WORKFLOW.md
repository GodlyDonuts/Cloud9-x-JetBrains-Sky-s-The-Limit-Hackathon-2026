# One pair, three endings and a trap in the checker

**MĒTIS · JetBrains workflow story · League of Legends**

[See the checker in the film](https://www.youtube.com/watch?v=V49lAx-C-4w&t=93s) · [Coaching question](FIFTH.md) · [Python checker](../tools/verify_fifth.py) · [Kotlin replay](../tools/Reuse.kt) · [What changed after filming](#the-assumption-i-changed-after-recording)

A coach has one turn to commit and three ways the opponent could finish. Finding an answer for each ending sounds useful until you realize the coach would need to see the last pick first.

I used OpenAI Codex to help build the solver and write adversarial tests. I wanted an independent way to check its answer. I used **JetBrains PyCharm Community Edition 2025.2.6.5** to inspect, profile and test a second implementation. I ran the IDE’s command-line inspector, profiler helper and unittest runner. After recording the demo I used **IntelliJ IDEA** to test a constraint the film takes for granted. That work put five more answers on the coach’s screen. Codex ran separately from the IDEs.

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

At the time of the profile, all ten case tests passed in PyCharm’s unittest runner with the pinned public 2026 inputs. In a separate cross-check, both versions of the checker agreed with the browser search across all 32 model configurations, including both archive bounds. The 24,517,080 histories include overlap across configurations.

On December 19 I ran the wider regression suite with PyCharm’s unittest runner on the local build with the profile change, before the Kotlin extension. With pinned public snapshots, full recomputation and PyArrow 23.0.0 available, **560 tests passed with no skips**. With those optional inputs disabled, 543 passed and 17 skipped. The standalone coaching app needs none of those inputs.

**The decision stayed the same.** Give Liquid Skarner and none of the four-pair plans survive. Keep Cloud9’s original four, add Jayce and Wukong, and the featured line covers Corki, Ezreal and Senna. Whether Annie can initiate independently is still a question for the scrim.

## The assumption I changed after recording

The film says 40 additions work. I had required ten different champions across the five rehearsals. I wanted to know whether that restriction was costing the coach a useful option. Cloud9 only fields **one** of those pairs in the actual game.

I wrote a [Kotlin replay](../tools/Reuse.kt) with a different route to the answer. It reads the public role pools, champion jobs, four prepared pairs and ban policy. It gets no candidate list or results from the app. It reconstructs the 126 pairs, expands the opponent’s role permutations and walks both bans in order. It keeps a fifth pair only if it works everywhere the original four fail.

I used **IntelliJ IDEA Community Edition 2025.2.6.6** from the command line. Its bundled Kotlin compiler built the replay, JetBrains Runtime ran it, and IntelliJ’s JUnit runner ran [four tests](../tools/ReuseTest.kt). One test gives Cloud9 two pairs. Each beats a different final pick. Both lose the blind decision. Another test takes away the only losing reply, leaving one real ending. All four tests passed. The IDE’s formatter and inspector also processed the two standalone files. The inspector reported IDE diagnostics during export, so I relied on compilation with warnings treated as errors and executable comparisons for verification.

**Five additional pairs survived for each of the six openings.** In every case the top laner was the one originally paired with Skarner. The browser now checks whether three replies with no shared champion survive *each* opposing pick order. Those three can change from one order to the next. The Kotlin and Python results agreed on every pair for the featured policy. They share the underlying role labels, which still need testing in scrims.

![Each of the 45 marks represents one extra top and jungle pair for the featured opening. When Annie follows, just five Kennen pairs work in the filmed position. Banning Kennen instead of K’Sante removes all five.](figures/reuse.png)

<details>
<summary>Read the counts for the featured four pairs</summary>

| Try this in **Swap pair** | Two new champions | Reuse Kennen |
| --- | ---: | ---: |
| Normal initiation rules, every supported draft | 40 | 5 |
| On the filmed line, Annie can only follow | 0 | 5 |
| Same constraint, ban Kennen instead of K’Sante | 0 | 0 |

</details>

In **Swap pair**, set Annie to follow. Then change Liquid’s ban from K’Sante to Kennen. These two tests concern individual positions. The second still has 13 answers **outside** the 45. K’Sante and Wukong can handle that position but cannot be the sole addition to the four across the normal draft. [Replay the counterexample](FIFTH.md#can-the-coach-keep-kennen).

This also exposed a bug in the drill. The map counted two starters but still asked Annie to go first after removing that job. Kennen and Wukong now take turns in the drill, the journal and the printable sheet. With Jayce instead of Kennen, the same change leaves only Wukong. The instruction becomes “Hold the fight.”

I unpacked the updated judging ZIP and ran it with PyCharm’s unittest runner and the same pinned public inputs. **All 562 tests passed with no skips.** The default suite without optional inputs passed 545 and skipped 17.

## Reproduce the Python check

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

## Reproduce the Kotlin replay

This is an optional development check. The judging app needs neither a JVM nor an IDE. I ran it with IntelliJ IDEA CE build IC-252.28539.187, its Kotlin 2.1.21 compiler and JetBrains Runtime 21.0.9. From the repository root, with a local Kotlin compiler and Java on your path, run

```sh
work="$(mktemp -d)"
kotlinc -Werror tools/Reuse.kt -include-runtime -d "$work/reuse.jar"
python3 -m tools.check_reuse | java -Xmx256m -jar "$work/reuse.jar" > "$work/replay.tsv"
python3 -m tools.check_reuse "$work/replay.tsv"
```

The first row reports 126 eligible pairs, 422 pick orders, 502,320 ordered histories through turn 16 and 171,000 positions after grouping equivalent bans and expanding turn 17. The next six rows are the surviving pairs. The final two are all passing pairs in the follow-only stress tests. The [comparison](../tools/check_reuse.py) fails on any disagreement.

To redraw the [comparison](figures/reuse.png) with [Pillow](https://pypi.org/project/pillow/) installed, run `python3 -m tools.reuse_figure "$work/replay.tsv" "$work/reuse.png"`. The plotter checks the replay against Python before drawing any mark. Pillow is optional for the app and solver.

<details>
<summary>Repeat the IntelliJ IDEA tests on macOS</summary>

For this optional check use local copies of [JUnit 4.13.2](https://repo.maven.apache.org/maven2/junit/junit/4.13.2/) and [Hamcrest Core 1.3](https://repo.maven.apache.org/maven2/org/hamcrest/hamcrest-core/1.3/) in a directory of your choice. The jars and IDE binaries are excluded from the source release.

```sh
ide="/Applications/IntelliJ IDEA CE.app/Contents"
export JAVA_HOME="$ide/jbr/Contents/Home"
compiler="$ide/plugins/Kotlin/kotlinc/bin/kotlinc"
lib="$ide/plugins/junit/lib"
deps="/path/to/local/jars"
junit="$deps/junit-4.13.2.jar:$deps/hamcrest-core-1.3.jar"
work="$(mktemp -d)"
"$compiler" -Werror tools/Reuse.kt tools/ReuseTest.kt -cp "$junit" -include-runtime -d "$work/test.jar"
"$JAVA_HOME/bin/java" -cp "$work/test.jar:$lib/junit-rt.jar:$ide/lib/idea_rt.jar:$junit" \
  com.intellij.rt.junit.JUnitStarter -ideVersion5 -junit4 ReuseTest
```

</details>
