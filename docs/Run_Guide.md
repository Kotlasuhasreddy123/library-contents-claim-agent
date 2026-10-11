# Suhas library claim assignment run guide

The assignment was received about forty minutes before the first clarification on October 10, 2026. Use the timestamp of the original email to set the exact 48-hour deadline. Do not derive it from the time this guide was generated.

## Immediate actions

1. Your saved free-tier Google key passed model access, vision and live connection checks on October 11, 2026. Refresh the app. Keep the key in the local `.env` and out of chat, videos and Git. The step-by-step PDF guide is saved beside the project.
2. Test a few books at home with live voice and camera. Interrupt the agent, correct ownership and verify that inventory entries point to actual saved frames. This is a smoke test, not the required 60-book evaluation.
3. Arrange a permitted enclosed room with books. Prospect Heights Public Library District is at 12 Elm Street; Adult Services can be reached at 847-259-3500 or asdept@phpl.info. Ask staff whether an enclosed room has two shelving units and sixty books, whether a brief voiced recording is permitted, and whether you can take independent measurements. A quiet study room alone does not establish these requirements.

The library lists study rooms as first come, first served. Its meeting rooms have eligibility requirements and a listed fee, so do not reserve or pay for a meeting room simply to attempt this capture. Room contents and permission have not been verified. Sources: [library contact page](https://www.phpl.info/about-us/contact-us) and [room use policy](https://www.phpl.info/services/room-reservations).

## A practical 18 hour work budget

| Work | Hours | Required outcome |
|---|---:|---|
| API and reference live check | 1 | Actual speech, camera connection and an interruption work |
| Arrange room and collect ground truth | 3 | Complete truth labels and required tape samples before tuning |
| First full capture and evaluation | 3 | Frozen packet, exact misses, price-source coverage and latency |
| Fix the largest measured errors | 5 | At least one measured before-and-after improvement |
| Untouched shelf check | 2 | Document generalization and remaining uncertainty |
| Final one-take video and packet | 2 | At most six minutes, audible agent, live inventory and final packet |
| Finish documents and clean repository | 2 | Six deliverables, no secrets, reproducible setup |

Leave time outside this budget for library access, travel and free-tier quota resets. Sleep and the exact email deadline still matter.

## Ground truth to collect

Use the workbook in this folder. Count all books, including horizontal stacks. Record every human-legible spine, its shelf and position, and unreadable spines. Select twenty varied books for hand-measured height and thickness. Select fifteen identified books for hand-checked comparable prices, recording source, date, currency and condition. List every non-book object. Tape-measure room boundaries and ceiling height and document whether gross wall area includes doors and windows. Include shelving coverage separately.

The scale reference is an allowed runtime input. It is separate from ground-truth room measurements and sample spine dimensions. Do not paste tape-measured room length, width or height into the live packet to make the geometry pass. Do not upload the truth sheet to the model during the scored run.

## Final video

Record the screen and audible agent using an existing recording tool. The supplied Loom page is titled Training Claims Models With Reliable Labels and presents your earlier explanation of trustworthy labels. It does not establish an app demonstration. The final video must show the actual app in one continuous take. Keep the sweep near two minutes to leave completion time within the six-minute total. The capture can include a specific shelf or corner recapture during the same pass. Retain the packet and frames from that exact run.

## Review call preparation

Spend the first fifteen minutes explaining the pipeline and why each stage can abstain. Show one successful line and one failed line from frame to identity, metric scale, source price and total. Explain the tradeoff between missing a book after failed alignment and double-counting it. Describe the largest measured error and a specific measured fix. Expect a new room and shelf, where prompt tuning and reference placement may generalize poorly.

Your clinical data and XGBoost experience supports a concise point: reliable evidence and honest evaluation matter. This build uses pretrained models and deterministic source checks; there is no reason to train a claim-value model within this assignment. Keep experience claims limited to what you can discuss concretely.

## Submission readiness

Send the final email only when you can attach or link all six deliverables. The private repository needs the hiring team's GitHub identity for sharing. The demo must be unedited and no longer than six minutes. Ground-truth and failure-log blanks must be replaced by real measured results. Architecture and failure notes should each print to one page. Complete source coverage for the ten-book second-country demonstration or explicitly report where it fails.
