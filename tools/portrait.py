"""A hero's portrait as an outline of points (Heroes mode): the homes the light orbits.

From a photo: the silhouette (the lit figure against the background, its largest bright region, smoothed) traced
as one ordered contour, plus the inner features (edges inside the figure: ear, eye, beard, lapel, hands), all
sampled into points with a weight (silhouette strong, features softer). Coordinates are in the photo's crop,
x right, y down, normalised so the longer side is 1.
"""
import cv2
import numpy as np


def load_gray(path, crop=None, height=900):
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(path)
    h, w = img.shape
    if crop:
        x0, y0, x1, y1 = crop
        img = img[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    s = height / img.shape[0]
    return cv2.resize(img, (int(round(img.shape[1] * s)), height), interpolation=cv2.INTER_AREA)


def silhouette(gray, blur=9, close=25, thresh=None):
    """The figure: the largest region brighter than the background, holes filled, edges smoothed. Stage photos have
    a near-black background and a dark suit just above it, so the default threshold sits just above the
    background's own level (its 99th percentile along the frame's top edge) rather than Otsu's midpoint."""
    b = cv2.GaussianBlur(gray, (0, 0), blur)
    if thresh is None:
        thresh = float(np.percentile(b[:max(4, b.shape[0] // 12)], 99)) + 4
    m = np.where(b > thresh, 255, 0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1:
        return m
    k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m = np.where(lab == k, 255, 0).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(m)
    cv2.drawContours(filled, cs, -1, 255, -1)
    return filled


def contour_points(mask, n=900):
    """The silhouette's outer contour, resampled to n points evenly spaced along it (ordered)."""
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float64)
    c = np.vstack([c, c[:1]])
    seg = np.sqrt((np.diff(c, axis=0) ** 2).sum(1))
    s = np.concatenate([[0], np.cumsum(seg)])
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])], 1)


def inner_edges(gray, mask, lo=40, hi=110, inset=6):
    """Edges inside the figure (Canny on a lightly blurred image, away from the silhouette's rim): a 0/255 image."""
    e = cv2.Canny(cv2.GaussianBlur(gray, (0, 0), 1.6), lo, hi)
    inner = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * inset + 1, 2 * inset + 1)))
    return np.where((e > 0) & (inner > 0), 255, 0).astype(np.uint8)


def feature_points(gray, mask, n=1600, lo=40, hi=110, inset=6, seed=1):
    """The inner edges, sampled."""
    ys, xs = np.nonzero(inner_edges(gray, mask, lo, hi, inset))
    if len(xs) == 0:
        return np.zeros((0, 2))
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(xs), size=min(n, len(xs)), replace=False)
    return np.stack([xs[pick], ys[pick]], 1).astype(np.float64)


def outline(path, crop=None, n_contour=900, n_features=1600, height=900):
    """-> dict(points (N, 2) normalised (longer side = 1), weight (N,), kind (N,) 0 contour / 1 feature,
    size (w, h) of the crop in the same units, mask (the silhouette, for previews))."""
    g = load_gray(path, crop, height)
    m = silhouette(g)
    c = contour_points(m, n_contour)
    f = feature_points(g, m, n_features)
    scale = 1.0 / max(g.shape)
    pts = np.vstack([c, f]) * scale
    w = np.concatenate([np.ones(len(c)), np.full(len(f), 0.55)])
    k = np.concatenate([np.zeros(len(c), int), np.ones(len(f), int)])
    return {'points': pts, 'weight': w, 'kind': k, 'size': (g.shape[1] * scale, g.shape[0] * scale), 'mask': m,
            'gray': g, 'edges': inner_edges(g, m), 'scale': scale}
