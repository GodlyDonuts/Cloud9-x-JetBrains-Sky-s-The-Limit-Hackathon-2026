# Two Yeons. One mid wave.

The [script](../tools/demo.json) drives a private, English-language, 1080p recording of the running application. The December 17 cut lasts **2:54.48**, including pauses and the final decision. The caption band labels observer reconstructions, modeled branches and proposed training. Captions are burned in. A matching SRT is provided. The voice is synthetic. No gameplay footage, music, player audio or third-party video appears. The map shots are our illustrations of separate observations.

## Watch or operate it

Launch with `python3 run.py` and keep that process open. All clicks below are local. The source links open separately and require a connection.

| Film | Operator | What to point out |
| --- | --- | --- |
| 0:00 | Open **Ocean Drake · 13:17**, then select 12:57 and 13:07. | Two identical labels in the observer feed. We cannot infer team vision. Quid is at mid and then at the pit. |
| 0:21 | **Back to draft**. Try **Wukong**, then **Find the forcing ban**. | The real record stops after turn 14. Nine finishes fit the proposed jobs. Annie removes four, Wukong fourth removes two. Three have only one tagged exit. |
| 0:57 | **Try more Cloud9 champions**. | The pool grows from 77 to 151 pairs. Liquid can still get through every final ban. |
| 1:05 | **Let TF clear, then rotate**. Try **Test Wukong fourth**. | One ban covers in the timing model. Show why Gragas changes two starts to three. Each surviving finish needs Xin Zhao. |
| 1:29 | **Can their top force a fight?** Toggle Ambessa and then Jax. | Granting Ambessa the engage leaves exactly one finish. Granting Jax the engage destroys it. |
| 1:44 | Turn Jax off. Take Ambessa with Xin. **See the actual river setup**. | The new line is hypothetical. Liquid actually played Naafiri. No earlier Cloud9 game in the sample had both proposed closers. |
| 2:00 | **Test the peel call**. Choose **Jungle**, then **Xin challenges Wukong**. | Both jobs change with the entrance. One lost knockback can make even a perfectly informed call fail. |
| 2:22 | **Split the angles** → **Rehearse this call**. | Announce one entrance. Change who clears. Get the last player to a safe post before contact. |
| 2:30 | **Run a blind test**. | Keep TF on clear. Conceal each fresh draw from players. Test whether Destiny helps them distinguish a real attack from a clone. There are no pre-filled reps. |
| 2:38 | **Check all 43 openings**, close, then **Wave pair**. | Fifteen have both lineups in the baseline. We picked the only timing reversal after seeing it. Tomorrow's decision is whether to spend 30 minutes testing that dependency. |

The [draft search](WAVE.md) and [film log](CONTACT.md) document the claims and their limits. At a live demo let the judge play Liquid. If they choose Annie first, ask them to break the repair instead. If they think Jax can force the fight, accept the failure and show the exact counterpick. A loss in the model is a useful coaching decision.

## Rebuild the video locally

This is an optional production workflow. The product itself has no media-tool dependencies. The recording used Python 3.13, Playwright 1.57.0 with its Chromium, Node 24.4, kokoro-js 1.2.1 and FFmpeg 8.1 with libx264 and ffprobe. Use a temporary workspace for speech libraries, the model and WAV files. Installation and initial model loading need a connection. No app data is sent for narration. Only the public script is synthesized, on CPU.

```sh
here="$PWD"
work="$(mktemp -d)"
python3.13 -m venv "$work/env"
"$work/env/bin/python" -m pip install playwright==1.57.0
"$work/env/bin/python" -m playwright install chromium
cp tools/narrate.mjs "$work/"
(cd "$work" && npm install --no-fund --no-audit kokoro-js@1.2.1 && \
  node narrate.mjs "$here/tools/demo.json" "$work/cues")
"$work/env/bin/python" tools/record_demo.py "$work/cues" --check
"$work/env/bin/python" tools/record_demo.py "$work/cues"
```

The final command writes `artifacts/metis-walkthrough.mp4` and `artifacts/metis-walkthrough.srt`. Supply another folder with `--work` to retain intermediate shots. An existing set of mono or stereo WAV files named `01.wav` through `24.wav` works with the same script. Timing comes from the recordings. A production run aborts at 179 seconds or longer.

[The recorder](../tools/record_demo.py) starts a disposable loopback server and clicks real controls. It steps native browser animations at 25 frames per second, edits out loading time and holds real frames for narration. Editorial additions are a click halo, the chapter and caption strip, and the voice track. No application response is replaced. [The voice script](../tools/narrate.mjs) uses [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) via [the ONNX Community release](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX) with `af_heart` and 8-bit CPU weights. Model files are separate and subject to their own licenses. Exact speech timing may vary with model and runtime versions.

## Credits for the video description

MĒTIS is a private coaching research project. This demonstration uses synthetic narration and original broadcast notes based on [LoL Esports Latinoamérica](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=1188s), cross-checked with [Games of Legends](https://gol.gg/game/stats/79297/page-timeline/). Draft data is adapted from [LoL-Draft and Leaguepedia](https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08) and [ChainCC](https://chaincc.lol/). Terrain is adapted from the public navigation data of [Gao, Liu, Yang and Li](https://github.com/ZhengGao-30/lol-setups/tree/b782a79e2f34342c0f1722f6bb7990790201aa69/data). The [data notices](../metis/open/NOTICE.md) and [art credits](ART.md) identify modifications, licenses and original authors. Champion images come from Riot Data Dragon.

MĒTIS is not endorsed by Riot Games and does not reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
