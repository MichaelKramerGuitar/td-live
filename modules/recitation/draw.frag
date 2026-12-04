// Recitation mode: the calligram (the words filling the Loog's outline), the colour-wheel headstock, the strings.
// in 0: the regular syllables (Text TOP, white)  in 1: the stressed syllables (bold, white)
// in 2: data (engine.data()): row 0 boxes (uv), 1 colour + state (1 spoken, +2 stressed), 2 life (scale, glow,
//       ring, ghost), 3 the outline's half-widths along y, 4 settings: uN uShape uHole uStr uStr2 uWheel uMint
out vec4 fragColor;

vec4 D(int row, int i) { return texelFetch(sTD2DInputs[2], ivec2(i, row), 0); }

void main() {
    vec2 uv = vUV.st;
    vec2 res = uTD2DInfos[0].res.zw;
    vec4 uN = D(4, 0), uShape = D(4, 1), uHole = D(4, 2), uStr = D(4, 3), uStr2 = D(4, 4), uWheel = D(4, 5),
         uMint = D(4, 6);
    int N = int(uN.x + 0.5), spoken = int(uN.y + 0.5);
    bool done = uN.w > 0.5;
    float t = uN.z;
    vec3 bg = vec3(6.0, 7.0, 11.0) / 255.0;
    vec3 mint = uMint.rgb;
    vec3 col = bg;
    float oa = uHole.z;                                         // how visible the outline is

    // the outline: the Loog's half-width at this height (a faint line; the words make the shape)
    if (uv.y >= uShape.x && uv.y <= uShape.y) {
        float f = (uv.y - uShape.x) / (uShape.y - uShape.x) * 255.0;
        int j = int(f);
        float hw = mix(D(3, j).r, D(3, min(j + 1, 255)).r, fract(f));
        if (hw > 0.0005) {
            float dx = abs(abs(uv.x - 0.5) - hw) * res.x;
            col += mint * oa * smoothstep(1.6, 0.0, dx);
        }
    }
    // the soundhole: a ring of empty space
    vec2 hp = (uv - uShape.zw) * res;
    col += mint * oa * 1.4 * smoothstep(1.6, 0.0, abs(length(hp) - uHole.x * res.x));

    // the strings, faint, through the words; the newest syllable's string vibrates with the note
    if (uv.y >= uStr2.x && uv.y <= uStr2.y) {
        float s01 = (uv.y - uStr2.x) / (uStr2.y - uStr2.x);
        for (int k = 0; k < 3; k++) {
            float sx = k == 0 ? uStr.x : (k == 1 ? uStr.y : uStr.z);
            bool vib = k == int(uStr.w + 0.5);
            float disp = vib ? uStr2.z * 6.0 * sin(3.14159 * s01) * sin(s01 * 60.0 + uStr2.w * 45.0) : 0.0;
            float dd = abs((uv.x - sx) * res.x - disp);
            col += vec3(0.86, 0.88, 0.86) * (0.20 + (vib ? 0.45 * uStr2.z : 0.0)) * smoothstep(1.2, 0.0, dd);
        }
    }

    // the headstock: a colour wheel gaining a wedge per syllable spoken
    vec2 dp = (uv - uWheel.xy) * res;
    float R = uWheel.z * res.y, r = length(dp);
    if (done)
        col += vec3(1.0, 0.94, 0.82) * 0.22 * exp(-pow(max(r - R * 0.7, 0.0) / (R * 0.55), 2.0));
    if (r < R && N > 0) {
        float frac = fract(atan(dp.x, dp.y) / 6.28318 + 1.0);   // 0 at the top, clockwise
        int k = min(int(frac * float(N)), N - 1);
        if (r > 0.26 * R) {
            if (k < spoken) col = mix(col, D(1, k).rgb, 0.92);
            else {
                float e = abs(fract(frac * float(N)) - 0.5) * 2.0;   // 1 at a wedge's edge
                col += mint * 0.28 * smoothstep(0.9, 1.0, e) * smoothstep(0.26 * R, 0.4 * R, r);
            }
        } else col = mix(bg, mint, done ? 0.85 : 0.35);
    }
    col += mint * 0.30 * smoothstep(1.5, 0.0, abs(r - R));
    for (int k = 0; k < 3; k++) {                                // the Loog's 3-in-line white tuner buttons
        float a = radians(200.0 + 30.0 * float(k));
        vec2 q = vec2(cos(a), -sin(a)) * R * 1.12;
        col = mix(col, vec3(0.94), (done ? 0.95 : 0.5) * smoothstep(R * 0.085, R * 0.065, length(dp - q)));
    }

    // the words
    for (int i = 0; i < N; i++) {
        vec4 box = D(0, i), c = D(1, i), life = D(2, i);
        bool isSpoken = mod(c.w, 2.0) >= 0.5;
        bool stressed = c.w >= 1.5;                               // (state = spoken 1 + stressed 2)
        if (!isSpoken && life.w <= 0.0) continue;
        vec2 ctr = (box.xy + box.zw) * 0.5;
        vec2 q = ctr + (uv - ctr) / max(life.x, 0.01);
        if (q.x < box.x || q.x > box.z || q.y < box.y || q.y > box.w) {
            if (isSpoken && life.z > 0.0) {                       // the attack's ring
                float rr = 8.0 + (1.0 - life.z) * 70.0;
                col += c.rgb * life.z * 0.8 * smoothstep(2.0, 0.0, abs(length((uv - ctr) * res) - rr));
            }
            continue;
        }
        float a = stressed ? texture(sTD2DInputs[1], q).a : texture(sTD2DInputs[0], q).a;
        vec3 ink = isSpoken ? mix(c.rgb, vec3(1.0), 0.42) * (1.0 + 0.7 * life.y) : vec3(1.0);
        col = mix(col, ink, a * (isSpoken ? 1.0 : life.w));
        if (isSpoken && life.z > 0.0) {
            float rr = 8.0 + (1.0 - life.z) * 70.0;
            col += c.rgb * life.z * 0.8 * smoothstep(2.0, 0.0, abs(length((uv - ctr) * res) - rr));
        }
    }
    fragColor = TDOutputSwizzle(vec4(col * uMint.a, 1.0));
}
