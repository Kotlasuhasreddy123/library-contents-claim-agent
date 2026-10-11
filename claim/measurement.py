"""Planar metric geometry with explicit scale and frame provenance."""
import cv2
import numpy as np


def polygon_area(points):
    p=np.asarray(points,dtype=float)
    return abs(float(np.dot(p[:,0],np.roll(p[:,1],1))-np.dot(p[:,1],np.roll(p[:,0],1))))/2


def calibration(corners,width_cm,height_cm):
    p=np.asarray(corners,dtype=np.float32)
    if p.shape!=(4,2) or not np.isfinite(p).all() or not (0<width_cm<=1000 and 0<height_cm<=1000):
        raise ValueError('Four corners and positive measured reference dimensions are required')
    if polygon_area(p)<1600 or not cv2.isContourConvex(p.reshape(-1,1,2)):
        raise ValueError('Reference is too small or corners are not in clockwise order')
    sides=np.linalg.norm(p-np.roll(p,-1,axis=0),axis=1)
    if sides.min()<25 or sides.max()/sides.min()>15:
        raise ValueError('Reference perspective is too extreme')
    dst=np.float32([[0,0],[width_cm,0],[width_cm,height_cm],[0,height_cm]])
    return cv2.getPerspectiveTransform(p,dst)


def project(points,H):
    p=np.asarray(points,dtype=np.float32).reshape(-1,1,2)
    out=cv2.perspectiveTransform(p,np.asarray(H,dtype=float)).reshape(-1,2)
    if not np.isfinite(out).all() or np.abs(out).max()>100000:
        raise ValueError('Unstable metric projection')
    return out


def register(current,anchor):
    """Current pixels -> anchor pixels. Reject insufficient or nonrigid matches."""
    orb=cv2.ORB_create(nfeatures=2500)
    ka,da=orb.detectAndCompute(cv2.cvtColor(current,cv2.COLOR_BGR2GRAY),None)
    kb,db=orb.detectAndCompute(cv2.cvtColor(anchor,cv2.COLOR_BGR2GRAY),None)
    if da is None or db is None: return None
    pairs=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(da,db,k=2)
    good=[a for pair in pairs if len(pair)==2 for a,b in [pair] if a.distance<0.7*b.distance]
    if len(good)<18: return None
    a=np.float32([ka[m.queryIdx].pt for m in good]); b=np.float32([kb[m.trainIdx].pt for m in good])
    H,mask=cv2.findHomography(a,b,cv2.RANSAC,3)
    if H is None or mask.sum()<15 or mask.mean()<0.55: return None
    h,w=current.shape[:2]
    try: corners=project([[0,0],[w,0],[w,h],[0,h]],H)
    except ValueError: return None
    if not cv2.isContourConvex(corners.astype(np.float32).reshape(-1,1,2)): return None
    ratio=polygon_area(corners)/(h*w)
    return H if 0.15<ratio<8 else None


def spine_dimensions(poly,H,orientation='upright'):
    p=project(poly,H)
    w=(np.linalg.norm(p[1]-p[0])+np.linalg.norm(p[2]-p[3]))/2
    h=(np.linalg.norm(p[3]-p[0])+np.linalg.norm(p[2]-p[1]))/2
    height,thickness=(w,h) if orientation=='horizontal' else (h,w)
    if not (3<=height<=70 and 0.1<=thickness<=20): return None
    return dict(spine_height_cm=round(float(height),2),spine_thickness_cm=round(float(thickness),2),
                shelf_interval_cm=[float(p[:,0].min()),float(p[:,0].max())])


def floor_metrics(poly,H,shape):
    p=project(poly,H)/100
    if len(p)<4 or not cv2.isContourConvex(p.astype(np.float32).reshape(-1,1,2)) and shape=='rectangle':
        raise ValueError('Room floor outline is invalid')
    edges=np.linalg.norm(p-np.roll(p,-1,axis=0),axis=1)
    area=polygon_area(p)
    if not 1<area<1000: raise ValueError('Floor projection is implausible')
    length=width=None
    if len(p)==4 and shape=='rectangle':
        for i in range(4):
            a=p[(i+1)%4]-p[i]; b=p[(i+2)%4]-p[(i+1)%4]
            if abs(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)))>0.15:
                raise ValueError('Projected room is not sufficiently rectangular')
        if abs(edges[0]-edges[2])/max(edges[0],edges[2])>0.15 or abs(edges[1]-edges[3])/max(edges[1],edges[3])>0.15:
            raise ValueError('Opposite floor edges disagree')
        length,width=sorted([(edges[0]+edges[2])/2,(edges[1]+edges[3])/2],reverse=True)
    return dict(length_m=None if length is None else round(float(length),3),
                width_m=None if width is None else round(float(width),3),
                floor_area_m2=round(area,3),floor_area_sqft=round(area*10.7639104,3),
                perimeter_m=round(float(edges.sum()),3),shape=shape)


def iou(a,b):
    a=np.asarray(a); b=np.asarray(b)
    lo=np.maximum(a.min(0),b.min(0)); hi=np.minimum(a.max(0),b.max(0))
    inter=float(np.maximum(hi-lo,0).prod())
    areas=float((a.max(0)-a.min(0)).prod()+(b.max(0)-b.min(0)).prod())
    return inter/(areas-inter) if areas>inter else 0
