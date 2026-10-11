"""Advisory capture checks. Never discard a frame or certify readable text."""
import cv2


def assess_frame(image, zone):
    height, width = image.shape[:2]
    scale = min(1.0, 640 / width)
    preview = cv2.resize(image, (max(1, round(width * scale)), max(1, round(height * scale))))
    gray = cv2.cvtColor(preview, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    dark = float((gray < 35).mean())
    bright = float((gray > 245).mean())
    warnings = []
    # Starting heuristics, not measured accuracy claims. Plain room surfaces
    # need not contain the edges expected on a book row.
    if zone != 'room' and sharpness < 35:
        warnings.append('Shelf view may be soft. Hold still and move closer while keeping overlap with the full row.')
    if dark > .55:
        warnings.append('Much of this view is dark. Add light or change the camera angle during this sweep.')
    if bright > .55:
        warnings.append('Much of this view is very bright. Change the angle to check for glare or washed-out spine text.')
    return dict(width_px=width, height_px=height, sharpness_at_640px=round(sharpness, 2),
                dark_fraction=round(dark, 3), bright_fraction=round(bright, 3),
                warnings=warnings, advisory_only=True)
