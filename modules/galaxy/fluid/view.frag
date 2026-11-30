// Fluid: what you see. Ink in water: the dye, refracted by the pings' ripples, tone-mapped so dense ink glows;
// faster water glints a little. (The key stars are drawn by marks.frag and added after.)
// in 0: dye (a = air)  in 1: wave  in 2: velocity
// Medium = harmony: the black hole bends the ink around it (a little lensing), with a dark core and a photon ring
// that flares when you play; air pockets show as clear bubbles with bright rims.
//@COMMON
out vec4 fragColor;
void main()
{
    vec2 uv = vUV.st;
    vec2 a = vec2(uMisc.y, 1.0);
    vec2 hd = (uv - uHole.xy) * a;
    float hr = length(hd) + 1e-4, R = max(uHole.z, 1e-4);
    if (uSink.y > 0.5)
        uv -= (hd / hr) / a * 0.35 * R * R / hr * smoothstep(0.4 * R, 1.2 * R, hr);
    vec2 wt = 1.0 / vec2(textureSize(sTD2DInputs[1], 0));
    float wL = texture(sTD2DInputs[1], uv - vec2(wt.x, 0)).r, wR = texture(sTD2DInputs[1], uv + vec2(wt.x, 0)).r;
    float wB = texture(sTD2DInputs[1], uv - vec2(0, wt.y)).r, wT = texture(sTD2DInputs[1], uv + vec2(0, wt.y)).r;
    vec2 n = vec2(wR - wL, wT - wB);
    vec4 s0 = texture(sTD2DInputs[0], uv + n * 0.02);
    vec3 ink = s0.rgb;
    float speed = length(texture(sTD2DInputs[2], uv).xy);
    vec3 col = 1.0 - exp(-ink * uMisc.w);
    col += vec3(0.6, 0.7, 0.9) * (0.15 * smoothstep(0.5, 3.0, speed) + 2.5 * max(0.0, n.x + n.y)) * 0.25;
    if (uSink.y > 0.5) {
        vec2 dt = 1.0 / vec2(textureSize(sTD2DInputs[0], 0));
        vec2 ga = vec2(texture(sTD2DInputs[0], uv + vec2(dt.x, 0)).a - texture(sTD2DInputs[0], uv - vec2(dt.x, 0)).a,
                       texture(sTD2DInputs[0], uv + vec2(0, dt.y)).a - texture(sTD2DInputs[0], uv - vec2(0, dt.y)).a);
        float ab = smoothstep(0.12, 0.5, s0.a);
        col = col * (1.0 - 0.75 * ab) + vec3(0.75, 0.88, 1.0) * clamp(length(ga) * 4.0, 0.0, 1.0) * 0.7;
        col *= smoothstep(0.55 * R, 0.8 * R, hr);
        col += vec3(1.0, 0.92, 0.8) * (0.08 + 0.5 * uHole.w) * exp(-pow((hr - 0.85 * R) / (0.07 * R), 2.0));
    }
    fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
