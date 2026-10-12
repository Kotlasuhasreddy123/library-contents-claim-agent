"""Compare one frozen system packet with independently collected ground truth.

Never feed this ground truth file to the recognition or measurement stages.
Run: python scripts/evaluate.py data/SWEEP/claim_packet.json ground_truth.json
"""
import json
import sys
from pathlib import Path


def relative(pred,true):
    if pred is None or not isinstance(true,(int,float)) or true<=0: return None
    return abs(pred-true)/true


def evaluate(p,gt):
    metrics={}; books={b['id']:b for b in p['books'] if not b.get('excluded') and b.get('observed_in_camera',True)}
    n=gt.get('book_count'); count=p['totals'].get('books_visually_observed',p['totals']['book_count'])
    e=relative(count,n);metrics['book_count']=dict(system=count,truth=n,error=e,pass_bar=.05,passed=e<=.05 if e is not None else None)
    titles=gt.get('titles',[]);legible=[t for t in titles if t.get('human_legible') is True]
    correct=0; wrong=0; confident=0; matched=set()
    for t in legible:
        b=books.get(t.get('system_id'))
        if b: matched.add(b['id'])
        if b and b['id_confidence']>=.9 and b['title']:
            confident+=1
            if b['title'].strip().casefold() in {x.strip().casefold() for x in [t.get('title','')]+t.get('accepted_titles',[])}:correct+=1
            else:wrong+=1
    # Confident predictions without a ground-truth mapping are exposed, not silently omitted.
    unmapped=[b['id'] for b in books.values() if b['id_confidence']>=.9 and b['title'] and b['id'] not in matched]
    recall=correct/len(legible) if legible else None
    wrong_rate=wrong/confident if confident else None
    metrics['title_identification']=dict(correct=correct,human_legible=len(legible),recall=recall,
        confident_wrong=wrong,confident_predictions=confident,confident_wrong_rate=wrong_rate,
        unmapped_confident_predictions=unmapped,passed=(recall>=.7 and wrong_rate is not None and wrong_rate<=.03 and not unmapped) if recall is not None else None,
        definition='Wrong rate is wrong / confident predictions. Unmapped confident predictions prevent a pass.')
    samples=gt.get('spines',[]);errors=[];unknown=[]
    for t in samples:
        b=books.get(t.get('system_id'),{})
        for axis in ('spine_height_cm','spine_thickness_cm'):
            error=relative(b.get(axis),t.get(axis))
            if error is None:unknown.append(dict(ref=t.get('system_id'),axis=axis))
            else:errors.append(dict(ref=t.get('system_id'),axis=axis,error=error))
    metrics['spine_dimensions']=dict(sample=len(samples),errors=errors,unknown=unknown,
        passed=len(samples)>=20 and not unknown and all(e['error']<=.15 for e in errors),
        definition='Conservative interpretation: both axes of every sampled spine within 15 percent.')
    samples=gt.get('prices',[]);errors=[];unknown=[]
    for t in samples:
        b=books.get(t.get('system_id'),{});kind=t.get('kind','replacement_cost');price=b.get(kind,{})
        error=relative(price.get('amount'),t.get('amount'))
        consistent=(price.get('currency')==t.get('currency') and price.get('condition_assumed')==t.get('condition_assumed') and t.get('same_source_type') is True)
        if error is None or not consistent: unknown.append(dict(ref=t.get('system_id'),kind=kind,reason='Price absent, currency or condition mismatch, or source type unconfirmed'))
        else:errors.append(dict(ref=t.get('system_id'),kind=kind,error=error))
    metrics['book_prices']=dict(sample=len(samples),errors=errors,unknown=unknown,
        passed=len(samples)>=15 and not unknown and all(e['error']<=.25 for e in errors))
    items={i['id']:i for i in p['items'] if not i.get('excluded')};truth_items=gt.get('items',[])
    found=sum(1 for t in truth_items if t.get('system_id') in items and items[t['system_id']]['category'].strip().casefold()==t.get('category','').strip().casefold())
    mapped={t.get('system_id') for t in truth_items};extra=[i for i in items if i not in mapped]
    recall=found/len(truth_items) if truth_items else None
    metrics['non_book_items']=dict(correctly_categorized=found,true_items=len(truth_items),recall=recall,
        extra_predictions=extra,passed=recall>=.8 if recall is not None else None)
    for kind,bar in [('floor_area_m2',.1),('wall_area_m2',.15)]:
        truth=gt.get('room',{}).get(kind);pred=p['room'].get(kind);error=relative(pred,truth)
        metrics[kind]=dict(system=pred,truth=truth,error=error,pass_bar=bar,passed=error<=bar if error is not None else None)
    latency=next((s['seconds'] for s in reversed(p['stage_log']) if s['stage']=='time_to_packet'),None)
    metrics['time_to_packet']=dict(seconds=latency,passed=latency<300 if latency is not None else None)
    capture=dict(minimum_books=(n>=60) if isinstance(n,int) else None,
        minimum_shelving_units=(gt.get('shelving_units') or 0)>=2,minimum_other_items=len(truth_items)>=8,
        enclosed_room=gt.get('enclosed_room') is True,permission=gt.get('permission_obtained') is True)
    return dict(sweep_id=p['sweep']['id'],capture_requirements=capture,metrics=metrics,
        all_bars_passed=all(m['passed'] is True for m in metrics.values()) and all(capture.values()))


if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('Usage: python scripts/evaluate.py packet.json ground_truth.json')
    p=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'));gt=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
    result=evaluate(p,gt)
    target=Path(sys.argv[1]).with_name('evaluation.json')
    target.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
