# MĒTIS

**What have they never had to defend against?**

Cloud9 × JetBrains · Sky’s The Limit 2026 · League of Legends

MĒTIS asks whether Cloud9 can show one opening, invite a commitment, then choose between two genuinely different ways to play. The coach should be able to see what breaks the plan and which scrim would teach the team the most.

## Run the first experiment

With Python 3.10+ from the repository root, run

```sh
python3 -m unittest discover -s tests -v
python3 -m metis
```

This small **synthetic** example compares a commitment made in advance with a plan chosen after seeing the opponent’s reply. The scores are invented utility units. It assumes both continuations remain legal unless marked unavailable. It contains no game data, learned estimates or win predictions.

[Product and research brief](docs/BRIEF.md) · [Agent instructions](AGENTS.md) · [Submission checklist](docs/SUBMISSION.md)

## Local data

The example runs offline with no credentials. For research, read the [official starter license](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE) first. Keep the starter checkout **outside** this repository. Set `GRID_ROOT` to its absolute path for future ingestion. Leave Riot credentials unset unless an integration needs them. See [.env.example](.env.example).

Keep feeds, indexes, extracted records, local caches and secrets out of Git. Use original synthetic examples in public builds. Match data is provided by GRID. This project is not endorsed by Riot Games.
