"""Persist claimant identities visibly, without promoting them to camera evidence."""
from .domain import empty_price, now, public_packet
from .evidence import text_key


def register_book(session,args):
    title=str(args.get('title') or args.get('value') or '').strip()
    author=str(args.get('author') or '').strip()
    if not title or len(title)>300 or len(author)>200:
        return dict(ok=False,reason='Provide a title of 1–300 characters and an author of at most 200 characters')
    ref=str(args.get('ref_id') or '').strip()
    zone=str(args.get('zone') or session.zone)
    books=session.packet['books']
    if ref and ref not in ('current',zone):
        matches=[b for b in books if b['id']==ref and not b.get('excluded')]
        if not matches: return dict(ok=False,reason='That book ID is not in the active inventory')
    else:
        matches=[b for b in books if b.get('zone')==zone and not b.get('excluded')]
        exact=[b for b in matches if text_key(b.get('title',''))==text_key(title)]
        if len(exact)==1: matches=exact
        if len(matches)>1:
            return dict(ok=False,reason='More than one book is in this row. Click Name this beside the right book, then save its title.',
                choices=[dict(id=b['id'],title=b.get('title','')) for b in matches])
    created=not matches
    if created:
        if not session.last or not (session.path/session.last).is_file():
            return dict(ok=False,reason='No camera frame has been saved yet. Hold the book in view first.')
        line=dict(id='b'+str(len(books)+1).zfill(4),zone=zone,shelf=zone,
            position=1+sum(b.get('zone')==zone for b in books),frame_ref=session.last,
            polygon_px=[],anchor_polygon=[],observations=[],excluded=False,
            geometry_method='claimant_statement',observed_in_camera=False,
            title='',author='',publisher='',edition='',isbn='',text_visible='',orientation='unknown',
            spine_height_cm=None,spine_thickness_cm=None,id_confidence=0,evidence_verified=False,
            rare_reason='',replacement_cost=empty_price(),used_value=empty_price(True))
        books.append(line)
    else: line=matches[0]
    previous=dict(title=line.get('title',''),author=line.get('author',''),status=line.get('status',''))
    already_verified=line.get('evidence_verified') and text_key(line.get('title',''))==text_key(title)
    line['claimant_title']=title
    if author: line['claimant_author']=author
    line['claimant_statement_at']=now()
    if not already_verified:
        if line.get('evidence_verified'):
            line['previous_visual_identity']=previous
        line.update(title=title,author=author,status='needs_appraisal' if line.get('rare_reason') else 'claimant_supplied',identity_source='claimant_statement',
            evidence_verified=False,id_confidence=0,replacement_cost=empty_price(),used_value=empty_price(True),
            tracking_review='Title supplied by claimant; camera verification pending')
    session.packet['corrections'].append(dict(recorded_at=now(),action='register_book',ref_id=line['id'],
        title=title,author=author,created=created,source='claimant_statement',frame_ref=line['frame_ref'],previous=previous))
    session.save()
    return dict(ok=True,saved=True,id=line['id'],title=line['title'],author=line.get('author',''),
        status=line['status'],visually_verified=bool(line.get('evidence_verified')),
        message=('Saved '+line['id']+': '+line['title']+'. '+('Camera text already verified.' if already_verified else 'You supplied this title; camera verification is pending.')))


def inventory_result(session):
    packet=public_packet(session.packet)
    return dict(book_count=packet['totals']['book_count'],
        books=[dict(id=b['id'],title=b['title'],status=b['status'],source=b.get('identity_source','camera'))
               for b in packet['books'] if not b.get('excluded')],review_queue=packet['review_queue'][-8:])
