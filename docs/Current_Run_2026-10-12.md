# ShelfLedger recorded run: 12 October 2026

This is a development run, not a passing full-room evaluation. Its exact evidence is `sweep-99fcb35c22ec4da8a70ba21ace31b31e.zip`; the separate screen recording is `20261012-2057-47.6368938.mp4` (3 minutes 44 seconds, under the six-minute video cap). The recording includes the live interface and the downloaded packet. An early camera view includes a person; this should be avoided in a new recording under the brief's privacy instruction.

| Measure | Saved result | Meaning |
| --- | ---: | --- |
| Recorded sweep duration | 142.38 s | Meets the target of under 3 minutes for this partial sweep. |
| Saved camera frames | 137 | Images and timestamps are in the evidence ZIP. |
| Active book entries | 42 | System entries, not an independent count of physical books. |
| Camera-verified titles | 20 | The local OCR accepted these titles from saved pixels. This is not measured title accuracy. |
| Claimant-supplied titles | 1 | A spoken/manual title, not camera verification. |
| Unidentified book entries | 21 | Need manual review. |
| Non-book entries | 0 | Required eight-item coverage was not attempted. |
| Replacement prices | 3 books, $23.57 total | This is a partial subtotal; 39 entries have no accepted replacement price. |
| Used prices | 0 books | No used-price accuracy result. |
| Room, shelf, spine dimensions | unavailable | No scale references or independent tape measurements. |
| Packet processing after sweep | 4.687 s | Fast packet assembly does not establish complete coverage. |

The first saved frame showed a person and no useful shelf row. Frame `f000014.jpg` contains a blurred, partly cropped row; image analysis returned book proposals but no verified titles. A later, clearer view (`f000026.jpg`) yielded verified titles, while the packet flagged alignment with the earlier view for review. This supports motion blur, small/cropped spine text and tracking uncertainty as causes of the early misses. It does not prove every later title or the count is correct.

The recording's question “Did you complete this?” caused the live model to end the sweep. The code now requires a separate explicit confirmation before any model-requested finish; it also exposes `scan_status` to answer frame-status and capture-issue questions from saved evidence. Local regression tests cover the question, confirmation and cancellation. This fix has not yet been retested in a new unedited live recording.

No independent book list, object list or tape measurements was collected for this run. Therefore book-count error, title accuracy, dimension error, price error and floor/wall-area error are **not scored**. A fresh, permitted room with 60 or more books on two shelving units and eight non-book objects is still necessary to test the assignment's pass bars.
