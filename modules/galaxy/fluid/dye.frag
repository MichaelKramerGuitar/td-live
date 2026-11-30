// Fluid: the ink. Advected by the flow, slowly fading; the traveller pours ink in the colour of what it's playing,
// a note adds a richer drop. in 0: dye (last frame, higher resolution; a = air)  in 1: velocity (sim grid)  in 2: bed
// Medium = harmony: outside notes blow air pockets (in a) that push the ink aside and linger in thick water; the
// black hole radiates your note's colour off its horizon (strongest on your side); nothing escapes the core.
//@COMMON
out vec4 fragColor;
void main()
{
    vec2 res = vec2(textureSize(sTD2DInputs[0], 0));
    vec2 uv = gl_FragCoord.xy / res;
    vec2 vres = vec2(textureSize(sTD2DInputs[1], 0));
    vec2 v = texture(sTD2DInputs[1], uv).xy / vres;      // cells/frame -> uv/frame
    vec4 pr = texture(sTD2DInputs[0], uv - v);
    vec3 d = pr.rgb * uDye.w;
    float air = 0.0;
    vec2 t = (uv - uTrav.xy) * vec2(uMisc.y, 1.0);
    float g = exp(-dot(t, t) / (uInj.z * uInj.z * 0.5));
    d += uDye.rgb * g * (uInj.y + 2.0 * uInj.w);
    // background ink: a faint, streaky supply along the edges that the flow carries in (grey or the harmony's shade)
    float edge = smoothstep(0.05, 0.0, min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y)));
    vec2 hd = (uv - uHome.xy) * vec2(uMisc.y, 1.0);
    float streak = 0.5 + 0.5 * sin(atan(hd.y, hd.x) * 23.0 + uMisc.z * 0.4) * sin(atan(hd.y, hd.x) * 7.0 - uMisc.z * 0.23);
    d += uBg.rgb * uBg.w * edge * streak;
    if (uSink.y > 0.5) {
        float thick = smoothstep(0.0, -0.25, texture(sTD2DInputs[2], uv).r);
        vec2 vt = 1.0 / vres;                            // expanding air thins out (else bubbles grow forever)
        float dv = 0.5 * (texture(sTD2DInputs[1], uv + vec2(vt.x, 0)).x - texture(sTD2DInputs[1], uv - vec2(vt.x, 0)).x
                        + texture(sTD2DInputs[1], uv + vec2(0, vt.y)).y - texture(sTD2DInputs[1], uv - vec2(0, vt.y)).y);
        air = pr.a * mix(0.95, 0.985, thick) / (1.0 + 2.0 * max(dv, 0.0));
        air += uMed.z * g * (1.6 * uKind.z + 0.15 * uKind.y);
        d *= 1.0 - 0.05 * clamp(air, 0.0, 1.0);
        vec2 a = vec2(uMisc.y, 1.0);
        vec2 hd = (uv - uHole.xy) * a;
        float hr = length(hd) + 1e-5, R = uHole.z;
        vec2 td = normalize((uTrav.xy - uHole.xy) * a + 1e-5);
        float face = 0.3 + 0.7 * max(0.0, dot(hd / hr, td));
        d += uDye.rgb * uHole.w * 0.35 * exp(-sq((hr - R) / (0.18 * R))) * face;
        d *= mix(0.85, 1.0, smoothstep(0.55 * R, 0.9 * R, hr));
    }
    if (any(isnan(d)) || isnan(air)) { d = vec3(0.0); air = 0.0; }
    fragColor = vec4(d, air);
}
