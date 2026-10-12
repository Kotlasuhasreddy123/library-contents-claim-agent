# Single-book persistence and voice repair — October 12, 2026

The user reported that a supplied title disappeared from the inventory while the voice agent said it had saved it. The prior code stored that title in a hidden claimant_title field, had no action for registering a book when detection failed, and started with an instruction-heavy greeting.

## What changed

Spoken and typed titles are now persisted in the visible title field and retained in the JSON packet and report. They are marked **You supplied this** until saved camera pixels verify them. They do not count as automatic identification or contribute an unverified price. Ambiguous rows require selecting the book ID. A direct title-save form provides a reliable action without waiting for the model to choose a tool.

Brief voice mode is the default. The agent can actually apply brief-mode and finish commands. Inventory mutations wait for an explicit saved result before acknowledgement. Tool receipts show the actual stored ID, title and verification status.

A free pretrained RapidOCR reader now runs on the server CPU. Readable text is supplied to the live model, which proposes a tight book crop. OCR reads that crop without receiving its proposed title. Exact readable text must confirm the title before it becomes camera-verified. Covers are valid identity views and never become spine measurements. Gemini's separate image pipeline remains available for other observations; its previous service failures are still part of the record. No weights were trained.

## Measured development checks

| Check | Actual result |
|---|---|
| Camera region from the user's screenshot, with no title supplied in the request | The New Empire of AI saved as a camera-verified book using local OCR |
| Time to saved title in the local end-to-end test | 3.063 seconds |
| Finish to packet in that diagnostic | 8.187 seconds |
| Downloaded JSON and readable report | Both retained the exact title |
| Author from the screenshot | Unknown; low-score OCR was not accepted |
| Computer-spoken registration with a blank camera frame | Title and author saved as claimant-supplied; no visual identification was claimed |
| Computer-spoken “stop explaining and start scanning” after the final prompt change | Agent answered “Scanning is running.” without another setup explanation |
| Automated regression checks | 79 passed; browser workflow checks passed |

The voice test used generated speech through the real Live API, not a physical iPhone microphone. The visual check replayed the screenshot camera region, not a live room sweep. The local test disabled the separate image-request stage to isolate the new Live-plus-OCR route.

## Hosted replay and free-CPU cold start

The first hosted replay after the repair **failed**: the cold OCR model exceeded its eight-second limit, the separate image call returned `ServerError`, and the downloadable packet had zero books. Its measured summary is retained as `Hosted_Single_Book_Cold_Start_Failure.json`; the failed ZIP was overwritten by the next replay. Repeating the identical saved image after the server had warmed saved **The New Empire of AI** as camera verified in **5.406 seconds**. The downloaded JSON and report both contained the title; the author remained unknown. A separate hosted command check, with a blank frame, saved the user's title and author in **1.172 seconds**, marked both claimant supplied, and retained them in the download. The brief-mode response did not repeat onboarding.

The new deployment loads the free OCR model during server startup and extends the camera OCR limit to 30 seconds; an OCR failure can be retried against the same saved frame. Render's startup log confirmed the reader loaded before the new service went live. Its first hosted screenshot replay then saved **The New Empire of AI** as camera verified in **8.219 seconds**; the OCR stage took **3.610 seconds**, and both downloaded files retained the title. This is one successful cold deployment replay, not a reliability rate. The separate Gemini image-service error remains recorded and may recur independently.

These results do not establish the 60-book count/title accuracy targets, local-price accuracy, room geometry, spine dimensions, or a passing assignment demonstration. The original library video remains development material. Independent ground truth and an unedited full-room demonstration are still required.

## Retest on the iPhone

1. Download any current evidence ZIP before the deployment restarts the service.
2. Reload ShelfLedger and start a new sweep. Leave **Keep voice brief** enabled.
3. Hold the cover steady in good light. Look for the title in **Your inventory** and its verification badge.
4. If needed, say “Register this book as [title] by [author].” Check the saved receipt and inventory row. A supplied title must remain visibly labelled as supplied.
5. You can also open **Save or correct a book title**, type the title and save it directly.
6. Finish the sweep, download the ZIP, and check the title in claim_packet.json and report.html.

Sources: [RapidOCR usage and CPU text-reading output](https://rapidai.github.io/RapidOCRDocs/main/en/install_usage/rapidocr/usage/), [Google Live tool response handling](https://ai.google.dev/gemini-api/docs/live-api/tools). Detailed development results and packets are saved alongside this report.
