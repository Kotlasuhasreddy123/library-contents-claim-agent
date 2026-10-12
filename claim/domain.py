"""Packet contract and arithmetic. No model is allowed to write totals."""
from __future__ import annotations
import copy
import math
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from pydantic import BaseModel, Field


def now():
    return datetime.now(timezone.utc).isoformat()


class Detection(BaseModel):
    kind: str  # book or item
    polygon: list[list[float]] = Field(min_length=4, max_length=4)
    title: str = ''
    author: str = ''
    publisher: str = ''
    edition: str = ''
    isbn: str = ''
    text_visible: str = ''
    category: str = ''
    description: str = ''
    material: str = ''
    brand_model: str = ''
    orientation: str = 'upright'
    confidence: float = Field(default=0, ge=0, le=1)
    rare_reason: str = ''
    evidence_verified: bool = False  # Set by code only after a separate crop read.
    crop_box_2d:list[float]=Field(default_factory=list)
    geometry_method:str='spine_quadrilateral'
    surface:str='spine'
    identity_source:str='camera_crop'


class Scene(BaseModel):
    detections: list[Detection] = Field(default_factory=list)
    capture_issues: list[str] = Field(default_factory=list)
    floor_polygon: list[list[float]] = Field(default_factory=list)
    floor_shape: str = ''
    wall_vertical: list[list[float]] = Field(default_factory=list)
    shelving_polygon: list[list[float]] = Field(default_factory=list)
    geometry_confidence: float = Field(default=0, ge=0, le=1)


def empty_price(used=False):
    p = dict(amount=None, source='', url='', retrieved_at='', converted=False,
             currency='', country='', condition_assumed='Used good' if used else 'New or equivalent')
    return p


def blank_packet(sid, country, currency, device):
    return dict(
        sweep=dict(id=sid, captured_at=now(), device=device, duration_s=0,
                   country=country, currency=currency),
        room=dict(length_m=None, width_m=None, height_m=None, floor_area_m2=None,
                  wall_area_m2=None, shelved_wall_area_m2=None, scale_method='', confidence=0,
                  floor_area_sqft=None, wall_area_sqft=None, shape='', evidence=[]),
        books=[], items=[], totals={}, review_queue=[],interaction=dict(guidance_mode='brief'),
        evidence_manifest=[], capture_issues=[], stage_log=[], corrections=[],
        status='capturing', assumptions=[
            'Amounts are contents valuations, not coverage decisions or negotiated approvals.',
            'Unknown numeric fields are null, never zero estimates.',
            'Wall area is gross interior perimeter times height; openings are not subtracted.',
            'Shelf run is occupied horizontal span, counting a stack once.',
            'Quoted book prices exclude delivery and tax unless the source explicitly includes them.',
        ], telemetry=dict(vision_calls=0, model_usage=[], cost_usd=None,
                          billing_basis='Unverified until free-tier account and requests are confirmed'))


def money(values):
    total=sum((Decimal(str(v)) for v in values if v is not None), Decimal(0))
    return float(total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def valid_price(p, currency):
    amount=p.get('amount')
    if p.get('converted') and not all(p.get(k) for k in ['original_currency','fx_snapshot_ref','fx_source','fx_date','fx_rate']):
        return False
    return (isinstance(amount, (int,float)) and not isinstance(amount,bool)
            and math.isfinite(amount) and amount >= 0 and p.get('url')
            and p.get('source') and p.get('retrieved_at') and p.get('snapshot_ref')
            and p.get('currency')==currency and p.get('verified') is True)


def recompute(packet):
    """Idempotent review and totals, independently for new and used values."""
    currency=packet['sweep']['currency']; books=packet['books']; items=packet['items']
    queue=[]
    def review(ref,reason): queue.append(dict(ref_id=ref,reason=reason))
    eligible=[b for b in books if b['status']=='identified' and not b.get('excluded')]
    rp=[b['replacement_cost']['amount'] for b in eligible if valid_price(b['replacement_cost'],currency)]
    up=[b['used_value']['amount'] for b in eligible if valid_price(b['used_value'],currency)]
    eligible_items=[]
    for i in items:
        p=i['replacement_cost']
        lo=dict(p,amount=p.get('low')); hi=dict(p,amount=p.get('high'))
        if i['status'] in ('priced','range') and not i.get('excluded') and valid_price(lo,currency) and valid_price(hi,currency) and p['low']<=p['high']:
            eligible_items.append(i)
    for b in books:
        if b.get('excluded'):
            if not b.get('superseded_by_frame'):
                review(b['id'],b.get('exclusion_reason') or 'Excluded by claimant; retained in audit log')
            continue
        if b['status']!='identified': review(b['id'], b.get('rare_reason') or ('Title supplied by claimant; camera verification pending' if b['status']=='claimant_supplied' else 'Book identity unresolved'))
        if b['id_confidence']<0.9: review(b['id'],'Identification confidence below 0.90; model confidence is not calibrated')
        for name in ['spine_height_cm','spine_thickness_cm']:
            if b[name] is None: review(b['id'],'Missing calibrated '+name)
        if b['status']=='identified':
            if not valid_price(b['replacement_cost'],currency): review(b['id'],'No verified local replacement price')
            if not valid_price(b['used_value'],currency): review(b['id'],'No verified local used price')
        if b.get('tracking_review'): review(b['id'],b['tracking_review'])
        if b.get('measurement_review'): review(b['id'],b['measurement_review'])
    for i in items:
        if i not in eligible_items: review(i['id'],'Appraisal, exclusion, or verified price unavailable')
        if i['confidence']<0.9: review(i['id'],'Item identity requires review')
        if any(v is None for v in i['dimensions_cm'].values()): review(i['id'],'One or more dimensions are unmeasured')
    for name in ['floor_area_m2','wall_area_m2','shelved_wall_area_m2']:
        if packet['room'][name] is None: review('room','Missing calibrated '+name)
    for issue in packet['capture_issues']: review(issue.get('frame_ref','sweep'),issue['reason'])
    # A row's occupied horizontal intervals come from calibrated polygons, not summed stack thickness.
    by_row={}
    for b in books:
        if b.get('excluded'): continue
        interval=b.get('shelf_interval_cm')
        if interval: by_row.setdefault(b['shelf'],[]).append(interval)
    run=0
    for intervals in by_row.values():
        merged=[]
        for a,z in sorted(intervals):
            if merged and a<=merged[-1][1]: merged[-1][1]=max(z,merged[-1][1])
            else: merged.append([a,z])
        run+=sum(z-a for a,z in merged)/100
    active=[b for b in books if not b.get('excluded')]
    excluded_books=sum(1 for b in active if b['status']!='identified' or not valid_price(b['replacement_cost'],currency))
    packet['totals']=dict(book_count=len(active),books_identified=sum(b['status']=='identified' for b in active),
        books_claimant_supplied=sum(b['status']=='claimant_supplied' for b in active),
        books_visually_observed=sum(b.get('observed_in_camera',True) for b in active),
        books_unidentified=sum(b['status']=='unidentified' for b in active),
        books_needs_appraisal=sum(b['status']=='needs_appraisal' for b in active),
        shelf_run_m=round(run,4) if by_row else None,
        shelf_run_complete=all(b.get('shelf_interval_cm') for b in active) and bool(active),
        books_replacement_cost=money(rp),books_used_value=money(up),
        items_replacement_cost_low=money(i['replacement_cost']['low'] for i in eligible_items),
        items_replacement_cost_high=money(i['replacement_cost']['high'] for i in eligible_items),
        excluded_from_totals=excluded_books+sum(i not in eligible_items for i in items),
        replacement_priced_books=len(rp),used_priced_books=len(up),priced_items=len(eligible_items))
    packet['review_queue']=list({(q['ref_id'],q['reason']):q for q in queue}.values())
    return packet


def public_packet(packet):
    return recompute(copy.deepcopy(packet))
