# Library-video diagnostic results

**The system is not ready to claim a passing full-room demonstration.** This video test found real failures, and the fixes below do not establish the assignment's accuracy bars.

## Input and method

IMG_9263.mov is approximately 85.85 seconds, decoded at 1080 × 1920. Eight frames were selected at a fixed schedule: 0, 12, 24, 36, 48, 60, 72 and 84 seconds. This matches the configured analysis interval. Blurred and failed views remain in the results. Recognition focuses on the primary foreground shelf row; adjacent/background rows are not part of each frame's test.

This is a development test. The video was used to investigate and change the pipeline. It is not an unseen-room evaluation. The assistant's draft visual reference contains uncertain labels and format mistakes and is **not scored as human ground truth**. Close inspection showed that some plastic-covered books looked like media cases; format must come from actual evidence.

## Observed results

- The original full-frame Flash-Lite run returned detection data on **0 of 8** frames: seven read timeouts and one server timeout.
- The revised bounding-box pass on the confirmed free Gemini 3.1 Flash-Lite model returned detection data on **4 of 8** frames. Four initial detection failures remain failures.
- The later, smaller crop reader accepted **7 book-title observations**, all in the first frame. The previous verifier accepted none. This comparison reused the same received initial proposals to isolate verification; it is **not a fresh end-to-end replay**.
- A visual spot check supports these seven accepted titles in the saved first frame. That does not establish precision or recall across the whole room.

| Video time | Detection data obtained | Book observations | Accepted titles |
|---|---|---|---|
| 0 s | Yes | 10 | 7 |
| 12 s | Yes | 12 | 0 |
| 24 s | Yes | 9 | 0 |
| 36 s | No: ServerError | Unknown | 0 |
| 48 s | No: ReadTimeout | Unknown | 0 |
| 60 s | No: ServerError | Unknown | 0 |
| 72 s | Yes | 7 | 0 |
| 84 s | No: ServerError | Unknown | 0 |

The first frame produced ten book-spine detections and three media-case detections. These are model observations for that frame, not a verified unique-book count for the room.

### Supported titles at 0 seconds

- THE COMING COLLAPSE OF CHINA
- CHINA AFTER MAO
- China in Ten Words
- THE SISTER
- THE GREAT LEADER AND THE FIGHTER PILOT
- THE PEKING EXPRESS
- LAST BOAT OUT OF SHANGHAI

## Changes made

The shelf detector now uses Google's documented box_2d order, [ymin, xmin, ymax, xmax], for evidence crops. Perspective-correct quadrilaterals are checked separately; a plain detection box is not accepted as metric spine geometry. Missing confidence and visible-text fields are schema errors rather than silently becoming zero. Placeholder rare reasons such as "none" are cleared. A visible media-format correction removes the earlier book entry from active totals and keeps its audit trail.

Recognition uses a smaller detection image while preserving the original JPEG evidence. Verification processes smaller groups without candidate titles and retains partial results. Request and stage limits are aligned, and busy-service failures are explained in plain language. The configured model is the documented free Gemini 3.1 Flash-Lite; no billing was enabled and no model was trained.

Sixty-four offline regression checks and the simulated browser flow passed. These are software checks, not recognition accuracy.

## Timing and cost

### Fresh hosted check after deployment

The updated hosted app was tested with the video's first recorded frame. Private access worked, the live model returned voice audio, and the evidence ZIP downloaded successfully. **The vision stage timed out after 31.041 seconds and returned zero book observations and zero accepted titles.** The complete diagnostic took 32.828 seconds. This was one recorded frame, not a live room sweep; its packet is labelled as an interrupted diagnostic.

A subsequent shorter-response-format probe also failed with a 503 service error after approximately 1.11 seconds. That unproven format was not deployed. The hosted recognition path remains unreliable. See Hosted_Video_Check.json and Hosted_Video_Diagnostic.zip for the actual hosted result.

The initial bounding-box pipeline responses that returned data took approximately 31–41 seconds per frame, including the earlier verifier. The revised first-frame verification took 24.34 seconds, measured separately using a retained proposal. Several requests returned 503/504 errors or timed out. Gemini 3.6 hit a free-tier 429 limit during development. Detailed timings, actual returned token usage and failures are retained in the JSON files.

No complete claim packet timing, live voice latency, full-sweep cost or confirmed account charge was measured in this offline test. Those fields remain unknown. Google lists the selected model's input/output as free on the free API tier; this is not a substitute for recording account usage for the final sweep.

## What is still unmeasured

Unique book count accuracy, title recall/confident-wrong rate on independently verified human labels, twenty calibrated spine measurements, fifteen sourced local prices, whole-room non-book recall, floor and wall areas, live interruptions, and time to the final packet. The clip does not show a known measurement reference or a complete room boundary. No dimensions or prices have been invented to fill these gaps.

At the bookstore, first test three to five independently counted books. You have permission but no tape measure: borrow one if possible. Otherwise collect count/title and interaction evidence today and keep measurement results blank. See Bookstore_Test_Checklist.md.

Sources: [Google model pricing](https://ai.google.dev/gemini-api/docs/pricing), [Google image coordinates](https://ai.google.dev/gemini-api/docs/image-understanding). Original requirements come from the supplied assignment brief.
