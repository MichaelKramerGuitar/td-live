// Fluid: divergence of the velocity, plus the drain: water is allowed to enter all along the edges and leave
// at home's whirlpool, so the pressure solve makes a flow that converges on it. in 0: velocity  in 1: ink (a = air)
// Medium = harmony: tension is pressure (water wells up at the local key and flows home), the black hole's horizon
// radiates (a ring of sources, balanced at the edges) when you play, and air pockets expand.
//@COMMON
out vec4 fragColor;
void main()
{
    ivec2 p = ivec2(gl_FragCoord.xy);
    ivec2 r = textureSize(sTD2DInputs[0], 0);
    float uL = texelFetch(sTD2DInputs[0], clamp(p - ivec2(1, 0), ivec2(0), r - 1), 0).x;
    float uR = texelFetch(sTD2DInputs[0], clamp(p + ivec2(1, 0), ivec2(0), r - 1), 0).x;
    float vB = texelFetch(sTD2DInputs[0], clamp(p - ivec2(0, 1), ivec2(0), r - 1), 0).y;
    float vT = texelFetch(sTD2DInputs[0], clamp(p + ivec2(0, 1), ivec2(0), r - 1), 0).y;
    float div = 0.5 * ((uR - uL) + (vT - vB));
    // the drain: we want the flow to have divergence s = (sources along the edges) - (sink at home), with equal
    // totals Q (in cell areas per frame). The pressure solve then removes (div - s) instead of div.
    vec2 uv = (vec2(p) + 0.5) / vec2(r);
    float N = float(r.x * r.y);
    vec2 d = (uv - uHome.xy) * vec2(uMisc.y, 1.0);
    float sink = exp(-dot(d, d) / 0.002) / (3.14159 * 0.002 * N / uMisc.y);
    float edge = smoothstep(0.03, 0.0, min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y))) / (0.06 * N);
    float Q = uSink.x * 20.0;
    div -= Q * (edge - sink);
    if (uSink.y > 0.5) {
        float sA = 3.14159 * 0.004 * N / uMisc.y;
        vec2 dl = (uv - uHome.zw) * vec2(uMisc.y, 1.0);
        float src = exp(-dot(dl, dl) / 0.004) / sA, snk = exp(-dot(d, d) / 0.004) / sA;
        div -= uMed.y * 20.0 * (src - snk);
        vec2 hd = (uv - uHole.xy) * vec2(uMisc.y, 1.0);
        float R = uHole.z, w = 0.25 * uHole.z;
        float ring = exp(-pow(length(hd) - R, 2.0) / (w * w)) / (6.2832 * R * 1.7725 * w * N / uMisc.y);
        div -= uHole.w * 30.0 * (ring - edge);
        div -= uMed.z * 0.15 * clamp(texture(sTD2DInputs[1], uv).a, 0.0, 1.0);
    }
    fragColor = vec4(div, 0.0, 0.0, 1.0);
}
