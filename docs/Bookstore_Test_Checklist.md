# Bookstore test: what to do today

You have permission to film. You do not yet have a tape measure. Ask the staff whether you can borrow a tape measure or ruler. If you cannot, test recognition and live interaction today and leave the measurement results unmeasured. A paper reference can supply model scale; it cannot substitute for the brief's independent tape-measured ground truth.

## First: your one-book check

Open the updated site in iPhone Safari, unlock it with the app access code, and start a fresh sweep with **Keep voice brief** checked. Show the front cover of *The New Empire of AI* steadily in bright light. Wait for the inventory row. A **Camera text verified** badge means saved pixels supported the title. If it is missing, say “Register this book as The New Empire of AI by Rachel Adams,” or use **Save or correct a book title**. Confirm the title actually appears in the inventory with **You supplied this**; that is a useful saved correction, but not an automatic recognition result. Say “Stop explaining and start scanning” to check that the agent follows your preference. Finish and download the ZIP immediately. Confirm `claim_packet.json` and `report.html` retain the title. Record any mismatch and keep the ZIP.

## Start with three to five books

1. Before opening the app, write down the actual count and the complete titles you can read. Do not move books or scan barcodes for the agent. Include an unreadable spine if one is present.
2. Open https://library-contents-claim-agent.onrender.com in Safari. Allow time for the free host to wake up. Use your APP_ACCESS_CODE from Render; never enter the Gemini API key into the app.
3. Choose United States / USD. Start voice and camera. Hold the phone sideways if that helps show the entire row clearly. Centre one complete foreground row. Avoid other shelves appearing through gaps.
4. Select the correct shelf and row. Hold steady until the inventory updates. A new row needs a new label; a closer view of the same row keeps the same label. Do not repeatedly press Inspect while analysis is running.
5. Check every accepted title against the actual spine and its saved frame. Make an ownership correction by voice and verify that the excluded books no longer contribute to totals. If the image service is busy, retain the failed run rather than treating it as success.
6. Finish. Download the evidence ZIP immediately. Save it in Files and copy it to the laptop. Free Render storage may be erased on sleep, restart or deployment.

If this small test fails, use it as failure evidence and do not call the next full run a passing demonstration. The library-video diagnostic still showed major availability and verification problems.

## Prepare the full assignment run

- Verify that the chosen space is one enclosed room, with at least 60 books on two shelving units and eight non-book items. A view of a few bookstore shelves alone is insufficient.
- Collect independent truth first: all book counts and legible titles, twenty spine heights/thicknesses, fifteen comparable prices with URLs and conditions, the non-book item list, and tape measurements of the room.
- Bring a flat measured rectangle, such as paper or cardboard. No printing is required. Place it in the same plane as the surface being measured. Annotate scale references during the same continuous capture.
- Show each row, stacked books, other contents, walls and floor. Select Room contents for the room views. Occluded corners and unsupported measurements must remain unknown.
- Record the app screen with both voices audible in one unedited take of at most six minutes. Target a sweep under three minutes and a packet within five minutes after it ends.
- Keep the exact packet from that video. Complete the workbook, architecture note and failure log with actual measurements and errors. Compare the same ten books in a second country.

## Keep the evidence organised

Use a new folder per run: the unedited recording, downloaded ZIP, ground-truth sheet and a brief note of every wrong title, missed item, duplicate, failed request and missing price. Do not replace missing values with plausible guesses. Keep development tests separate from the final scored run.
