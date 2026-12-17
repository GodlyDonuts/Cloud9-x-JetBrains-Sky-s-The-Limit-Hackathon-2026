# Category 2 release checklist

This is a private development build. Nothing has been submitted or published. The owner deferred JetBrains work. No JetBrains usage or bonus eligibility is claimed.

## Calendar and eligibility

- [Official schedule](https://cloud9.devpost.com/details/dates) checked December 17, 2026. The entry closes **January 12, 2027 at 2 p.m. Eastern**. Free, unrestricted testing must continue through the end of judging, listed as **February 3 at 6 p.m. Eastern**. Recheck at release.
- [Category 2 brief](https://cloud9.devpost.com/details/submission-specifics). The product must support useful Cloud9 League of Legends draft preparation. GRID is optional. This build uses historical public records and a separately testable local adapter.
- [Rules, sections 4 and 6](https://cloud9.devpost.com/rules). Reasonable use of qualifying JetBrains technology is a first-stage requirement and affects technological implementation. The second stage gives equal weight to implementation, design, potential impact, idea and presentation. Judges may rely solely on the submitted materials. [Competition review](LANDSCAPE.md)

## Internal candidate

- [x] Implement a complete case and let the coach invalidate the proposed repair. Include the observed result, a narrower alternative, a falsifiable rehearsal and a record of negative studies.
- [x] Provide a credential-free offline launcher, reproducible judge ZIP, per-file SHA-256 hashes, test suite, open-data attributions and a separate GRID evaluation path.
- [x] Prepare [the demonstration](DEMO.md) in English with captions, real app interactions and a narration script. Keep the raw export private pending review.
- [ ] Before a release, rerun the checks below from the exact intended commit, inspect the unpacked manifest, play the final video through and verify the judge's access while signed out.

## Before submission

1. Use an [eligible tool](https://cloud9.devpost.com/resources) on substantive development during the competition window. A useful outstanding task would be to profile and improve the slowest draft audit or use debugger and test tools to investigate a genuine edge case. Keep the issue, version, diff, before and after results and screenshots free of local paths, secrets and private data. Describe the work accurately in the submission. Only enter the optional workflow story with a direct link to a truthful write-up or video. No retrospective attribution for work done in other tools.
2. Confirm participant eligibility and rights. Check [Riot product registration and audit](https://developer.riotgames.com/policies/general), [League-specific policy](https://developer.riotgames.com/docs/lol), all [data and asset notices](../metis/open/NOTICE.md), [font licenses](ART.md), and permission for video inclusions. Preserve third-party licenses and credit lines on all distributions. Confirm the planned competition and any later commercial use fit the applicable terms.
3. Rotate the previously tracked developer credential. Keep private configuration, GRID material and local exports out of all branches and packages. Removing a file from tracking does not remove old commits. Start any approved public release from a reviewed clean snapshot, without this private history. Do not publish the working repository as-is.
4. Obtain owner approval for an open-source license on the original code. Add a detectable root license and explicitly preserve the separate rights in data, assets and fonts. With release approval, provide all source, assets and instructions in a public GitHub, GitLab or Bitbucket repository. Test a fresh checkout.
5. With owner approval, make the video public on YouTube. Provide the public repository, a working demo link for a website or a freely accessible test build with launch instructions for this local application, a feature description including actual tool use, the methodology and the video URL. Supply the optional story URL if entering. Verify access and obtain authorization before submission.

## Rebuild and check

The application only needs Python 3.10+. Use a clean checkout. The packaging script reads **committed HEAD** and writes a separate ZIP. Two packs of the same commit under the same Python and zlib versions should match byte for byte. The allowlist omits version control, ignored files and local evidence inputs. Inspect the finished package before distributing it.

```sh
python3 -m unittest discover -s tests -q
python3 -m metis
python3 -m metis.audit --timing 3
python3 tools/package.py artifacts/metis-lab.zip
python3 tools/package.py artifacts/repeat.zip
cmp artifacts/metis-lab.zip artifacts/repeat.zip
unpack="$(mktemp -d)"
python3 -m zipfile -e artifacts/metis-lab.zip "$unpack"
cd "$unpack/metis-lab"
shasum -a 256 -c SHA256SUMS
python3 -m unittest discover -s tests -q
python3 run.py
```

On a separate development machine install the optional browser test dependency. The tests launch a temporary local server and check that the app itself made no external requests. The PDF test uses Chromium.

```sh
python3 -m pip install playwright==1.57.0
python3 -m playwright install chromium webkit
python3 tools/browser_test.py --screenshots artifacts/chromium
python3 tools/browser_test.py --webkit --screenshots artifacts/webkit
python3 tools/coach_pdf.py tmp/pdfs/examples --scenario all
```

## Methodology for the entry

MĒTIS reconstructs a public Fearless draft using earlier complete series, roster-specific role evidence and the exact lockouts. It searches the remaining bans and picks under both teams' constraints. The user can take the opposing seat, deny a champion and change how much defensive coverage a spell provides. A second implementation checks the uncovered fourth picks. The tool links an unobserved assumption to an observed film cue and a concrete scrim. Its certificates concern the modeled draft space. Player execution and the value of the objective trade require a team test. See [WAVE](WAVE.md), [CONTACT](CONTACT.md) and the [research log](RESEARCH.md).
