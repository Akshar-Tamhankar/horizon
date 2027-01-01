// Wind for plants and leaves, added to Shallows for the Project Anarchy pack (MIT).
// Gusts roll over the land, and each plant flutters a little on top. The shift depends only on where a corner
// stands, so blocks next to each other move together and nothing tears. The shadow map runs the same code.
override waving: bool = true;
override wind_strength: f32 = 1.0;

fn sway_wind(at: vec2<f32>) -> vec2<f32> {
    let t = frame.time;
    let along = dot(at, vec2<f32>(0.83, 0.56));
    let across = dot(at, vec2<f32>(-0.56, 0.83));
    let gust = 0.5 + 0.5 * sin(along * 0.28 - t * 1.5 + 1.3 * sin(across * 0.11 + t * 0.23));
    let storm = 1.0 + 0.7 * frame.rain;
    let push = (0.25 + 0.75 * gust * gust) * storm;
    let flutter = vec2<f32>(sin(t * 3.1 + at.x * 1.9 + at.y * 0.7), sin(t * 2.7 + at.y * 1.7 - at.x * 0.9)) * 0.28 * storm;
    return (vec2<f32>(0.83, 0.56) * push + flutter) * wind_strength;
}

fn vertex(input: VertexInput) -> vec3<f32> {
    var p = input.position;
    let kind = input.material;
    if !waving || kind < 10u || kind > 13u || frame.dimension != 0 { return p; }
    let world = p + frame.camera_position;
    if kind == 13u {
        let w = sway_wind(world.xz + vec2<f32>(world.y * 0.6, 0.0));
        return p + vec3<f32>(w.x, w.y * 0.4, w.y) * 0.03;
    }
    // uv.y is 0 at the top of the sprite and 1 at its foot, which stays in the ground.
    var height = 1.0 - clamp(input.uv.y, 0.0, 1.0);
    if kind == 11u { height = height * 0.5; }
    if kind == 12u { height = 0.5 + height * 0.5; }
    let reach = select(0.10, 0.18, kind != 10u);
    let w = sway_wind(world.xz) * height * reach;
    return p + vec3<f32>(w.x, -0.3 * dot(w, w), w.y);
}
