import asyncio
import tempfile
import unittest
from pathlib import Path
import cv2
import numpy as np
from unittest.mock import patch
import server
from claim.domain import Scene, Detection


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.test_root=(Path(__file__).resolve().parents[1]/'test-artifacts').resolve()
        self.test_root.mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=self.test_root)
        self.old=server.DATA;server.DATA=Path(self.tmp.name)
        self.s=server.Session('fixture','US','USD','synthetic fixture')
        self.ref='frames/f000001.jpg'
        # Synthetic textured shelf anchors, not real-world accuracy evidence.
        image=np.random.default_rng(1).integers(0,256,(600,800,3),dtype=np.uint8)
        cv2.imwrite(str(self.s.path/self.ref),image)
    def tearDown(self):
        server.DATA=self.old
        assert Path(self.tmp.name).resolve().is_relative_to(self.test_root)
        self.tmp.cleanup()
    def scene(self,title='Known Book',visible='Known Book A Writer'):
        return Scene(detections=[Detection(kind='book',polygon=[[10,10],[30,10],[30,210],[10,210]],title=title,author='A Writer',text_visible=visible,confidence=.96,evidence_verified=True)])
    def test_identity_requires_visible_text(self):
        server.merge_scene(self.s,self.ref,self.scene('Invented Title','Unreadable'), 'unit1-row1')
        self.assertEqual(self.s.packet['books'][0]['title'],'')
        self.assertEqual(self.s.packet['books'][0]['status'],'unidentified')
    def test_same_book_seen_twice_counted_once(self):
        for _ in range(2):server.merge_scene(self.s,self.ref,self.scene(),'unit1-row1')
        self.assertEqual(len(self.s.packet['books']),1)
    def test_identical_title_different_positions_count_separately(self):
        scene=self.scene();other=scene.detections[0].model_copy(deep=True)
        other.polygon=[[50,10],[70,10],[70,210],[50,210]];scene.detections.append(other)
        server.merge_scene(self.s,self.ref,scene,'unit1-row1');self.assertEqual(len(self.s.packet['books']),2)
    def test_conflicting_title_abstains(self):
        server.merge_scene(self.s,self.ref,self.scene(),'unit1-row1')
        server.merge_scene(self.s,self.ref,self.scene('Another Book','Another Book'),'unit1-row1')
        b=self.s.packet['books'][0];self.assertEqual(b['title'],'');self.assertEqual(b['status'],'unidentified')
    def test_art_defaults_to_appraisal_and_print_needs_statement(self):
        scene=Scene(detections=[Detection(kind='item',polygon=[[10,10],[30,10],[30,210],[10,210]],category='portrait',description='Portrait',confidence=.95)])
        server.merge_scene(self.s,self.ref,scene,'room')
        self.assertEqual(self.s.packet['items'][0]['status'],'needs_appraisal')
        server.correct(self.s,dict(ref_id='i0001',action='is_print',value='User confirms print'))
        self.assertTrue(self.s.packet['items'][0]['claimant_stated_print'])
    def test_exclusion_preserves_audit_evidence(self):
        server.merge_scene(self.s,self.ref,self.scene(),'unit1-row1')
        server.correct(self.s,dict(ref_id='unit1-row1',action='exclude_zone'))
        self.assertTrue(self.s.packet['books'][0]['excluded']);self.assertTrue((self.s.path/self.ref).exists())
    def test_unregistered_frame_does_not_inflate_count(self):
        server.merge_scene(self.s,self.ref,self.scene(),'unit1-row1')
        other='frames/f000002.jpg';cv2.imwrite(str(self.s.path/other),np.zeros((600,800,3),dtype=np.uint8))
        server.merge_scene(self.s,other,self.scene(),'unit1-row1')
        self.assertEqual(len(self.s.packet['books']),1);self.assertTrue(self.s.packet['capture_issues'])
    def test_spoken_title_stays_claimant_statement(self):
        server.merge_scene(self.s,self.ref,self.scene('','unreadable'),'unit1-row1')
        server.correct(self.s,dict(ref_id='b0001',action='title',value='Known Book'))
        self.assertEqual(self.s.packet['books'][0]['title'],'Known Book')
        self.assertEqual(self.s.packet['books'][0]['claimant_title'],'Known Book')
        self.assertEqual(self.s.packet['books'][0]['status'],'claimant_supplied')
        self.assertFalse(self.s.packet['books'][0]['evidence_verified'])

    def test_model_self_transcription_cannot_confirm_title(self):
        scene=self.scene();scene.detections[0].evidence_verified=False
        server.merge_scene(self.s,self.ref,scene,'unit1-row1')
        self.assertEqual(self.s.packet['books'][0]['title'],'')

    def test_shifted_detector_box_does_not_add_phantom_book(self):
        server.merge_scene(self.s,self.ref,self.scene(),'unit1-row1')
        moved=self.scene();moved.detections[0].polygon=[[22,10],[42,10],[42,210],[22,210]]
        server.merge_scene(self.s,self.ref,moved,'unit1-row1')
        self.assertEqual(len(self.s.packet['books']),1)

    def test_repeated_nonoverlapping_proposals_do_not_accumulate_in_same_view(self):
        server.merge_scene(self.s,self.ref,self.scene(),'unit1-row1')
        for x in range(60,700,30):
            scene=self.scene();scene.detections[0].polygon=[[x,10],[x+20,10],[x+20,210],[x,210]]
            server.merge_scene(self.s,self.ref,scene,'unit1-row1')
        self.assertEqual(len(self.s.packet['books']),1)

    def test_one_bad_polygon_does_not_drop_valid_books(self):
        scene=Scene(detections=[Detection(kind='book',polygon=[[10,10],[20,10],[20,30],[10,30]]),Detection(kind='book',polygon=[[1001,0],[1010,0],[1010,20],[1001,20]])])
        scene=server.normalized_scene(scene,800,600)
        self.assertEqual(len(scene.detections),1)
        self.assertTrue(scene.capture_issues)

    def test_empty_first_frame_does_not_block_later_books(self):
        server.merge_scene(self.s,self.ref,Scene(),'unit1-row1')
        other='frames/f000002.jpg';cv2.imwrite(str(self.s.path/other),np.zeros((600,800,3),dtype=np.uint8))
        server.merge_scene(self.s,other,self.scene(),'unit1-row1')
        self.assertEqual(len(self.s.packet['books']),1)
        self.assertEqual(self.s.anchors['unit1-row1'],other)

    def test_dvd_reclassification_removes_prior_book_from_active_count(self):
        server.merge_scene(self.s,self.ref,self.scene(),'unit1-row1')
        detection=Detection(kind='item',category='physical_media',text_visible='Known Book DVD',description='DVD case',polygon=[[10,10],[30,10],[30,210],[10,210]],confidence=.96)
        server.merge_scene(self.s,self.ref,Scene(detections=[detection]),'unit1-row1')
        packet=server.public_packet(self.s.packet)
        self.assertEqual(packet['totals']['book_count'],0)
        self.assertEqual(len(packet['items']),1)
        self.assertTrue(packet['books'][0]['excluded'])
        self.assertTrue(packet['corrections'])


if __name__=='__main__':unittest.main()
