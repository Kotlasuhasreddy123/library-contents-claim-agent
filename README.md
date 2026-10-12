# ShelfLedger - Library contents claim agent

This prototype inventories a library during a continuous browser camera sweep, keeps the live voice agent separate from frame analysis, and builds a JSON packet and an HTML report from saved evidence. Recognition proposes observations. Code handles tracking, metric geometry, sourced offers, exclusions, review flags and arithmetic.

**Real-room failure update:** The first iPhone screenshots show wrong titles, an inflated count and a frame-processing error. This run did not pass. New safeguards add separate crop transcription before accepting a title, reject malformed geometry per detection and bound repeat additions in already-covered row space. These safeguards need a fresh full-room evaluation; they do not establish accuracy. The screenshot crops are development fixtures, not test results.

**Library video test:** Eight fixed samples from IMG_9263.mov were retained. The original pass returned no detection data; the revised bounding-box pass returned data on four frames. A smaller verifier accepted seven visibly supported titles in the first frame using retained proposals. Four detection failures and the remaining verification failures are included. This is not a passing room evaluation. See [video results](docs/Video_Test_Results.md) and [bookstore checklist](docs/Bookstore_Test_Checklist.md).

**Current status:** The single-book repair passed the browser workflow and the offline regression checks. A first hosted replay after deployment failed on cold OCR initialization; that failure is preserved. The revised deployment preloads OCR, and its first screenshot replay saved *The New Empire of AI* as camera verified in 8.219 seconds, with the title retained in the ZIP. A separate hosted typed-command check saved the supplied title and author in 1.172 seconds and marked them claimant supplied. A local synthetic-voice check confirmed the brief scan response. Two independently sourced stock clips were replayed through the full app; the first model had repeated provider 503 failures, while the newer free-tier model processed all sampled frames but left many titles unidentified. These are development diagnostics, not a physical iPhone test or a passing full-room evaluation. See [the online video report](docs/Online_Video_Test_Report.md), [the repair report](docs/Single_Book_Fix_Report.md), and the historical [video results](docs/Video_Test_Results.md).

**October 12 deployment interruption:** Render reported that the free web-service instance exceeded its memory limit and restarted during a recording. The cause has not been established from the notification alone, and the interrupted recording is not a valid demo. Evidence ZIP downloads now use a temporary on-disk archive instead of holding the entire ZIP in RAM, removing one avoidable peak. This change has a targeted archive regression test but has not been shown to prevent the Render restart. The app can also run on a laptop at localhost with the same Gemini API key, without a Render dependency.

**October 12 laptop recording:** A roughly two-minute local library clip saved seven book records, all unidentified, while clearly readable spines appeared on screen. Crop verification sometimes failed, and later overlapping views could not be aligned with the first partial row view; the packet retained those failures. A concurrent save also hit a Windows access-denied error in a OneDrive-synced `data` directory. The local launcher now sets `DATA_DIR` to a nonsynced Documents folder, saves use distinct temporary filenames and a lock, and the inventory offers a one-click way to choose the exact book for a claimant-supplied title. These changes improve persistence and correction usability; they do not establish recognition accuracy or satisfy the required physical-room benchmark.

**Latest recorded run:** The [12 October 5:59.67 demo](https://drive.google.com/file/d/17cXo5DTvlMiBmvYzmnN5Wc89KBZOI_7A/view) and [exact-run packet, report and 316 frames](https://drive.google.com/file/d/1ZW5mluQ1X7_ENyBa47_X_k2Mh3oBUrWZ/view) show a live shelf sweep, inventory updates, a frame-completion question that leaves capture running, explicit whole-sweep finish confirmation and a downloadable packet. The system saved 74 book entries: 31 camera-supported titles, 3 claimant-supplied titles and 40 unidentified entries. These are system counts, not independently measured accuracy. The recording covers one shelving unit, not the required two, and has no non-book inventory or room measurements; it also faces the operator for part of the take. Ground truth is absent, so no pass bar is claimed. See [current-run results](docs/Current_Run_2026-10-12.md), [failure log](docs/Failure_Log_Current_Run.md) and [submission guide](docs/Submit_Now_and_Demo.md).

**October 12 recognition replay:** The tracker can now align overlapping shelves by two unique visible spine titles, replace superseded blurry proposals, and retain a distinct title-rich section with a count-review warning. Replaying four saved observation files produced 39 active book proposals and 25 separately checked title reads, compared with seven active unidentified books in the original packet. This is pipeline recovery and title coverage, not a measured 99% accuracy result or a completed room assessment. See [recognition replay](docs/Recognition_Replay_2026-10-12.md).

## Setup in under 15 minutes

Requires Python 3.12, Chrome or Edge on a laptop, or Safari on an iPhone, with microphone and camera access, and a free-tier Google AI Studio key. The model defaults were checked against Google's current documentation on October 11, 2026. Free-tier quotas and model access depend on your project. Do not enable billing for this student build. This app cannot inspect your project's billing settings and does not automatically switch providers or models.

Windows PowerShell, from this repository:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env locally and set GOOGLE_API_KEY. Keep the key out of chat and Git.
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 4178
```

macOS or Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 4178
```

Open http://127.0.0.1:4178. The health label distinguishes a configured key from a missing key; it does not establish valid model access. A failed provider connection shows an error rather than a simulated conversation.

Sources: [Google AI Studio key setup](https://aistudio.google.com/apikey), [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), [Live API capabilities](https://ai.google.dev/gemini-api/docs/live-api/capabilities), [structured outputs](https://ai.google.dev/gemini-api/docs/structured-output).

## Capture and calibration

1. Obtain permission for one enclosed room with at least 60 books on two shelving units and at least eight non-book items. Collect independent ground truth before adjusting prompts or thresholds. Keep people and personal documents out of view.
2. Use a flat rectangle with dimensions you know or measure before the sweep. A measured shelf opening can establish spine-plane scale. A plain sheet or cardboard rectangle also works. No printer is required. Its corners and the measured surface must be in the same plane. US Letter paper is nominally 21.59 by 27.94 cm; verify the physical reference, orientation and camera framing.
3. Start voice and camera. Show a complete row first, then move closer during the same pass. Use a stable unit/row label; recapturing the same row must reuse the label. The agent can set labels by voice, or you can set them in the interface.
4. Open the measurement control while the sweep continues. Select a saved frame and mark the reference's top left, top right, bottom right and bottom left. Enter its width, height and description. Repeat for independently measured planes during the same continuous capture. Calibration clicks are evidence annotations, not additional photographs.
5. For floor area, the app needs a floor reference and a frame with an unambiguous full floor boundary. For ceiling height, it needs a wall reference and visible floor and ceiling junctions on that wall. Missing or unstable geometry stays null. Nonrectangular rooms use polygon area and perimeter; a single scalar length and width stay unknown.
6. For an object's front dimensions, use an item-plane reference and its inventory ID. Depth remains unknown. This does not recover hidden dimensions.
7. Finish sweep. Source work starts during capture and has a bounded finalization budget. Download the ZIP, which includes `claim_packet.json`, `report.html`, saved JPEGs, raw observations, calibrations, transcript and fetched price snapshots. Evidence links in the extracted report are relative, so retain the directory structure.

Local mode uses the laptop camera at localhost. Hosted mode accepts the configured HTTPS origin and requires a private app access code before API calls or WebSocket connections. A phone can use the deployed HTTPS address; its localhost address cannot reach your laptop. Safari audio is resumed directly from the start tap. These paths passed simulated tests; physical iPhone camera and audio still need a real test. See [phone testing and recording](docs/Phone_Testing_and_Recording.md).

## Free hosted deployment

The repository includes `render.yaml` for a free Render Python web service, with one worker for live in-memory sessions. GitHub stores the source; GitHub Pages alone cannot run the Python or live WebSocket server. Open the Render Blueprint flow, connect this private repository, and keep the free instance setting. Set `GOOGLE_API_KEY` only in the host's secret environment settings. Render generates `APP_ACCESS_CODE`; use that separate code to unlock the browser app. Never commit actual credentials. Render's own HTTPS URL is automatically used for host and origin checks; other hosts must set `APP_PUBLIC_URL` explicitly.

Free Render storage is ephemeral. Download every packet and its evidence immediately; a restart, redeploy or idle shutdown can erase runtime captures. This is a testing deployment, not persistent claim storage. Open the service before recording to allow any idle startup delay. Physical phone testing, hosted model requests and real-room accuracy must be verified separately. [Deployment and recording instructions](docs/Phone_Testing_and_Recording.md).

## Guided website

The interface follows Prepare, Scan and Review. Preparation shows one start action and the country setting. The scan keeps the camera, guidance and inventory together, with shelf and row selectors, a next-row control and a timer. Reference calibration and typed corrections expand when needed. Review puts packet downloads first and opens unresolved items. Camera and microphone tracks stop when the sweep finishes; the audio output remains available for the final spoken summary.

Desktop and narrow layouts were checked in the browser. An offline frontend check uses simulated media and server responses to verify stage changes, navigation, calibration, corrections, source links, safe title rendering, summary playback, media cleanup and permission recovery. This is functional verification, not a measured room capture. Optional frontend checks require Node.js and only test dependencies:

```text
npm install --prefix tests/frontend --ignore-scripts
npm --prefix tests/frontend test
```

## Image capture improvements

Camera JPEGs retain up to 1920 pixels across at quality 0.92 when the camera supplies that resolution. Structured vision explicitly requests high media resolution. A synthetic three-spine request confirmed that Google accepts the setting and returns the expected schema; it is not a real-room benchmark.

`claim/image_quality.py` computes Laplacian sharpness at a common preview scale and dark/bright fractions. These uncalibrated heuristics give advisory on-screen guidance, retained with saved-frame evidence; they never discard images or certify readable text. The `Inspect this view now` button requests analysis of the latest saved frame without waiting for the automatic interval. It obeys the same per-sweep call limit and avoids requests while work is running.

No model weights were trained or fine-tuned, and no online image dataset was downloaded. The hosted model is pretrained. Improvements must be measured against frozen real-room ground truth before claiming better accuracy. [Google currently does not offer fine-tuning through Gemini API or AI Studio](https://ai.google.dev/gemini-api/docs/model-tuning). For this assignment, a million-image collection would not replace the required capture, sources or calibration.

## Stages and evidence

| Module | Responsibility |
|---|---|
| `server.py` | Live WebSocket, bounded tasks, corrections, saved frames and downloads |
| `claim/vision.py` | Structured visible text, polygons, categories and capture issues |
| `claim/measurement.py` | Known rectangle homography, frame alignment, dimensions and polygon geometry |
| `claim/pricing.py` | Free public link discovery, fetched structured offers and source snapshots |
| `claim/domain.py` | Output fields, unknown values, review queue and deterministic totals |
| `claim/report.py` | Human-readable report generated from the packet |
| `scripts/evaluate.py` | Offline comparison with independent ground truth |

Every frame reference opens a saved JPEG. Saved frame manifests include timestamps and SHA-256 hashes. Prices require matching fetched Product/Book structured data, selected currency, in-stock availability and explicit new/used condition. A price mentioned in text alone is not accepted. Source HTML and retrieval metadata are saved. Retailer mappings are market configuration, not fixed catalogues or price lists. Price lookup failure is recorded without filling a number.

The price parser deliberately supports a small auditable source surface. One real retailer page was successfully parsed during a public-source smoke test. Public search also returned human challenges during testing, which the app does not bypass. When public search finds no URLs, the app can use a separate Gemini Live session with Google's built-in search to discover original retailer URLs. Prices still must be verified on fetched pages. This cloud search fallback has not yet been exercised. It is bounded by `MAX_GROUNDING_CALLS`. Dynamic pages, bot protections, absent structured data, unavailable used-condition offers and search throttling will lower price coverage. Missing local book prices can fall back to a verified US or UK quote, explicitly converted using a dated ECB reference rate from [Frankfurter](https://frankfurter.dev/). Original amount, currency, country and FX evidence are retained. This is a foreign-market proxy and does not establish local stock or delivery. Ten-book second-country checking exists, but the required proof is incomplete if either price for any of those ten remains unknown.

Spine identity requires agreeing readable text from the initial view and a separate crop request, plus the configured confidence threshold. Confidence is not calibrated. That confidence is not calibrated probability. Conflicting identities abstain. Repeated copies at separate positions are retained. Overlapping views are registered to a stable row anchor with ORB features and RANSAC; unregistered observations are held for review instead of inflating counts. This conservative choice can miss books. Parallel shelves, parallax, weak texture and extreme camera motion are known risks.

Art defaults to appraisal. An explicit claimant statement can establish that it is a print. Rare, signed and claimant-reported first-edition books remain appraisal cases. The default appraisal threshold is 300 in the selected currency and is configurable in `.env`. Prices above it trigger appraisal. A spoken title is recorded as a claimant statement and does not silently become spine evidence.

## Tests and measured results

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Eighty-one offline regression tests passed, including hosted access and transient provider retry checks. They exercise synthetic geometry, duplicate and conflicting observations, ownership exclusion, price rejection, currency conversion and arithmetic. They are not evidence of any assignment accuracy bar. Test fixtures never populate the live inventory.

Collect the required data in `Ground_Truth_and_Results.xlsx`. Copy the supplied JSON record formats into `ground_truth.json` when using the evaluator. Map physical shelf positions to system IDs after capture. Never pass ground truth into the live model, price pipeline or measurement functions.

```powershell
.\.venv\Scripts\python.exe scripts/evaluate.py data\SWEEP_ID\claim_packet.json ground_truth.json
```

The evaluator reports both errors and unknowns. Its conservative sample interpretation requires both dimensions on all twenty sampled spines within 15%, and all fifteen comparable prices within 25%. Report per-line errors as well as mean, median and coverage. Title recall uses all human-legible spines. Confident-wrong rate uses confidently identified mapped predictions; unmatched confident predictions prevent a pass. Spell out this denominator in the final results. A second untouched shelf is useful as a generalization test and must remain separate from the measured room's results.

## Reference app

The [Insurance Claim Live Agent Team](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/main/voice_ai_agents/insurance_claim_live_agent_team) was downloaded and inspected before this implementation. Its local server and interface ran successfully, its health endpoint returned 200, and its deterministic initial workflow executed. No API key was configured, so its live cloud conversation was not exercised. Complete that reference live check when the key is available and record the result here.

Kept conceptually: live PCM audio and JPEG streaming, interruption handling, separate background work, structured state shown during conversation and saved evidence. Changed: inventory-specific detection, row tracking, calibrated dimensions, structured source validation, deterministic totals and the assignment packet contract. Omitted: policy lookup, coverage decisions, avatars, generated incident sketches and the general FNOL graph. This is an independent implementation rather than a prompt-only reference fork.

## Time, cost and submission

Raw model usage and per-stage durations are saved in the packet. API cost remains null until account billing/free-tier status is verified; do not report zero solely because development used offline tests. If the measured run uses a confirmed free-tier project, record that fact and its actual charge, along with quotas and any 429 failures. The final stage log records seconds from sweep end to packet. Timeouts preserve unknowns; a fast incomplete packet does not establish coverage.

The six submission deliverables are: private GitHub repository shared with the hiring team, one unedited demo of at most six minutes, the demo's packet/report and frames, ground truth/results workbook, one-page architecture note, and one-page failure log with the three worst measured errors, a measured fix for at least one, cost and stage latency. The supplied architecture note describes implemented behavior. The failure log has empty measured-run fields until real evidence exists.

Run the demonstration in one take with agent audio audible and the live inventory visible. Budget roughly two minutes for the sweep and up to four minutes for completion, since the six-minute video limit is stricter than combining a three-minute sweep with a five-minute packet allowance. Do not stitch footage. Save the packet produced by that exact video.

Two more weeks would target a reliable multi-view reconstruction for room boundaries, validated spine segmentation and OCR on held-out shelves, additional permitted retailer adapters with condition/edition matching, and camera support across devices. Prioritize fixes based on observed errors, not speculative feature work.

## Recognition safeguard update

A detected title is accepted only when a second request, given numbered rotated spine crops without candidate titles, transcribes the same complete title at sufficient confidence. Both requests use the same pretrained model, so their errors may correlate. Unknowns remain blank and are excluded from priced book totals. Crop verification counts toward MAX_VISION_CALLS; up to twenty candidates are checked per view. Keep rows steady and use closer overlapping views for crowded rows.

Malformed detection polygons are discarded individually. Existing row space cannot accumulate more books than supported by a single analyzed view; uncertain repeat boxes are retained in raw observations and flagged instead of increasing the count. This may miss books after a poor initial row view. It is a conservative safeguard, not a solved tracking algorithm.

## Replay a video for diagnosis

Run `python scripts/replay_video.py path/to/video.mov --output diagnostic-output --interval 12`. The schedule is fixed before inference, failures are retained, and requests obey the configured budget. This tests frame detection and title verification only. It does not establish unique room counts, measurements, prices or live interaction. Do not substitute a replay for the unedited live demonstration.

The configured vision model is `gemini-3.5-flash-lite`, listed on Google's free API tier. It processed all six sampled frames across two public stock clips in the final local test; title coverage remained low in the wide aisle. One retry is allowed after a provider 503/504, while a 429 quota failure remains visible immediately. The shelf stage uses a smaller image and the documented `[ymin, xmin, ymax, xmax]` coordinate order. Originals are retained. A plain detection box is not a calibrated spine quadrilateral. Missing fields and quota failures remain visible rather than creating plausible values. Crop batches add to the per-sweep request count; a busy free service may prevent completion.
