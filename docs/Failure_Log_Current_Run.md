# Failure log — 12 October recorded run

**Evidence:** `sweep-99fcb35c22ec4da8a70ba21ace31b31e.zip` and its unedited 3:44 screen recording. This is development evidence without independent ground truth.

| Issue | Observed effect | Root cause and corrective measure | Verification status |
| --- | --- | --- | --- |
| First books missed | `f000014.jpg`: book proposals, zero verified titles. `f000026.jpg`: clearer view yielded verified titles, but earlier/new views needed alignment review. | Early blur, crop and small spine text limited OCR; an unclear first view also weakens cross-frame tracking. Keep the entire row in view, pause, then move closer with overlap. Use saved-frame quality/status explanations. | Saved frames support the diagnosis. No new physical sweep after this guidance change. |
| Question ended the sweep | “Did you complete this?” triggered packet finalization in the recording. | Live model interpreted “complete” as an end command and the server accepted it. Model-initiated finish now requests explicit confirmation; only a completed confirmation utterance or Finish button ends capture. `scan_status` answers frame questions from saved evidence. | 17 local action tests pass; live voice retest pending. |
| Inventory/valuation incomplete | 42 book entries, 20 camera-verified titles, 1 claimant-supplied title, 21 unidentified; 0 non-book items; 3 accepted replacement prices; all room dimensions unknown. | The capture did not cover the required room or scale references. Unknown or unverified observations were withheld from valuation. | Packet fields verified; no ground truth, so no accuracy percentages or pass claim. |

**Latency:** sweep 142.38 s; eight image-analysis calls ranged from 2.469 to 23.907 s; final packet assembly 4.687 s. **Cost:** the packet has no monetary API cost field. The project used a free-tier key, but billable-equivalent cost and account charge were not independently verified, so cost is reported as unknown. Render also reported a memory-limit restart during recording; this is an availability risk, not a measured accuracy score. The local build can run without Render.

**Next measurement:** collect an independent list and tape readings before a new full-room sweep; compare every required metric, retain failed frames, and repeat the second-country price check on the same ten books.
