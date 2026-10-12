import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
import cv2
import numpy as np
import server
from claim.domain import Scene, Detection, public_packet
from claim.corrections import register_book
from claim.scan_actions import apply_tool, claimant_command
from claim.local_ocr import supports_title


class ScanActionTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(server.ROOT/'test-artifacts');self.root.mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=self.root)
        self.old=server.DATA;server.DATA=Path(self.tmp.name)
        with patch.dict('os.environ',{'GOOGLE_API_KEY':''}):
            self.s=server.Session('fixture','US','USD','offline action regression')
        self.ref='frames/f000001.jpg';self.s.last=self.ref
        cv2.imwrite(str(self.s.path/self.ref),np.random.default_rng(2).integers(0,256,(600,800,3),dtype=np.uint8))
        self.s.packet['evidence_manifest'].append(dict(frame_ref=self.ref,zone=self.s.zone))
    def tearDown(self):
        server.DATA=self.old;self.tmp.cleanup()
    def proposal(self,title='',verified=False):
        return Scene(detections=[Detection(kind='book',polygon=[[50,50],[350,50],[350,550],[50,550]],title=title,text_visible=title,confidence=.95,evidence_verified=verified,surface='cover',identity_source='local_ocr')])
    def test_failed_vision_still_saves_claimant_title_and_download_fields(self):
        response=register_book(self.s,dict(title='A Test Book',author='A Writer'))
        saved=json.loads((self.s.path/'claim_packet.json').read_text())
        self.assertTrue(response['saved']);self.assertEqual(saved['books'][0]['title'],'A Test Book')
        self.assertEqual(saved['books'][0]['status'],'claimant_supplied')
        self.assertEqual(saved['totals']['books_identified'],0)
        self.assertEqual(saved['totals']['books_visually_observed'],0)
        self.assertIsNone(saved['books'][0]['replacement_cost']['amount'])
        self.assertIn('A Test Book',(self.s.path/'report.html').read_text())
    def test_same_registration_is_idempotent(self):
        for _ in range(3): register_book(self.s,dict(title='A Test Book'))
        self.assertEqual(len(self.s.packet['books']),1)
    def test_existing_unknown_title_is_visible_after_correction(self):
        server.merge_scene(self.s,self.ref,self.proposal(),self.s.zone)
        response=server.correct(self.s,dict(action='title',ref_id='b0001',value='A Test Book'))
        self.assertTrue(response['saved']);self.assertEqual(self.s.packet['books'][0]['title'],'A Test Book')
    def test_ambiguous_row_requires_inventory_id(self):
        scene=self.proposal();other=scene.detections[0].model_copy(deep=True)
        other.polygon=[[400,50],[650,50],[650,550],[400,550]];scene.detections.append(other)
        server.merge_scene(self.s,self.ref,scene,self.s.zone)
        self.assertFalse(register_book(self.s,dict(title='A Test Book'))['ok'])
        self.assertTrue(register_book(self.s,dict(title='A Test Book',ref_id='b0002'))['saved'])
        self.assertEqual(self.s.packet['books'][0]['title'],'')
    def test_no_frame_cannot_be_acknowledged_as_saved(self):
        self.s.last=None
        result=asyncio.run(apply_tool(self.s,'register_book',dict(title='A Test Book'),AsyncMock()))
        self.assertFalse(result['ok']);self.assertFalse(result.get('saved',False))
        self.assertEqual(self.s.packet['books'],[])
    def test_camera_confirmation_merges_claimant_entry_without_duplicate(self):
        register_book(self.s,dict(title='A Test Book'))
        server.merge_scene(self.s,self.ref,self.proposal('A Test Book',True),self.s.zone)
        packet=public_packet(self.s.packet)
        self.assertEqual(len(packet['books']),1);self.assertEqual(packet['totals']['books_identified'],1)
        self.assertTrue(packet['books'][0]['observed_in_camera'])
        self.assertNotIn('tracking_review',packet['books'][0])
    def test_camera_disagreement_preserves_claimant_identity_for_review(self):
        server.merge_scene(self.s,self.ref,self.proposal(),self.s.zone)
        register_book(self.s,dict(title='A Test Book'))
        server.merge_scene(self.s,self.ref,self.proposal('Different Book',True),self.s.zone)
        line=self.s.packet['books'][0]
        self.assertEqual(line['title'],'A Test Book');self.assertEqual(line['visual_title'],'Different Book')
        self.assertFalse(line['evidence_verified'])
    def test_cover_is_never_a_spine_measurement(self):
        server.merge_scene(self.s,self.ref,self.proposal('A Test Book',True),self.s.zone)
        b=self.s.packet['books'][0]
        self.assertIsNone(b['spine_height_cm']);self.assertIsNone(b['spine_thickness_cm'])
    def test_partial_live_observations_do_not_limit_a_row_to_one_book(self):
        server.merge_scene(self.s,self.ref,Scene(),self.s.zone)
        first=server.merge_scene(self.s,self.ref,self.proposal('A Test Book',True),self.s.zone,complete_row=False)
        second=self.proposal('Different Book',True)
        second.detections[0].polygon=[[400,50],[650,50],[650,550],[400,550]]
        other=server.merge_scene(self.s,self.ref,second,self.s.zone,complete_row=False)
        self.assertEqual(first,{'b0001'});self.assertEqual(other,{'b0002'})
        self.assertEqual(len(self.s.packet['books']),2)
    def test_finish_requires_confirmation_and_preserves_title(self):
        async def run():
            register_book(self.s,dict(title='A Test Book'))
            send=AsyncMock()
            result=await apply_tool(self.s,'scan_control',dict(action='finish'),send)
            self.assertTrue(result['confirmation_required'])
            self.assertIsNone(self.s.finish_task)
            self.assertIsNone(self.s.ended)
            self.assertTrue(any(c.args[0]['type']=='finish_confirmation' for c in send.call_args_list))
            await claimant_command(self.s,'Did you complete this frame?',send)
            self.assertIsNone(self.s.finish_task)
            await claimant_command(self.s,'Yes, finish the scan.',send)
            await asyncio.wait_for(self.s.finish_task,2)
        asyncio.run(run())
        saved=json.loads((self.s.path/'claim_packet.json').read_text())
        self.assertEqual(saved['status'],'ready_for_review')
        self.assertEqual(saved['books'][0]['title'],'A Test Book')
    def test_cancel_finish_keeps_scan_running(self):
        async def run():
            send=AsyncMock()
            await apply_tool(self.s,'scan_control',dict(action='finish'),send)
            await claimant_command(self.s,'keep scanning',send)
            self.assertFalse(self.s.packet['interaction']['finish_confirmation_pending'])
            self.assertIsNone(self.s.finish_task)
            await claimant_command(self.s,'yes, finish the scan',send)
            self.assertIsNone(self.s.finish_task)
        asyncio.run(run())
    def test_scan_status_reports_saved_but_unanalyzed_frame(self):
        result=asyncio.run(apply_tool(self.s,'scan_status',{},AsyncMock()))
        self.assertIn('has not been analyzed',result['frame_state'])
        self.assertFalse(result['sweep_ended'])
    def test_claimant_title_does_not_remove_appraisal_flag(self):
        server.merge_scene(self.s,self.ref,self.proposal(),self.s.zone)
        b=self.s.packet['books'][0];b.update(status='needs_appraisal',rare_reason='Reported signed copy')
        register_book(self.s,dict(title='A Test Book'))
        self.assertEqual(b['status'],'needs_appraisal')
    def test_skip_instructions_updates_actual_session_mode(self):
        self.s.packet['interaction']['guidance_mode']='guided';send=AsyncMock()
        asyncio.run(claimant_command(self.s,'I know the instructions, stop explaining and start scanning',send))
        self.assertEqual(json.loads((self.s.path/'claim_packet.json').read_text())['interaction']['guidance_mode'],'brief')
        self.assertTrue(any(c.args[0]['type']=='interrupted' for c in send.call_args_list))
    def test_explicit_text_registration_bypasses_model(self):
        asyncio.run(claimant_command(self.s,'Register the book A Test Book by A Writer in the inventory. I will close the sweep.',AsyncMock()))
        self.assertEqual(self.s.packet['books'][0]['title'],'A Test Book')
        self.assertEqual(self.s.packet['books'][0]['author'],'A Writer')
        self.assertIsNone(self.s.finish_task)
    def test_future_finish_statement_does_not_end_capture(self):
        asyncio.run(claimant_command(self.s,'I will close the sweep',AsyncMock()))
        self.assertIsNone(self.s.finish_task)
    def test_fragmented_cover_ocr_confirms_only_exact_high_score_text(self):
        rows=[dict(text=t,confidence=.99) for t in ['A','TEST','BOOK']]
        self.assertTrue(supports_title('A Test Book',rows))
        self.assertFalse(supports_title('A Different Book',rows))
        rows[1]['confidence']=.5
        self.assertFalse(supports_title('A Test Book',rows))


if __name__=='__main__': unittest.main()
