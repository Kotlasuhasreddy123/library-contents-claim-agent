# Submit ShelfLedger honestly and quickly

The brief requires a **single unedited video of at most six minutes** showing a continuous full-room sweep, the agent's audible voice, live inventory and final packet. It also requires a private repository shared with the hiring team, the exact run's `claim_packet.json`, readable report and saved frames, a ground-truth/results sheet, one-page architecture note, and one-page failure log. Reply to the message that sent the brief with the repository link, video link and four documents. A screen recording alone is not a substitute for the packet.

The current 3:44 recording meets the duration cap, but it does **not** show a qualifying full room, non-book items, independent measurements or validated accuracy. It includes an early view of a person. Do not describe it as meeting the pass bars. If there is time, make a new one-take demo without people in view. If no qualifying room is available before the deadline, submit this as a clearly labelled partial prototype and ask whether a later measured evaluation is acceptable. Do not fabricate counts or use stock footage as your room.

## Fast submission steps

1. Open the local app with `OPEN_LOCAL_APP.cmd` in the Desktop assignment folder. Use the local address it opens. Keep the `.env` key private. If the app does not start, send the saved evidence and code; avoid spending the deadline on Render.
2. For a new recording, point the camera only at shelves or your single book. Record the entire screen and spoken agent with the system microphone. Start recording before starting the sweep. Keep the take unedited, under six minutes, and show the downloadable result before stopping recording.
3. Upload the unedited MP4 somewhere the hiring team can open without requesting access. The exact [evidence ZIP is already on Drive](https://drive.google.com/file/d/1z--f-ZrXnaT_udD797jhOmMVQbrIfkTh/view) with Viewer access; it includes `claim_packet.json`, `report.html` and saved frames. Check the video link in a private browser window.
4. Share the [private GitHub repository](https://github.com/Kotlasuhasreddy123/library-contents-claim-agent) with the hiring team's exact GitHub usernames. The repository URL alone does not grant them access.
5. Send the email draft below as a reply to the assignment message. Attach `Architecture_Note.html`, `Failure_Log_Current_Run.md`, `Ground_Truth_and_Results.xlsx` and `Current_Run_2026-10-12.md`; include the video and evidence ZIP links. The workbook's independent-ground-truth cells remain blank because no qualifying room was measured.

## Spoken demo script (about three minutes)

“Hi Alok, I'm Suhas. This is ShelfLedger, a prototype for creating an evidence-backed library contents claim. I will show the live scan, saved inventory and review packet. The app records frames, asks an image model for book and object proposals, checks readable title text with local OCR, and retains uncertain entries for review. It does not silently invent titles, prices or dimensions.”

“I am starting the scan. The camera is saving timestamped frames. I can ask whether the latest frame was analyzed and why a title may have been missed. If the row is blurred or cropped, I pause, keep the full row visible, then inspect a clearer view. A claimant-supplied title is marked separately from a camera-verified title.”

“To finish, I must confirm that I mean the whole sweep. This prevents a question such as ‘Did you complete this frame?’ from ending capture. After confirmation, the app prepares the packet and shows the entries and review queue. I can download the JSON, readable report and frames.”

“This recorded run is partial: 42 system book entries, 20 camera-verified titles, one claimant-supplied title, 21 unidentified entries, and no non-book or room measurements. I do not have independent ground truth for the 60-book room, so I cannot claim the assignment's accuracy bars. The failure log records the early blurred row, a mistaken finish command found in the earlier recording, and incomplete room coverage. My next step is a permitted full-room test with independent book labels and tape measurements before making an accuracy claim.”

## Submission email draft

Subject: Library Contents Claim Agent — ShelfLedger prototype and evaluation evidence

Hi Alok,

I’m sharing ShelfLedger, my prototype for an evidence-backed library contents claim. The private repository is https://github.com/Kotlasuhasreddy123/library-contents-claim-agent, the unedited demo is [add video link after uploading], and the exact run’s packet, report and saved frames are https://drive.google.com/file/d/1z--f-ZrXnaT_udD797jhOmMVQbrIfkTh/view. I have attached the architecture note, results workbook, current-run results and failure log.

The current recording is a partial development run. It saved 42 book entries, including 20 camera-verified titles and one claimant-supplied title, but I could not access and independently measure a qualifying full room before the deadline. I therefore have not reported the required accuracy thresholds as passed. The packet preserves unknowns and review items, and the failure log explains the first-row recognition and voice-finish issues and the changes made. I would welcome a follow-up measured room test and a live architecture walkthrough.

Best,  
Suhas
