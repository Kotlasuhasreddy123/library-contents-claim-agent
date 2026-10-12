"""A readable report built only from the computed packet."""
import html
import json


def report(packet):
    esc=lambda value: html.escape(str(value))
    show=lambda v: 'Unknown' if v is None or v=='' else esc(v)
    def price(p,field='amount'):
        if p.get(field) is None: return 'No verified price'
        link='<a href="'+esc(p.get('url',''))+'">'+esc(p.get('source',''))+'</a>'
        converted=(' · Converted from '+show(p.get('original_amount'))+' '+esc(p.get('original_currency',''))+' at rate '+show(p.get('fx_rate'))+' dated '+esc(p.get('fx_date',''))) if p.get('converted') else ''
        return show(p[field])+' '+esc(p.get('currency',''))+' · '+link+' · '+esc(p.get('retrieved_at',''))+' · '+esc(p.get('condition_assumed',''))+converted
    def frame(ref): return '<a href="'+esc(ref)+'">Frame</a>' if ref else 'Unknown'
    books=''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in [esc(b['id']),esc(b['shelf']),show(b['title'])+'<br>'+esc(b['author']),esc(b['status'])+'<br>'+esc(b.get('identity_source','camera'))+('<br>Claimant title: '+esc(b['claimant_title']) if b.get('claimant_title') else ''),show(b['spine_height_cm'])+' × '+show(b['spine_thickness_cm']),price(b['replacement_cost']),price(b['used_value']),frame(b['frame_ref'])])+'</tr>' for b in packet['books'])
    items=''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in [esc(i['id']),esc(i['category']),esc(i['description']),esc(i['status']),show(i['dimensions_cm']['w'])+' × '+show(i['dimensions_cm']['h'])+' × '+show(i['dimensions_cm']['d']),price(i['replacement_cost'],'low')+'<br>Upper: '+show(i['replacement_cost']['high']),frame(i['frame_ref'])])+'</tr>' for i in packet['items'])
    review=''.join('<li><strong>'+esc(q['ref_id'])+'</strong> '+esc(q['reason'])+'</li>' for q in packet['review_queue'])
    totals=''.join('<tr><th>'+esc(k.replace('_',' '))+'</th><td>'+show(v)+'</td></tr>' for k,v in packet['totals'].items())
    room=''.join('<tr><th>'+esc(k.replace('_',' '))+'</th><td>'+show(v)+'</td></tr>' for k,v in packet['room'].items() if k not in ['evidence'])
    stages=''.join('<tr><td>'+esc(s.get('stage',''))+'</td><td>'+show(s.get('seconds'))+'</td><td>'+esc(s.get('status',''))+'</td></tr>' for s in packet['stage_log'])
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Library contents claim packet</title>
<style>body{{font:15px/1.5 system-ui;margin:36px;color:#202831}}h1,h2{{color:#111}}table{{border-collapse:collapse;width:100%;margin:14px 0 25px}}th,td{{padding:9px;border:1px solid #d9d9d9;text-align:left;vertical-align:top}}th{{background:#eaf0f5}}tr:nth-child(even){{background:#f8fafc}}a{{color:#185680}}td{{overflow-wrap:anywhere}}@media print{{body{{margin:0;font-size:9pt}}thead{{display:table-header-group}}tr{{break-inside:avoid}}}}</style>
<h1>Library contents claim packet</h1><p>Sweep {esc(packet['sweep']['id'])} · {esc(packet['sweep']['captured_at'])} · {esc(packet['sweep']['country'])} · {esc(packet['sweep']['currency'])} · {esc(packet['status'])}</p>
<p>Evidence-based contents valuation for human review. Totals cover only verified priced lines. Unmeasured and unpriced entries remain visible; these totals do not represent the value of all contents or an approved payment.</p>
<h2>Totals</h2><table>{totals}</table><h2>Room measurements</h2><table>{room}</table>
<h2>Books</h2><table><thead><tr><th>ID</th><th>Shelf</th><th>Title and author</th><th>Status</th><th>Spine cm</th><th>Replacement</th><th>Used</th><th>Evidence</th></tr></thead><tbody>{books}</tbody></table>
<h2>Other contents</h2><table><thead><tr><th>ID</th><th>Category</th><th>Description</th><th>Status</th><th>Dimensions cm</th><th>Replacement range</th><th>Evidence</th></tr></thead><tbody>{items}</tbody></table>
<h2>Review queue</h2><ul>{review}</ul><h2>Assumptions</h2><ul>{''.join('<li>'+esc(a)+'</li>' for a in packet['assumptions'])}</ul>
<h2>Stage latency</h2><table><tr><th>Stage</th><th>Seconds</th><th>Status</th></tr>{stages}</table>
<p>Recorded API cost USD: {show(packet['telemetry']['cost_usd'])}. {esc(packet['telemetry']['billing_basis'])}</p>
<details><summary>Room evidence</summary><pre>{esc(json.dumps(packet['room']['evidence'],indent=2))}</pre></details>
</html>'''
