# The Fifth Pair

**2:57 · English · 60 fps**

Cloud9 has time to prepare four top–jungle pairs. Six plans survive every modeled reply. One recorded Skarner start changes the answer. The film puts the viewer in Liquid’s seat, tests the fifth assignment and ends with a drill that can fail.

[Watch the film](https://www.youtube.com/watch?v=V49lAx-C-4w) · [JetBrains verification](WORKFLOW.md) · [Method and limits](FIFTH.md) · [Prediction test](CHALLENGE.md)

The 2:57 film uses my recorded voice over the running application. The graphics summarize measurements from the draft search, historical records and independent checker. Loading time is edited out.

## Follow along

If you have the standalone edition, open `METIS.html` for the case. For all studies, run `python3 run.py --port 8765 --no-browser`, then open [The fifth pair](http://127.0.0.1:8765/#relay/fifth).

| Time | Do this in MĒTIS | What to check |
| --- | --- | --- |
| 0:00 | Watch the opening comparison | The 10,009,125 candidates are unordered sets of four drawn from 126 legal pairs. The six pass a draft model. |
| 0:20 | **View the opening** | Keep the first two games’ Fearless locks from June 13, 2026. Substitute the 2027 rosters and give Loki Annie at turn 11. |
| 0:39 | **Take Gnar** | Take one top and ban two. Kennen and Skarner cover all 11 fourth picks under the initial role filter. |
| 0:51 | **Check the archive** | On May 10, Josedeodo played Skarner alongside Yeon and CoreJJ. Normally the role filter needs two starts. |
| 1:07 | **Allow Skarner**, then **Ban Skarner** | Either choice removes Blaber’s last assignment. All six plans share this exposure. The other 20 one-start permissions together leave all six intact. |
| 1:26 | **Show the search** | Changing the role filter reruns the search. Liquid chooses its final pick after Cloud9 locks the same pair for every ending. |
| 1:34 | [Inspect the second checker](WORKFLOW.md) | The comparison counts calls to `Audit.win` across the same 502,320 ordered histories. |
| 1:41 | Close the search. **Restore attack** if you banned Skarner, then **Add a fifth** and **Swap pair** | The filmed search keeps ten distinct champions across five pairs. It finds 40 additions. Jayce and Wukong cover Corki, Ezreal and Senna on this line. |
| 1:52 | **Compare both games**, then **Reveal games** | Only that addition has two exact-five precedents in the prior sample. The team with the larger Yunara lead lost. Two games cannot explain why. |
| 2:09 | **On the Rift**, then alternate the first engager | Keep the same river setup. Can Yunara enter safely after either initiation? These are proposed trials. |
| 2:21 | Turn on **Annie follows only** and **Plan practice** | Modeled coverage falls from 3/3 to 0/3. Check the stop rule. Print the coach sheet and test the losing game’s resource split separately. |
| 2:34 | Open [the retrospective](http://127.0.0.1:8765/#read/retest) in the full lab | At turn 17, predict the final pick in two guesses. The evaluation on 745 LCK Challengers and NACL drafts is separate from the draft guarantee. |

For a live challenge, change one Liquid ban before admitting Skarner. If the coach has room for only four assignments, **Try Lillia**. Decide whether she can force an independent response and then remove that tactical credit. No part of the exercise estimates match win probability.

## After the film

Try the constraint the video leaves in place. Open **Swap pair**. The 40 filmed additions use two new champions each. The current build can also reuse a champion if three independent replies survive each pick order. That adds five options in this scene. All five use Kennen. Choose **Ban Kennen instead of K’Sante** and inspect what remains if Annie can only follow. Restore the turns and take Kennen and Wukong to the Rift. The [independent replay](WORKFLOW.md) explains why the count changed.

## Rebuild the earlier development cut

These commands reproduce the earlier developer walkthrough with a synthetic timing track. The film linked above uses my own narration. The app runs independently of either soundtrack. The recording workflow uses Python 3.13, Playwright 1.57.0 and its Chromium, Node 24.4, kokoro-js 1.2.1 and FFmpeg 8.1 with libx264 and ffprobe. Initial installation and model setup require a connection. The only narration input is the script. Once model files are cached, set `METIS_VOICE_OFFLINE=1` to prevent remote model lookup.

```sh
metis_repo="$PWD"
metis_film="$(mktemp -d)"
python3.13 -m venv "$metis_film/env"
"$metis_film/env/bin/python" -m pip install playwright==1.57.0
"$metis_film/env/bin/python" -m playwright install chromium
cp tools/narrate.mjs "$metis_film/"
(cd "$metis_film" && npm install --no-fund --no-audit kokoro-js@1.2.1 && \
  node narrate.mjs "$metis_repo/tools/demo.json" "$metis_film/cues")
"$metis_film/env/bin/python" tools/record_demo.py "$metis_film/cues" --check
"$metis_film/env/bin/python" tools/record_demo.py "$metis_film/cues"
```

Run this in a clean checkout to avoid overwriting local media. The final command writes the private `artifacts/metis-walkthrough.mp4` and its matching `artifacts/metis-walkthrough.srt`. Add `--work` to retain intermediate shots. An existing set of WAV files named `01.wav` through `22.wav` works with the same cue sheet. Timing comes from the recordings. A production run aborts at 179 seconds or longer.

[The recorder](../tools/record_demo.py) starts a disposable loopback server, clicks visible controls, steps finite CSS animations at 25 frames per second and edits out loading time. Editorial additions are the click halo, the chapter and caption band, and the voice track. [The voice script](../tools/narrate.mjs) uses Kokoro’s `af_heart` voice with 8-bit CPU weights. Exact timing may vary with model and runtime versions. [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) · [ONNX Community release](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX)

## Credits

Match facts and draft data are adapted from LoL-Draft, Leaguepedia and ChainCC. Champion artwork is from Riot Data Dragon. See the linked notices for author credits, modifications, model assumptions and license terms. [Data notices](../metis/open/NOTICE.md) · [Art credits](ART.md) · [Match study](FIFTH.md)

MĒTIS is not endorsed by Riot Games and does not reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
