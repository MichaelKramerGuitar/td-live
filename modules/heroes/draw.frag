// Heroes mode: the portrait's edges, the shape over them (the key's colour), the melody's comets on top.
// in 0: data (engine.data()), r = the shape's light (1 = the bright end), g = the portrait's edges (0..1)
// in 1: notes (engine.notes_data()), rgb = the comets, already in their notes' colours
// in 2: the notes blurred: near a comet, the portrait's lines take on its colour (uSeep.x: how much)
// uColour: rgb = the key's colour (morphing on a key change), a = energy
// uTone:   x brightness, y tone-map gain, z portrait alpha, w shape alpha
uniform vec4 uColour;
uniform vec4 uTone;
uniform vec4 uSeep;
out vec4 fragColor;

void main() {
    vec4 d = texture(sTD2DInputs[0], vUV.st);
    vec3 n = texture(sTD2DInputs[1], vUV.st).rgb;
    float k = uTone.y;
    float a = clamp(log(1.0 + k * max(d.r, 0.0)) / log(1.0 + k), 0.0, 1.0);
    float e = uColour.a;
    vec3 lit = uColour.rgb / max(max(uColour.r, uColour.g), max(uColour.b, 1e-4));   // the hue at full brightness
    float g = pow(a, 1.2 - 0.4 * e);
    vec3 shape = (g * lit + g * g * g * (1.0 - lit) * 0.7) * (0.6 + 0.4 * e) * uTone.w;
    vec3 near = texture(sTD2DInputs[2], vUV.st).rgb;
    float edge = clamp(d.g, 0.0, 1.0);
    vec3 portrait = edge * uTone.z * mix(vec3(0.86, 0.86, 0.9), lit, 0.3)
                  + edge * (vec3(1.0) - exp(-uSeep.x * 6.0 * max(near, vec3(0.0))));      // the melody seeps in
    vec3 melody = vec3(1.0) - exp(-1.3 * max(n, vec3(0.0)));
    vec3 col = (portrait + shape + melody * 1.15) * uTone.x;
    vec3 bg = vec3(6.0, 7.0, 11.0) / 255.0;
    fragColor = TDOutputSwizzle(vec4(bg + col, 1.0));
}
