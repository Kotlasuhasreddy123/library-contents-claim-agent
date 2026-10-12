"""Conservative fallback alignment from repeated, visible spine titles."""
import cv2
import numpy as np

from .evidence import text_key
from .measurement import polygon_area, project


def _landmarks(scene):
    by_title={}
    for detection in scene.detections:
        if detection.kind!='book':
            continue
        title=text_key(detection.title)
        visible=text_key(detection.text_visible)
        if len(title)<8 or len(title.split())<2 or title not in visible:
            continue
        by_title.setdefault(title,[]).append(np.asarray(detection.polygon,dtype=np.float32).mean(axis=0))
    # Repeated copies of one title cannot establish a unique correspondence.
    return {title:points[0] for title,points in by_title.items() if len(points)==1}


def register_by_spine_titles(current_scene,reference_scene,width,height):
    """Map current pixels to a reference view with at least two unique spine labels.

    Model title proposals are used only as geometric landmarks. This function
    does not verify any book identity or promote a title into the inventory.
    """
    current=_landmarks(current_scene)
    reference=_landmarks(reference_scene)
    shared=sorted(current.keys() & reference.keys())
    if len(shared)<2:
        return None
    src=np.float32([current[key] for key in shared])
    dst=np.float32([reference[key] for key in shared])
    if np.linalg.norm(src[0]-src[1])<25 or np.linalg.norm(dst[0]-dst[1])<25:
        return None
    matrix,inliers=cv2.estimateAffinePartial2D(src,dst,method=cv2.RANSAC,
        ransacReprojThreshold=12,maxIters=1000,confidence=.99)
    if matrix is None or inliers is None or int(inliers.sum())<2:
        return None
    scale=float(np.hypot(matrix[0,0],matrix[0,1]))
    angle=float(np.degrees(np.arctan2(matrix[1,0],matrix[0,0])))
    if not (.5<scale<2 and abs(angle)<18):
        return None
    transform=np.vstack([matrix,[0,0,1]])
    try:
        corners=project([[0,0],[width,0],[width,height],[0,height]],transform)
    except ValueError:
        return None
    if not cv2.isContourConvex(corners.astype(np.float32).reshape(-1,1,2)):
        return None
    if not .2<polygon_area(corners)/(width*height)<4:
        return None
    return transform
