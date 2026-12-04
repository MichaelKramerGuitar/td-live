// The export add-ons, previewed in the TDlive window's monitor (never recorded). Mirrors tools/exportgraph.py.
// in 0: the monitor picture (live or a take)  in 1: the camera (live)  in 2: the title text (premultiplied)
uniform vec4 uL;    // x layout (0 off, 1 inset, 2 split, 3 ghost), y corner (0 tr, 1 tl, 2 br, 3 bl), z amount, w title on
uniform vec4 uRes;  // frame width, height; camera width, height
uniform vec4 uBox;  // the inset's picture: x, y (pixels from the top left), width, height
out vec4 fragColor;

vec3 camFill(vec2 p, vec2 box) {            // p in 0..1 inside a box (pixels): the camera scaled to fill it, cropped
    float ca = uRes.z / max(uRes.w, 1.0), ba = box.x / max(box.y, 1.0);
    vec2 q = p - 0.5;
    if (ca > ba) q.x *= ba / ca; else q.y *= ca / ba;
    return texture(sTD2DInputs[1], q + 0.5).rgb;
}

void main() {
    vec2 uv = vUV.st;
    vec2 pt = vec2(uv.x * uRes.x, (1.0 - uv.y) * uRes.y);      // pixels from the top left (like ffmpeg)
    vec3 col = texture(sTD2DInputs[0], uv).rgb;
    int L = int(uL.x + 0.5);
    bool portrait = uRes.y > uRes.x;
    float s = uL.z;
    if (L == 2) {                                             // split: visuals (centre crop) + you
        if (portrait) {
            float top = 1.0 - s;
            if (uv.y >= top) col = texture(sTD2DInputs[0], vec2(uv.x, 0.5 - 0.5 * s + (uv.y - top) / s * s)).rgb;
            else col = camFill(vec2(uv.x, uv.y / top), vec2(uRes.x, uRes.y * top));
        } else {
            if (uv.x <= s) col = texture(sTD2DInputs[0], vec2(0.5 - 0.5 * s + uv.x, uv.y)).rgb;
            else col = camFill(vec2((uv.x - s) / (1.0 - s), uv.y), vec2(uRes.x * (1.0 - s), uRes.y));
        }
    } else if (L == 1) {                                      // inset: a window with a thin light frame
        vec2 lo = uBox.xy, sz = uBox.zw;                      // (pixels from the top left; same as the export)
        float b = max(2.0, 0.004 * min(uRes.x, uRes.y));
        vec2 inner = (pt - lo) / sz;
        if (all(greaterThanEqual(pt, lo - b)) && all(lessThan(pt, lo + sz + b))) {
            if (any(lessThan(inner, vec2(0.0))) || any(greaterThan(inner, vec2(1.0)))) col = mix(col, vec3(1.0), 0.7);
            else col = camFill(vec2(inner.x, 1.0 - inner.y), sz);
        }
    } else if (L == 3) {                                      // ghost: you in grey, screened in faintly
        float g = dot(camFill(uv, uRes.xy), vec3(0.299, 0.587, 0.114));
        col = mix(col, 1.0 - (1.0 - col) * (1.0 - g), s);
    }
    if (uL.w > 0.5) {
        vec4 t = texture(sTD2DInputs[2], uv);
        col = col * (1.0 - t.a) + t.rgb;
    }
    fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
