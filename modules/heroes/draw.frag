// Heroes mode: tone-map and tint the light (engine.data()).
// in 0: data, r = light (1 = the bright end), g = the fine line of the inner features
// uColour: rgb = the key's colour (morphing on a key change), a = energy
// uTone:   x brightness, y tone-map gain, z line alpha
uniform vec4 uColour;
uniform vec4 uTone;
out vec4 fragColor;

void main() {
    vec4 d = texture(sTD2DInputs[0], vUV.st);
    float k = uTone.y;
    float a = clamp(log(1.0 + k * max(d.r, 0.0)) / log(1.0 + k), 0.0, 1.0);
    float e = uColour.a;
    float g = pow(a, 1.3 - 0.5 * e);
    vec3 lit = uColour.rgb / max(max(uColour.r, uColour.g), max(uColour.b, 1e-4));   // the hue at full brightness
    vec3 col = g * lit + g * g * g * (1.0 - lit) * 0.85;                               // whitening where densest
    col *= (0.75 + 0.5 * e) * uTone.x;
    col = max(col, clamp(d.g, 0.0, 1.0) * uTone.z * (lit * 0.8 + 0.2));
    vec3 bg = vec3(6.0, 7.0, 11.0) / 255.0;
    fragColor = TDOutputSwizzle(vec4(bg + col, 1.0));
}
