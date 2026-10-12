"""Validate visual proposals independently of the model's confidence score."""
import math
import re
import cv2
import numpy as np


def text_key(value):
    return re.sub(r'\W+', ' ', value.casefold()).strip()


def valid_points(points, minimum=4, maximum=4):
    if not minimum <= len(points) <= maximum:
        return False
    return all(len(p)==2 and all(math.isfinite(v) and 0<=v<=1000 for v in p) for p in points)


def valid_quad(points):
    if not valid_points(points): return False
    polygon=np.asarray(points,dtype=np.float32).reshape(-1,1,2)
    return cv2.isContourConvex(polygon) and cv2.contourArea(polygon)>=2


def sanitize_scene(scene):
    accepted=[]
    for detection in scene.detections:
        if detection.rare_reason.strip().casefold() in ('none','null','n/a','unknown','not applicable'):
            detection.rare_reason=''
        if valid_quad(detection.polygon): accepted.append(detection)
        else: scene.capture_issues.append('Invalid detection geometry was discarded; retain this view for review')
    scene.detections=accepted
    for field,minimum,maximum in [('floor_polygon',4,40),('wall_vertical',2,2),('shelving_polygon',4,4)]:
        points=getattr(scene,field)
        if points and not valid_points(points,minimum,maximum):
            setattr(scene,field,[])
            scene.capture_issues.append('Invalid '+field+' was discarded; measurement remains unknown')
    return scene


def agree_title(proposed, readback, visible, confidence):
    key=text_key(proposed)
    return bool(key and key not in ('the','a','book','unknown','unreadable') and
                key==text_key(readback) and key in text_key(visible) and confidence>=.9)
