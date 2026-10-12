"""Diagnostic frame replay. This does not replace a live assignment demonstration."""
import argparse
import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path
import cv2
from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from claim.vision import inspect_frame


async def replay(args):
    load_dotenv(ROOT/'.env')
    if not os.getenv('GOOGLE_API_KEY'): raise SystemExit('Set GOOGLE_API_KEY locally before running this diagnostic.')
    cap=cv2.VideoCapture(str(args.video))
    if not cap.isOpened(): raise SystemExit('The video could not be decoded.')
    fps=cap.get(cv2.CAP_PROP_FPS);count=cap.get(cv2.CAP_PROP_FRAME_COUNT)
    if fps<=0: raise SystemExit('The video frame rate is unavailable.')
    duration=count/fps
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
    (output/'frames').mkdir(exist_ok=True)
    digest=hashlib.sha256()
    with args.video.open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024*1024),b''): digest.update(block)
    telemetry={'vision_calls':0,'model_usage':[]}
    model=os.getenv('VISION_MODEL','gemini-3.5-flash-lite')
    rows=[]
    client=genai.Client(api_key=os.environ['GOOGLE_API_KEY'],http_options=types.HttpOptions(
        timeout=30000,retry_options=types.HttpRetryOptions(attempts=1)))
    def save():
        result={'source':args.video.name,'source_sha256':digest.hexdigest(),'duration_s':duration,
                'model':model,'interval_s':args.interval,'view':args.view,'rows':rows,'telemetry':telemetry,
                'scope':'Frame detection and crop verification only. No live voice, tracking, pricing, calibration or human ground truth is established.'}
        (output/'results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    try:
        for index in range(min(args.max_frames,int(duration//args.interval)+1)):
            t=index*args.interval;cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
            ok,frame=cap.read();row={'timestamp_s':t}
            if not ok: row['status']='decode_failed';rows.append(row);save();continue
            ref=f'frames/f{index+1:06d}.jpg';cv2.imwrite(str(output/ref),frame,[cv2.IMWRITE_JPEG_QUALITY,92])
            if telemetry['vision_calls']>=int(os.getenv('MAX_VISION_CALLS','20')):
                row.update(status='request_budget_reached',frame_ref=ref);rows.append(row);save();continue
            telemetry['vision_calls']+=1;start=time.monotonic()
            try:
                scene=await asyncio.wait_for(inspect_frame(client,(output/ref).read_bytes(),telemetry,args.view),62)
                (output/f'f{index+1:06d}.observations.json').write_text(scene.model_dump_json(indent=2),encoding='utf-8')
                row.update(status='response_received',frame_ref=ref,
                    book_observations=sum(d.kind=='book' for d in scene.detections),
                    other_observations=sum(d.kind=='item' for d in scene.detections),
                    accepted_titles=sum(d.kind=='book' and d.evidence_verified for d in scene.detections))
            except Exception as error:
                row.update(status=type(error).__name__,frame_ref=ref,provider_status=getattr(error,'code',None))
            row['seconds']=round(time.monotonic()-start,3);rows.append(row);save()
            print(json.dumps(row),flush=True)
            await asyncio.sleep(5)
    finally:
        cap.release();await client.aio.aclose();save()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video',type=Path)
    parser.add_argument('--output',type=Path,default=ROOT/'diagnostic-output')
    parser.add_argument('--interval',type=float,default=12)
    parser.add_argument('--max-frames',type=int,default=16)
    parser.add_argument('--view',choices=['shelf','room'],default='shelf')
    args=parser.parse_args()
    if args.interval<1 or not 1<=args.max_frames<=60: parser.error('Use an interval of at least one second and one to sixty frames.')
    asyncio.run(replay(args))
