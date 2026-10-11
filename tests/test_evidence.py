import asyncio
import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock
from PIL import Image
from claim.domain import Scene, Detection
from claim.evidence import agree_title, sanitize_scene
from claim.vision import verify_spine_reads


class EvidenceTests(unittest.TestCase):
    def test_generic_fragment_is_not_a_full_title(self):
        self.assertFalse(agree_title('The','The','The',.99))

    def test_different_readback_abstains(self):
        self.assertFalse(agree_title('Try Your Gays','Bury Your Gays','Bury Your Gays Chuck Tingle',.99))

    def test_case_and_punctuation_are_allowed(self):
        self.assertTrue(agree_title('Book: One','BOOK ONE','BOOK ONE A Writer',.95))

    def test_nan_or_wrong_point_shape_is_discarded(self):
        for points in [[[0,0],[1,1,1],[2,2],[0,2]],[[0,0],[20,0],[20,float('nan')],[0,20]]]:
            scene=Scene(detections=[Detection(kind='book',polygon=points)])
            self.assertEqual(sanitize_scene(scene).detections,[])

    def read(self,title,indices=(0,)):
        scene=Scene(detections=[Detection(kind='book',polygon=[[10,10],[120,10],[120,900],[10,900]],title='Known Book',text_visible='Known Book',confidence=.95)])
        buffer=io.BytesIO();Image.new('RGB',(400,600),'white').save(buffer,format='JPEG')
        model=AsyncMock(return_value=SimpleNamespace(text=json.dumps({'reads':[{'index':i,'title':title,'text_visible':title,'confidence':.96} for i in indices]}),usage_metadata=None))
        client=SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=model)))
        telemetry={'vision_calls':1,'model_usage':[]}
        asyncio.run(verify_spine_reads(client,buffer.getvalue(),scene,telemetry,'gemini-3.5-flash-lite'))
        self.assertNotIn('Known Book',str(model.call_args.kwargs['contents'][0]))
        self.assertEqual(telemetry['vision_calls'],2)
        return scene.detections[0]

    def test_second_read_confirms_agreement(self):
        self.assertTrue(self.read('Known Book').evidence_verified)

    def test_second_read_rejects_disagreement(self):
        self.assertFalse(self.read('Different Book').evidence_verified)

    def test_duplicate_crop_indices_are_not_confirmation(self):
        self.assertFalse(self.read('Known Book',(0,0)).evidence_verified)


if __name__=='__main__': unittest.main()
