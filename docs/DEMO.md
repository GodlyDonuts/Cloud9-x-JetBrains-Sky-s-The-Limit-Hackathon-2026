# The fifth pair

The [script](../tools/demo.json) drives a private, English-language, 1080p film of the running application. The December 18 cut runs **2:48.96**. The caption band distinguishes the draft model, public match records and proposed rehearsal. The voice is synthesized locally. The recording contains app illustrations and public match facts.

## Operate the film

Open `METIS.html` or launch `python3 run.py` and open **The fifth pair**. For a predictable local URL, run `python3 run.py --port 8765 --no-browser` and open [The fifth pair](http://127.0.0.1:8765/#relay/fifth).

| Film | Action | What to look for |
| --- | --- | --- |
| 0:08 | **View the opening**, then **Take Gnar** | Liquid takes a shared top and bans two more tops. Kennen and Skarner stay available. The June Fearless opening uses the 2027 roster and changes Cloud9's turn 11 to Annie. |
| 0:38 | **Check the archive** | Josedeodo’s one Skarner start in the 2026 sample was alongside Yeon and CoreJJ. They were playing for Liquid. |
| 0:55 | **Allow Skarner**, then **Ban Skarner** | Liquid can take Skarner fourth, or Cloud9 can ban him first. Either action removes Blaber's last pair. The search certifies zero sets of four under the changed role filter. |
| 1:23 | **Add a fifth** | Return to the original bans and keep all four prepared pairs. Jayce and Wukong cover the three possible bot endings on this line. Cloud9 has to take the pair before seeing the last pick. |
| 1:38 | **Compare both games**, then **Reveal games** | Two teams played the exact five into Viktor. Both led at 15 minutes. Nongshim lost despite a larger gold lead for Yunara. Different opponents and patches limit what the comparison can establish. |
| 2:08 | **On the Rift**, **Force a response**, **Reverse the order**, then **Plan practice** | Commit to the five-person river contest. Reverse who starts across matched reps and ask whether Yunara can enter safely after either start. Practice outcomes are open. |
| 2:40 | **Coach sheet** | Carry the selected five, draft sequence, possible last picks and matched-rep instructions into practice. |

For a live session, let the judge edit a Liquid pick or ban before allowing Skarner. Let them choose a match winner before revealing it. If four pairs are the budget, choose **Try Lillia** in the repair and ask what would count as an independent Lillia start. The model and both evidence checks are described in [The fifth pair](FIFTH.md).

## Rebuild the video locally

The product runs independently of the recording tools. The recording workflow uses Python 3.13, Playwright 1.57.0 and its Chromium, Node 24.4, kokoro-js 1.2.1 and FFmpeg 8.1 with libx264 and ffprobe. Initial installation and model setup require a connection. The only narration input is the script. Once model files are cached, set `METIS_VOICE_OFFLINE=1` to prevent remote model lookup.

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

The final command writes the private `artifacts/metis-walkthrough.mp4` and its matching `artifacts/metis-walkthrough.srt`. Add `--work` to retain intermediate shots. An existing set of WAV files named `01.wav` through `22.wav` works with the same cue sheet. Timing comes from the recordings. A production run aborts at 179 seconds or longer.

[The recorder](../tools/record_demo.py) starts a disposable loopback server, clicks visible controls, steps finite CSS animations at 25 frames per second and edits out loading time. Editorial additions are the click halo, the chapter and caption band, and the voice track. [The voice script](../tools/narrate.mjs) uses Kokoro’s `af_heart` voice with 8-bit CPU weights. Exact timing may vary with model and runtime versions. [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) · [ONNX Community release](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX)

## Credits

Match facts and draft data are adapted from LoL-Draft, Leaguepedia and ChainCC. Champion artwork is from Riot Data Dragon. See the linked notices for author credits, modifications, model assumptions and license terms. [Data notices](../metis/open/NOTICE.md) · [Art credits](ART.md) · [Match study](FIFTH.md)

MĒTIS is not endorsed by Riot Games and does not reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
