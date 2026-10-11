"""Capture diagnostics tests; synthetic inputs are not assignment evaluation."""
import unittest
import cv2
import numpy as np
from claim.image_quality import assess_frame


class ImageQualityTests(unittest.TestCase):
    def test_dark_shelf_warns_without_mutating_evidence(self):
        image=np.zeros((1080,1920,3),dtype=np.uint8)
        before=image.copy()
        result=assess_frame(image,'unit1-row1')
        self.assertTrue(result['advisory_only'])
        self.assertEqual(result['dark_fraction'],1)
        self.assertEqual(result['width_px'],1920)
        self.assertTrue(any('dark' in w for w in result['warnings']))
        np.testing.assert_array_equal(image,before)

    def test_blur_reduces_measured_sharpness(self):
        image=np.full((360,640,3),170,dtype=np.uint8)
        for x in range(20,620,30):cv2.rectangle(image,(x,35),(x+12,320),(50,50,50),-1)
        sharp=assess_frame(image,'unit1-row1')
        soft=assess_frame(cv2.GaussianBlur(image,(31,31),9),'unit1-row1')
        self.assertGreater(sharp['sharpness_at_640px'],soft['sharpness_at_640px'])
        self.assertFalse(any('soft' in w for w in sharp['warnings']))
        self.assertTrue(any('soft' in w for w in soft['warnings']))

    def test_plain_room_surface_is_not_a_soft_shelf(self):
        image=np.full((360,640,3),140,dtype=np.uint8)
        self.assertEqual(assess_frame(image,'room')['warnings'],[])

    def test_washed_out_frame_warns(self):
        image=np.full((360,640,3),255,dtype=np.uint8)
        result=assess_frame(image,'room')
        self.assertEqual(result['bright_fraction'],1)
        self.assertTrue(any('bright' in w for w in result['warnings']))


if __name__=='__main__':unittest.main()
