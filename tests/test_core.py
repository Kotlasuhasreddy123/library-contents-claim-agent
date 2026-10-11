"""Offline regression tests. Fixtures are synthetic and are never claimed as measured accuracy."""
import copy
import json
import math
import unittest
import numpy as np
from claim.domain import blank_packet, empty_price, recompute
from claim.measurement import calibration, spine_dimensions, floor_metrics, iou, register
from claim.pricing import extract_offers, apply_prices, converted_offer
from claim.report import report


def book(id='b0001'):
    return dict(id=id,shelf='unit1-row1',position=1,frame_ref='frames/f000001.jpg',status='identified',
        title='Known Book',author='A Writer',edition='',isbn='',spine_height_cm=20,spine_thickness_cm=2,
        id_confidence=.95,replacement_cost=empty_price(),used_value=empty_price(True),excluded=False)


def sourced(amount,currency='USD'):
    return dict(amount=amount,source='Synthetic test store',url='https://example.org/book',retrieved_at='2026-10-10',
                snapshot_ref='sources/test.html',currency=currency,verified=True)


class ArithmeticTests(unittest.TestCase):
    def setUp(self): self.p=blank_packet('test','US','USD','synthetic fixture')
    def test_unknown_is_not_zero_price(self):
        self.p['books']=[book()]; recompute(self.p)
        self.assertIsNone(self.p['books'][0]['replacement_cost']['amount'])
        self.assertEqual(self.p['totals']['excluded_from_totals'],1)
        self.assertEqual(self.p['totals']['replacement_priced_books'],0)
    def test_requires_source_snapshot(self):
        b=book();b['replacement_cost']=dict(sourced(25),snapshot_ref='');self.p['books']=[b]
        self.assertEqual(recompute(self.p)['totals']['books_replacement_cost'],0)
    def test_replacement_and_used_are_independent(self):
        b=book();b['replacement_cost']=sourced(25);self.p['books']=[b];recompute(self.p)
        self.assertEqual(self.p['totals']['books_replacement_cost'],25)
        self.assertEqual(self.p['totals']['used_priced_books'],0)
    def test_rare_and_excluded_books_do_not_add_money(self):
        a=book();a['status']='needs_appraisal';a['replacement_cost']=sourced(100)
        b=book('b0002');b['excluded']=True;b['replacement_cost']=sourced(80)
        self.p['books']=[a,b];recompute(self.p)
        self.assertEqual(self.p['totals']['books_replacement_cost'],0)
        self.assertEqual(self.p['totals']['book_count'],1)
    def test_decimal_total(self):
        a=book();a['replacement_cost']=sourced(.1);b=book('b0002');b['replacement_cost']=sourced(.2)
        self.p['books']=[a,b];self.assertEqual(recompute(self.p)['totals']['books_replacement_cost'],.3)
    def test_wrong_currency_negative_and_nan_rejected(self):
        for p in [sourced(10,'GBP'),sourced(-1),sourced(float('nan')),sourced(True)]:
            b=book();b['replacement_cost']=p;self.p['books']=[b]
            self.assertEqual(recompute(self.p)['totals']['books_replacement_cost'],0)
    def test_stack_run_merges_horizontal_intervals(self):
        a=book();a['shelf_interval_cm']=[0,20];b=book('b0002');b['shelf_interval_cm']=[0,20]
        self.p['books']=[a,b];self.assertEqual(recompute(self.p)['totals']['shelf_run_m'],.2)
    def test_review_queue_recompute_idempotent(self):
        self.p['books']=[book()];recompute(self.p);once=copy.deepcopy(self.p);recompute(self.p)
        self.assertEqual(once,self.p)


class GeometryTests(unittest.TestCase):
    def test_spine_scale(self):
        H=calibration([[0,0],[100,0],[100,100],[0,100]],10,10)
        d=spine_dimensions([[20,0],[40,0],[40,200],[20,200]],H)
        self.assertAlmostEqual(d['spine_height_cm'],20)
        self.assertAlmostEqual(d['spine_thickness_cm'],2)
    def test_horizontal_spine(self):
        H=calibration([[0,0],[100,0],[100,100],[0,100]],10,10)
        d=spine_dimensions([[0,0],[200,0],[200,20],[0,20]],H,'horizontal')
        self.assertAlmostEqual(d['spine_height_cm'],20)
        self.assertAlmostEqual(d['spine_thickness_cm'],2)
    def test_metric_floor_and_sqft(self):
        H=calibration([[0,0],[100,0],[100,100],[0,100]],100,100)
        r=floor_metrics([[0,0],[400,0],[400,300],[0,300]],H,'rectangle')
        self.assertAlmostEqual(r['floor_area_m2'],12)
        self.assertEqual(r['length_m'],4);self.assertEqual(r['width_m'],3)
        self.assertAlmostEqual(r['floor_area_sqft'],129.167,places=3)
    def test_invalid_reference_rejected(self):
        for corners in [[[0,0],[0,0],[1,1],[1,0]],[[0,0],[100,100],[100,0],[0,100]]]:
            with self.assertRaises(ValueError):calibration(corners,10,10)
    def test_rectangle_skew_rejected(self):
        H=calibration([[0,0],[100,0],[100,100],[0,100]],100,100)
        with self.assertRaises(ValueError):floor_metrics([[0,0],[400,0],[300,300],[0,300]],H,'rectangle')
    def test_untextured_alignment_fails(self):
        image=np.zeros((400,600,3),dtype=np.uint8)
        self.assertIsNone(register(image,image))
    def test_iou_separates_duplicate_copies(self):
        a=[[0,0],[10,0],[10,20],[0,20]];b=[[20,0],[30,0],[30,20],[20,20]]
        self.assertEqual(iou(a,a),1);self.assertEqual(iou(a,b),0)


class PriceTests(unittest.TestCase):
    def body(self,offer):
        p={'@type':'Product','name':'Known Book','offers':offer}
        return '<script type="application/ld+json">'+json.dumps(p)+'</script>'
    def offer(self):return dict(price='12.50',priceCurrency='USD',availability='https://schema.org/InStock',itemCondition='https://schema.org/NewCondition')
    def parse(self,offer):return extract_offers(self.body(offer),'https://example.org/book','USD','Known Book')
    def test_structured_offer_accepted(self):
        p=self.parse(self.offer());self.assertEqual(p[0]['amount'],12.5);self.assertEqual(p[0]['kind'],'replacement')
    def test_price_in_prose_not_accepted(self):self.assertEqual(extract_offers('Known Book $12.50','https://example.org','USD','Known Book'),[])
    def test_currency_condition_and_stock_required(self):
        for key,value in [('priceCurrency','GBP'),('itemCondition',''),('availability','https://schema.org/OutOfStock')]:
            offer=self.offer();offer[key]=value;self.assertEqual(self.parse(offer),[])
    def test_product_mismatch_rejected(self):self.assertEqual(extract_offers(self.body(self.offer()),'https://example.org','USD','Different Book'),[])
    def test_aggregate_offer_not_used_as_single_book(self):
        p=self.offer();p.pop('price');p['lowPrice']=3;p['highPrice']=25;self.assertEqual(self.parse(p),[])
    def test_used_condition_separate(self):
        p=self.offer();p['itemCondition']='https://schema.org/UsedCondition';self.assertEqual(self.parse(p)[0]['kind'],'used')
    def test_summary_product_and_wrong_author_rejected(self):
        product={'@type':'Product','name':'Known Book Summary','offers':self.offer()}
        body='<script type="application/ld+json">'+json.dumps(product)+'</script>'
        self.assertEqual(extract_offers(body,'https://example.org','USD','Known Book'),[])
        self.assertEqual(extract_offers(self.body(self.offer()),'https://example.org','USD','Known Book',author='Wrong Writer'),[])
    def test_conversion_preserves_foreign_evidence_and_rounds(self):
        p=dict(sourced(10),country='US',kind='replacement')
        q=converted_offer(p,dict(rate=.7654,date='2026-10-09'),'GBP','GB','https://example.org/rate','sources/fx.json')
        self.assertEqual(q['amount'],7.65);self.assertTrue(q['converted'])
        self.assertEqual(q['original_currency'],'USD');self.assertEqual(q['url'],p['url'])
    def test_report_escapes_titles(self):
        p=blank_packet('test','US','USD','fixture');b=book();b['title']='<script>alert(1)</script>';p['books']=[b]
        output=report(recompute(p));self.assertNotIn('<script>alert(1)</script>',output);self.assertIn('&lt;script&gt;',output)


if __name__=='__main__':unittest.main()
