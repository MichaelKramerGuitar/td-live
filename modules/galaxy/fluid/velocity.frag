// Fluid: velocity step = advect + forces + vorticity confinement + viscosity.
// in 0: velocity (last frame)  in 1: curl  in 2: bed (r = height of the harmony landscape)
// Medium = harmony (Image 2): chord tones push smoothly, tensions swirl, outside notes pop; the water is thick in
// the wells and in the black hole (the chord root), which spins and kicks its horizon when you play.
// Forces: the background current (none / a whirl around home that also stirs the local key / a stream that turns
// with the form), the creek bed (water is pushed down the bed's slopes and dragged over the shallows), and the
// traveller pushing along its heading, plus a radial burst on each note.
//@COMMON
out vec4 fragColor;
vec2 V(vec2 c) { return texture(sTD2DInputs[0], c / vec2(textureSize(sTD2DInputs[0], 0))).xy; }
void main()
{
    vec2 res = vec2(textureSize(sTD2DInputs[0], 0));
    vec2 c = gl_FragCoord.xy;
    vec2 uv = c / res;
    // advect (semi-Lagrangian)
    vec2 v = V(c - V(c));
    // vorticity confinement: keeps the swirls alive
    ivec2 p = ivec2(c);
    float cL = abs(texelFetch(sTD2DInputs[1], p - ivec2(1, 0), 0).x);
    float cR = abs(texelFetch(sTD2DInputs[1], p + ivec2(1, 0), 0).x);
    float cB = abs(texelFetch(sTD2DInputs[1], p - ivec2(0, 1), 0).x);
    float cT = abs(texelFetch(sTD2DInputs[1], p + ivec2(0, 1), 0).x);
    float cc = texelFetch(sTD2DInputs[1], p, 0).x;
    vec2 N = vec2(cR - cL, cT - cB);
    N /= length(N) + 1e-5;
    v += uMisc.x * vec2(N.y, -N.x) * cc;
    // background current
    vec2 a = vec2(uMisc.y, 1.0);                         // uv -> square units
    if (uFlow.x > 0.5 && uFlow.x < 1.5) {                // pull home: a slow whirlpool around home, a smaller one at the local key
        vec2 d = (uv - uHome.xy) * a;
        float r = length(d) + 1e-4;
        v += uFlow.y * vec2(-d.y, d.x) / r * smoothstep(0.0, 0.08, r) * exp(-r * 1.5);
        vec2 e = (uv - uHome.zw) * a;
        float q = length(e) + 1e-4;
        v += 0.6 * uFlow.y * vec2(e.y, -e.x) / q * smoothstep(0.0, 0.04, q) * exp(-q * 6.0);
    } else if (uFlow.x > 1.5) {                          // the form: one stream, turning as the chorus goes round
        v += uFlow.y * 0.4 * vec2(cos(uFlow.z), sin(uFlow.z));
    }
    // the creek bed: downhill push, drag over the shallows
    vec2 bres = vec2(textureSize(sTD2DInputs[2], 0));
    vec2 bt = 1.0 / bres;
    float hL = texture(sTD2DInputs[2], uv - vec2(bt.x, 0)).r, hR = texture(sTD2DInputs[2], uv + vec2(bt.x, 0)).r;
    float hB = texture(sTD2DInputs[2], uv - vec2(0, bt.y)).r, hT = texture(sTD2DInputs[2], uv + vec2(0, bt.y)).r;
    float h = texture(sTD2DInputs[2], uv).r;
    v -= uBed.x * vec2(hR - hL, hT - hB) * 40.0;
    v *= 1.0 - uBed.y * smoothstep(-0.2, 0.2, h);
    // the traveller pushes along its heading; a note bursts outward
    vec2 t = (uv - uTrav.xy) * a;
    float g = exp(-dot(t, t) / (uInj.z * uInj.z));
    v += uInj.x * uTrav.zw * g;
    float thick = 0.0;
    if (uSink.y > 0.5) {
        // Image 2, the medium: what your note is over the chord decides how it moves the water.
        float tl = length(t) + 1e-4;
        float gw = exp(-dot(t, t) / (4.0 * uInj.z * uInj.z));
        v += uKind.x * 1.6 * uTrav.zw * gw;                                   // chord tone: a smooth, wide push
        v += uKind.y * 3.0 * uKind.w * vec2(-t.y, t.x) / tl * g * smoothstep(0.0, 0.6 * uInj.z, tl);  // tension: a swirl
        v += uKind.z * 2.5 * t / tl * g;                                       // outside: a pop (and air, in the ink)
        // the black hole (the chord root): an accretion swirl; emission kicks the horizon round
        vec2 hd = (uv - uHole.xy) * a;
        float hr = length(hd) + 1e-4;
        float R = uHole.z;
        v += (0.5 + 2.0 * uHole.w) * vec2(-hd.y, hd.x) / hr * smoothstep(0.3 * R, R, hr) * exp(-(hr - R) / (2.5 * R));
        // thickness: heavy in the harmony's wells and inside the hole
        thick = uMed.x * (0.06 * smoothstep(0.0, -0.25, h) + 0.25 * exp(-hr * hr / (R * R)));
    } else {
        v += uInj.w * 3.0 * normalize(t + 1e-5) * g;
    }
    // viscosity (simple damping) and a safety clamp
    v *= 1.0 - clamp(uFlow.w + thick, 0.0, 0.6);
    float s = length(v);
    if (s > 6.0) v *= 6.0 / s;
    if (any(isnan(v)) || any(isinf(v))) v = vec2(0.0);   // (a bad value would spread everywhere)
    fragColor = vec4(v, 0.0, 1.0);
}
