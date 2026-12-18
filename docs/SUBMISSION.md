# Category 2 release checklist

This is a private development build. Nothing has been submitted or published. The owner deferred JetBrains work. No JetBrains usage or bonus eligibility is claimed.

## Calendar and eligibility

- [Official schedule](https://cloud9.devpost.com/details/dates) checked December 18, 2026. The entry closes **January 12, 2027 at 2 p.m. Eastern**. Free, unrestricted testing must continue through the end of judging, listed as **February 3 at 6 p.m. Eastern**. Recheck at release.
- [Category 2 brief](https://cloud9.devpost.com/details/submission-specifics). The product must support useful Cloud9 League of Legends draft preparation. GRID is optional. This build uses historical public records and a separately testable local adapter.
- [Rules, sections 4 and 6](https://cloud9.devpost.com/rules). Reasonable use of qualifying JetBrains technology is a first-stage requirement and affects technological implementation. The second stage gives equal weight to implementation, design, potential impact, idea and presentation. Judges may rely solely on the submitted materials. [Competition review](LANDSCAPE.md)

## Internal candidate

Start with the [project description and methodology](ENTRY.md). The [operator guide](DEMO.md) gives the exact demo sequence. The [analysis](FIFTH.md) records the constraints, alternative assignments, data exclusions and negative evidence.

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

For the six-chapter edition, open `METIS.html` in a current desktop browser. The full application and both packaging commands need Python 3.10+. Use a clean checkout. The packaging script reads **committed HEAD** and writes a separate ZIP. Two packs of the same commit under the same Python and zlib versions should match byte for byte. The allowlist omits version control, ignored files and local evidence inputs. Inspect the finished package before distributing it.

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
python3 -m tools.portable ../METIS.html
python3 -m unittest discover -s tests -q
python3 run.py
```

Build the standalone file from the extracted, checksummed folder. The portable builder uses the files in its own directory tree, including the manifest-listed art, public role facts and matching solver. It works with no version-control history. Keep `METIS.html` and the corresponding source ZIP together when handing off. The page prevents network connections by policy. It contains the field guide, source notices and font licenses. Only reader-initiated links leave the study.

For maintainer verification, use Node 22+ for comparison and Python with Playwright for browser tests. The first verification run samples replies for every published case and Cloud9 third, examines all six policy goals, and tries every legal first Cloud9 ban in the repaired case. The second covers all pairs of published third picks. Both remove the stored comparison after checking it and ask the JavaScript solver to recalculate its guarantees. This tests implementation agreement, not whether the tactical rules hold in play.

```sh
python3 -m tools.verify_fifth --all --client
python3 -m tools.verify_portable ../METIS.html
python3 -m tools.verify_portable ../METIS.html --all
python3 -m pip install playwright==1.57.0
python3 -m playwright install chromium webkit firefox
python3 -m tools.portable_browser ../METIS.html --browser chromium
python3 -m tools.portable_browser ../METIS.html --browser webkit
python3 -m tools.portable_browser ../METIS.html --browser firefox
```

The full laboratory tests launch a temporary local server and check that the app itself made no external requests. The PDF test uses Chromium.

```sh
python3 -m pip install playwright==1.57.0
python3 -m playwright install chromium webkit
python3 tools/browser_test.py --screenshots artifacts/chromium
python3 tools/browser_test.py --webkit --screenshots artifacts/webkit
python3 -m tools.coach_pdf output/pdf/metis-fifth-sheet.pdf --scenario fifth
python3 tools/coach_pdf.py tmp/pdfs/examples --scenario all
```

## Assemble a private judging kit

Rebuild the demo and captions as described in [DEMO.md](DEMO.md). From the original checkout, after reviewing the committed snapshot, use the same Python and zlib versions for both ZIP steps. Copy the verified standalone page back into `artifacts/METIS.html` if it was generated from the extracted source. The stills and sheet use Playwright Chromium. The kit check uses `ffprobe` from FFmpeg. The app itself needs none of these tools.

```sh
python3 -m pip install reportlab==5.1.3 pypdf==7.4.1 fonttools==4.69.1 brotli==1.2.1
python3 -m tools.press
python3 -m tools.evidence_pdf
python3 -m tools.coach_pdf output/pdf/metis-fifth-sheet.pdf --scenario fifth
python3 -m tools.judging_kit
```

The [kit builder](../tools/judging_kit.py) includes a short start guide, the app, film, captions, [evidence brief](../tools/evidence_pdf.py), practice printout, source package, cover images, actual UI stills and SHA-256 digests. It reads an explicit file list. Inspect the extracted result before sharing. This private handoff does not satisfy the public repository, license, tooling or video requirements on its own.

## Methodology for the entry

The [entry draft](ENTRY.md) summarizes the method. The [public data join](FIFTH.md), [live policy](../metis/public/fifth-solver.js) and [independent verifier](../tools/verify_fifth.py) support the featured claim. The [research log](RESEARCH.md) preserves unsuccessful tests and earlier approaches.
