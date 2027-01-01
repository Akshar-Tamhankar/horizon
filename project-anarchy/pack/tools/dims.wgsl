// The End and the Nether, brightened for the Project Anarchy pack (MIT). Shallows leaves both as Minecraft
// draws them, which at the default brightness is too dark to fight in. 0 on either option is Minecraft's light.
override end_light: f32 = 1.0;
override nether_light: f32 = 1.0;

fn pa_dim() -> f32 {
    return select(select(0.0, nether_light, frame.dimension == -1), end_light, frame.dimension == 1);
}

// `lit` with more ambient light on a surface of colour `surface` (texture, tint, shade and ambient occlusion).
// Black things also get a faint sheen, stronger on mobs: while the dragon lives Minecraft draws no sky, only a flat
// near black, and the dragon, endermen and wither skeletons have to stand out against it.
fn pa_ambient(lit: vec3<f32>, surface: vec3<f32>, normal: vec3<f32>, mob: bool) -> vec3<f32> {
    let k = pa_dim();
    if k <= 0.0 { return lit; }
    let up = 0.65 + 0.35 * normal.y;
    // Dark textures get more, so obsidian and blackstone keep their pattern.
    let dark = 1.0 / (1.0 + 28.0 * dot(surface, vec3<f32>(0.2126, 0.7152, 0.0722)));
    if frame.dimension == 1 {
        let gain = select(vec3<f32>(0.20, 0.18, 0.25), vec3<f32>(0.60, 0.56, 0.68), mob);
        let sheen = select(vec3<f32>(0.0050, 0.0037, 0.0084), vec3<f32>(0.0170, 0.0140, 0.0240), mob);
        return lit + (surface * (gain + 0.6 * dark) + sheen * up) * k;
    }
    let gain = select(vec3<f32>(0.33, 0.28, 0.26), vec3<f32>(0.38, 0.34, 0.32), mob);
    let sheen = select(vec3<f32>(0.0040, 0.0024, 0.0022), vec3<f32>(0.0110, 0.0085, 0.0080), mob);
    return lit + (surface * (gain + 0.6 * dark) + sheen * up) * k;
}

// The colour far things fade into, and the End's sky at the horizon.
fn pa_fog_color() -> vec3<f32> {
    let k = pa_dim();
    if frame.dimension == 1 { return frame.fog_color * (1.0 + 0.5 * k) + vec3<f32>(0.0125, 0.0072, 0.0240) * k; }
    return frame.fog_color * (1.0 + 0.35 * k) + vec3<f32>(0.0030, 0.0016, 0.0016) * k;
}

// Thinner fog at middle distance. What is wholly fogged stays so: the edge of the loaded world must not show.
fn pa_fog(p: vec3<f32>) -> f32 {
    let f = vanilla_fog(p);
    return mix(f, f * f, clamp(pa_dim(), 0.0, 1.0));
}

// The End's sky once the dragon is dead or far away (see above): violet at the horizon, darker above, with slow clouds of dust and a few stars.
fn pa_end_sky(d: vec3<f32>) -> vec3<f32> {
    let k = end_light;
    let base = pa_fog_color();
    let high = smoothstep(0.0, 0.75, abs(d.y));
    var c = mix(base, base * vec3<f32>(0.62, 0.60, 0.72), high);
    let uv = d.xz / (1.25 + abs(d.y)) * 0.42 + vec2<f32>(0.0, step(0.0, d.y) * 0.37);
    let big = textureSampleLevel(sl_field, sl_field_sampler, uv, 1.0).ab;
    let fine = textureSampleLevel(sl_field, sl_field_sampler, uv * 2.7 + 0.31, 1.0).a;
    let dust = smoothstep(0.42, 0.85, big.x * 0.75 + fine * 0.35);
    c += vec3<f32>(0.016, 0.007, 0.027) * dust * smoothstep(0.03, 0.35, abs(d.y)) * k;
    let a = abs(d); let m = max(a.x, max(a.y, a.z));
    let cell = floor(d / m * 70.0);
    let h = fract(sin(dot(cell, vec3<f32>(12.9898, 78.233, 37.719))) * 43758.547);
    let near = length(fract(d / m * 70.0) - 0.5);
    let star = step(0.9955, h) * (1.0 - smoothstep(0.18, 0.42, near)) * smoothstep(0.05, 0.3, a.y);
    return c + vec3<f32>(0.20, 0.17, 0.28) * star * k;
}
