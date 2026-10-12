"""CPU text reading from saved pixels. No API calls or catalogue completion."""
import io
import threading
from PIL import Image
from .evidence import text_key

_engine=None
_lock=threading.Lock()


def warm_up():
    """Load the bundled OCR models before the free host accepts a sweep."""
    import io
    image=Image.new('RGB',(64,64),'white')
    image_bytes=io.BytesIO()
    image.save(image_bytes,format='PNG')
    read_text(image_bytes.getvalue())


def read_text(image_bytes, polygon=None, surface='unknown'):
    global _engine
    image=Image.open(io.BytesIO(image_bytes)).convert('RGB')
    if polygon:
        xs=[p[0]*image.width/1000 for p in polygon]
        ys=[p[1]*image.height/1000 for p in polygon]
        image=image.crop((max(0,int(min(xs))),max(0,int(min(ys))),min(image.width,int(max(xs))+1),min(image.height,int(max(ys))+1)))
        if image.width<4 or image.height<4: return []
        if surface!='cover' and image.height>image.width*2: image=image.rotate(90,expand=True)
    original_width,original_height=image.size
    image.thumbnail((1440,1440))
    sx,sy=original_width/image.width,original_height/image.height
    with _lock:
        if _engine is None:
            from rapidocr import RapidOCR
            _engine=RapidOCR(params={'EngineConfig.onnxruntime.intra_op_num_threads':1,
                'EngineConfig.onnxruntime.inter_op_num_threads':1,'Global.log_level':'warning',
                'Det.limit_side_len':640,'Det.limit_type':'max'})
        result=_engine(image)
    if result.boxes is None: return []
    return [dict(text=text,confidence=round(float(score),4),polygon=[[round(float(x)*sx,2),round(float(y)*sy,2)] for x,y in box])
            for text,score,box in zip(result.txts,result.scores,result.boxes)]


def supports_title(title, rows):
    key=text_key(title)
    if not key or key in ('the','a','book','unknown','unreadable'): return False
    # OCR lines may contain line breaks in a cover title. Low-score fragments never
    # confirm an identity, and the candidate is not fed to the text reader.
    visible=' '.join(text_key(row['text']) for row in rows if row['confidence']>=.9)
    return (' '+key+' ') in (' '+visible+' ')


def readable_text(rows):
    return ' '.join(row['text'] for row in rows if row['confidence']>=.9)
