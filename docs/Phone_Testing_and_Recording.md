# Record the demonstration and test on iPhone

## Your live website

Open [Library Claim](https://library-contents-claim-agent.onrender.com) on your laptop or in Safari on your iPhone. The source is in your [private GitHub repository](https://github.com/Kotlasuhasreddy123/library-contents-claim-agent).

To get your app access code, open [this service's Render Environment page](https://dashboard.render.com/web/srv-db5sgo0473hc73c8s5l0/env). Find **APP_ACCESS_CODE**, click **Copy value**, and paste it into the website's **Access code** field. Do not copy GOOGLE_API_KEY into the app. Keep both codes out of screen recordings.

Deployment checks passed on October 11, 2026: HTTPS landing page, blocked anonymous API access, private unlocking, configured Gemini key, live provider connection with audio returned, synthetic frame saving and vision analysis, and evidence ZIP download. This establishes operation only; physical iPhone capture, real-room accuracy and price coverage remain unverified.

## Record from your Windows laptop

1. Open the app in Chrome or Edge. The app uses your laptop webcam and microphone; point the webcam toward the shelves as you move. Do not open a separate Camera app at the same time.
2. Press **Windows + Shift + R** to open Snipping Tool screen recording. Select the whole app area, including the live camera and inventory.
3. Enable microphone input and computer audio in the recording controls. Computer audio captures the agent; microphone input captures your own speech. Make a twenty-second practice recording and play it back to confirm both voices are audible.
4. Start a fresh recording before clicking **Start voice and camera**. Complete the continuous sweep, show the live inventory, click **Finish sweep**, and retain the spoken summary and packet download in the same take.
5. Stop and save the recording as an MP4. Keep the submitted demonstration unedited and no longer than six minutes. Do not trim, speed up or join takes. The app's evidence ZIP contains frames and a transcript; it is not a continuous demo video.

Microsoft instructions: [Snipping Tool video recording](https://support.microsoft.com/en-gb/windows/apps/use-snipping-tool-to-capture-screenshots) and [microphone recording](https://www.microsoft.com/en-us/windows/learning-center/how-to-use-snipping-tool-on-windows-screenshots-shortcuts-and-screen-recordings/).

## Test from your iPhone

1. Use the deployed **HTTPS** address in Safari. `127.0.0.1` on the phone points to the phone, not your laptop. Plain HTTP over local Wi-Fi is insufficient for normal camera access.
2. Enter the private **app access code**. It is stored as `APP_ACCESS_CODE` in the hosting settings. This is different from your Gemini API key; never put the API key into this screen.
3. Choose the country and tap **Start voice and camera**. Allow microphone and camera access. The app requests the rear camera and resumes audio from your tap for iPhone compatibility.
4. First test three to five books. Verify that the agent speaks, an interruption works, **View** opens the correct saved frame, and the packet downloads. Keep Safari in the foreground, the screen awake, and the internet connection stable.
5. During the full run, choose the shelf and row, maintain overlapping views, and annotate measurement references within the same sweep. Finish after showing the contents, walls and floor.
6. Wait for completion and download the ZIP immediately. Save it in Files and copy it to your laptop. Render's free service can erase saved captures when it sleeps, restarts or redeploys. A source repository does not preserve runtime claim evidence.

An iPhone can also make the demo recording: open Control Centre, hold **Screen Recording**, enable **Microphone**, then start recording before starting the app. Make a practice recording to confirm both agent audio and your speech; some apps or browser audio paths can restrict recording. Keep the final take unedited.

Apple instructions: [Record the screen on iPhone](https://support.apple.com/en-us/102653). Camera access requirements: [MDN getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia).

## Deploy from the private GitHub repository

The root `render.yaml` configures a free Python web service with one worker and HTTPS. GitHub Pages alone cannot run this app's Python server or live WebSocket.

In your Render account, choose **New**, then **Blueprint**, and connect this private repository. Keep its `free` plan. Set `GOOGLE_API_KEY` as a secret environment variable yourself or explicitly authorize the transfer to Render. Never commit the actual key. Render generates the separate app access code. Its external HTTPS URL configures accepted hosts and origins automatically.

If deploying manually, choose a **Web Service**, Python runtime, free instance, build command `pip install -r requirements.txt`, start command `uvicorn server:app --host 0.0.0.0 --port $PORT --workers 1`, and health path `/api/health`. Set the models from `.env.example`, a private access code of at least twelve characters, and `CAPTURE_STORAGE_EPHEMERAL=1`.

Keep the service awake by opening it before the demonstration. Free services sleep after idle time and can need about a minute to restart. Do not enable paid billing for this student setup. Deployment is verified only when the HTTPS page, protected API and provider connection are tested; a successful build alone is insufficient. Physical iPhone camera and audio still require your test.

Render references: [FastAPI deployment](https://render.com/docs/deploy-fastapi), [free service limitations](https://render.com/docs/free), [WebSocket support](https://render.com/docs/websocket), [environment variables](https://render.com/docs/environment-variables).
