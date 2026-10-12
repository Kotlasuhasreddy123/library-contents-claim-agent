# ShelfLedger online video development test

**October 12, 2026.** This is an independent stress test of the website's saved-frame analysis and packet export. It is not the physical, continuous, measured sweep required by the take-home brief. I sampled fixed times before running the model and kept failed frames in the results.

| Clip | Source and scene | Retained file SHA-256 |
|---|---|---|
| Close shelf | [Pexels books in bookshelves](https://www.pexels.com/video/books-in-the-bookshelves-8499706/); crowded spines and angled camera | `021aaf1433fb9492330c0aeb48fbf874b3db8313e6fc862cd777b06ba7af7ffb` |
| Wide aisle | [Pexels inside a library](https://www.pexels.com/video/video-of-the-inside-of-a-library-4243590/); several shelves, many books at a distance | `e84b4b155b7bd199fbd1835492a8453eea18cc009d779c6cc1c8518d6074d283` |

Both clips were downloaded from the official Pexels pages for development testing. The fixed sample seconds were 1, 3, and 8 in each clip. The replay opened the same sweep WebSocket used by the browser, sent those JPEGs, asked the app to inspect, finished the sweep, and downloaded the JSON and HTML evidence ZIP. It did not exercise live microphone audio, continuous phone motion, tape calibration, or a human ground-truth inventory.

## Results with the original free-tier vision setting

| Run | Frame processing | Packet result | Interpretation |
|---|---|---|---|
| Close shelf, first run | 0 of 3 vision frames; all `ServerError` | 0 books; 3 frames retained | Google returned HTTP 503 high demand for the structured image requests. Zero is a failed analysis, not a true empty shelf. |
| Close shelf, repeat | 1 of 3 vision frames; two `ServerError` | 11 book records, 1 identified title, 10 unidentified | The one identified title, *In Search of Sisterhood*, is visibly printed on the sampled shelf. Most books remained unverified. |
| Close shelf, same model with one retry for 503/504 | 1 of 3 vision frames; one `ServerError`, one timeout | 11 book records, 1 identified title, 10 unidentified | The retry did not improve this run and increased elapsed time to 140.6 seconds. |
| Wide aisle | 2 of 3 vision frames; one `ServerError` | 6 book records, 2 identified titles, 4 unidentified | *Panini Press Cookbook* and *The Essential Air Fryer Cookbook* are visibly printed in the later frame. This captures only a small foreground part of the many visible shelves. |

An isolated simple image request with the same API key succeeded. A structured vision request returned Google HTTP 503 with the message that the model was experiencing high demand. This supports a temporary provider availability problem, but the repeated failures remain part of the measured result. The wide run also logged separate crop-transcription timeouts. The app kept those candidate titles unidentified instead of asserting them.

No count accuracy, title recall, confident-wrong rate, spine measurement error, pricing accuracy, non-book recognition score, room geometry error, or cost per real sweep can be calculated from these stock clips. There is no independent physical count, tape measurement, inventory of non-book objects, or matching one-take voice demonstration. The wide run's two replacement offers are parser outputs, not validated price accuracy against a human truth set.

The app was changed to retry once after HTTP 503 or 504 on image requests. HTTP 429 quota errors still fail immediately. This is a bounded availability measure, not a recognition improvement; it did not rescue the third close-shelf run.

## New free-tier model replay

Google lists `gemini-3.5-flash-lite` as a [multimodal model with structured outputs](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) and [free-tier input and output pricing](https://ai.google.dev/gemini-api/docs/pricing). With this model and the same fixed sampled seconds, the complete app produced:

| Run | Frame processing | Packet result | Observed limitation |
|---|---|---|---|
| Close shelf | 3 of 3 vision frames processed; 41.7 seconds to the downloaded packet | 16 book records; 4 titled, 12 unidentified | The four saved labels include *Fixing My Gaze*, *The Life and Adventures of James P. Beckwourth*, *Rising Strong*, and *From Brotherhood to Manhood*. They are crop or OCR supported in the packet, but there is no full manual truth set for recall or wrong-title rate. |
| Wide aisle | 3 of 3 vision frames processed; 21.2 seconds to the downloaded packet | 21 book records; 1 titled, 20 unidentified | Many shelves and books are visible outside the small processed foreground. The saved label *Bread Machine* may be incomplete as a book title; it needs a human check. |

The newer setting removed provider errors in these six requests and increased detected records, but identification in the wide aisle remains poor. This is a small diagnostic sample, not proof that the newer model is more accurate on unseen rooms or that provider errors are gone. The model did not receive ground truth, and the comparison was not a controlled accuracy benchmark.

## Why this matters for the assignment

The test confirms that a packet can preserve frames and report failures without fabricating evidence. It also shows that crowded rows and provider outages prevent credible accuracy claims. A final submission still needs Suhas's own real room with at least 60 books on two units and eight non-book items, an unedited live-agent video, independent ground truth and tape measurements, the exact run's packet and frames, and the measured results and failure log. These stock clips should be labelled development diagnostics in any founder discussion.
