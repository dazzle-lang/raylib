# raylib for Dazzle

[raylib](https://www.raylib.com) 6.0 for [Dazzle](https://github.com/dazzle-lang/Dazzle),
spelt as Dazzle spells it: `rl::draw_text` calls the header's `DrawText`, and each
function's doc comment names the one it calls and its C declaration.

```toml
[dependencies]
rl  = { git = "https://github.com/dazzle-lang/raylib", version = "0.3.3" }
std = { open = true }
```

0.3.0 and later need `dz` built from Dazzle's `master` of 2026-12-15 or later: their
parameters are raylib's enums, `.LEFT` and `.{ .VSYNC_HINT, .WINDOW_RESIZABLE }`,
which 0.4.1 does not have, and 0.4.1 writes C that compilers refuse for a callback with a
`char *` in its signature and for a `none` handed to one. On 0.4.1, use 0.2.0.

```dz
fn main() {
    rl::init_window(800, 450, "Dazzle + raylib")
    defer rl::close_window()
    rl::set_target_fps(60)

    while !rl::window_should_close() {
        rl::begin_drawing()
        rl::clear_background(.RAYWHITE)
        rl::draw_text("Hello from Dazzle", 190, 200, 40, .DARKGRAY)
        rl::draw_circle_v(rl::get_mouse_position(), 8, .MAROON)
        rl::end_drawing()
    }
}
```

`dz build` fetches this module and raylib itself, at the commits your project's
`dazzle.lock` pins, and builds raylib from the recipe in [`dazzle.toml`](dazzle.toml) for
Windows, Linux, macOS and the web (`dz build --target web`). On Linux raylib needs the X11
and OpenGL development packages (`libx11-dev`, `libgl1-mesa-dev`, and the Xrandr,
Xinerama, Xcursor and Xi ones).

## What is reviewed

`dz bind` wrote the first draft from `raylib.h`, `rlgl.h`, `raymath.h` and `rcamera.h`
(Dazzle's spec §15.2), all of which raylib compiles into itself. Every function has been
reviewed since, against raylib 6.0's source, and is safe to call: what raylib reaches past
its memory with, the binding checks first and panics, saying why. Every field of raylib's
structs that a C program reads or writes is reached through the binding too.

- **`Image`, `Font`, `Sound`, `Music`, `Wave`, `Shader`, `Mesh`, `Model`, `Material`,
  `ModelAnimations` and `AudioStream` are types of this module**, each owning the library's
  value and freeing it in `drop`, with their functions as methods: `rl::Image::load("hero.png")`,
  `image.flip_horizontal()`, `font.draw_text_ex(…)`, `rl::Model::from_mesh(rl::Mesh::gen_cube(1.0,
  1.0, 1.0))`. What the GPU holds is freed through the window's context, and a sound or a
  stream through the audio device, so one still in scope after `close_window` or
  `close_audio_device` is left to the process's end rather than freed through what is gone.
  A `Music` loaded from memory keeps its own copy of the data raylib streams from.
- **A model draws with a shader of the program's**: `model.set_shader(&shader)` for every
  material, `set_material_shader(i, &shader)` for one, raylib's `model.materials[i].shader =
  shader`. raylib frees neither with the model, so the model keeps its own copy of the
  shader's location table, which raylib reads on every draw: a shader freed first leaves the
  model drawing with a program that is gone, never reading freed memory. The program keeps
  its `Shader` and sets its uniforms each frame, `shader.set_value(…)`, which reach the
  model's draws. `shader.set_location(.VECTOR_VIEW, loc)` is raylib's `shader.locs[…] =
  loc`, for a uniform of another name than raylib's.
- **An animation is found by its name**: `anims.find("Run")`, and `anims.name(i)` is the
  name the file gives it.
- **The default font is read from raylib each time.** raylib loads it with the window and
  frees it with it, and falls back to it when a font does not load, so a `Font` that is the
  default keeps none of its pointers.
- **A TrueType font is built by the binding**, as raylib builds it, with two checks raylib
  lacks: a font none of whose codepoints it holds falls back to the default font, where
  raylib's atlas read 95 glyphs of none, and a file whose table directory is not a font's,
  or runs past its end, does too, where stb_truetype read it unchecked.
- **Drawing, and changing the window, need an open window**: before `init_window`, or after
  `close_window`, raylib reaches through a null batch or a null GLFW window, and the binding
  panics instead.
- **What raylib indexes, divides by or allocates with unchecked is checked**, in
  [`src/checks.dz`](src/checks.dz) and at each call: the gamepads and touch points, which
  raylib checks against the top alone; an image's size, its rectangles, its
  formats, a canvas, a blur and a dither; a wave's format; the counts of the meshes and
  shapes raylib makes; a material's maps, a model's meshes and an animation's frames; a
  random range; a path of more than 250 bytes, which raylib copies into 256 on Windows;
  a shader uniform's numbers; and a texture's pixels, which raylib reads without a length.
- **raylib's enums are its parameters' types**: `rl::is_key_down(.LEFT)`,
  `rl::begin_blend_mode(.ADDITIVE)`, `image.set_format(.UNCOMPRESSED_GRAYSCALE)`,
  and `rl::KeyboardKey::LEFT` where nothing says which enum. Each is an enum of the
  binding's own, written from `raylib.h` in [`src/enums.dz`](src/enums.dz) and held to its
  values by `dz test`, so it has `name()`, `from_value` and `variants()`. A function that
  returns one returns raylib's `int`, since raylib may give a number its enum does not name,
  a GLFW key it has no name for, and `from_value` says whether it is one:
  `rl::KeyboardKey::from_value(rl::get_key_pressed())`. A shader's uniform locations are numbers,
  as raylib's are.
- **Window flags and gestures are sets**, `#[flags]` enums: `rl::set_config_flags(.{
  .VSYNC_HINT, .WINDOW_RESIZABLE })`, `rl::set_window_state(.WINDOW_TOPMOST)`,
  and `rl::get_gesture_detected().has(.TAP)`.
- **The colours are `Color`'s**: `.RAYWHITE` where a colour is wanted, and `rl::Color::RAYWHITE`
  anywhere else.
- **Nothing of raylib's header is reached but through this module**: each type, constant
  and function a program uses is the binding's own, `rl::VrDeviceInfo`, `rl::PI`,
  `rl::RAYLIB_VERSION` among them, converted to raylib's at the call. A texture's and an
  image's format is a `PixelFormat?`, `none` for one that did not load, a camera's projection
  a `CameraProjection` and an n-patch's layout an `NPatchLayout`.
- **A pointer and a count are a slice**, `rl::draw_line_strip(points[..], .RED)`, and what
  raylib returns in an array it allocated is a `List`, copied and freed: `image.colors()`,
  `rl::load_file_data(…)`, `rl::load_directory_files(…)`. Text raylib returns is a `String`,
  copied before its next call writes over it, a byte that is not UTF-8 read as `?`.
- **raymath is the vectors', matrices' and quaternions' methods and operators**, in
  [`src/math.dz`](src/math.dz): every raymath function, named as `std`'s math names the
  same thing, each one's doc comment naming the raymath function it calls.
  `v.normalized()`, `a.cross(b)`, `v.move_towards(target, step)`, `Matrix::look_at(…)`,
  `m.inverse()`, `Quaternion::from_axis_angle(axis, angle)`, `q.slerp(r, t)`, and
  `rl::remap(…)` and `rl::wrap(…)`. Matrices compose as `std`'s `Mat4` does, `a * b`
  applying `b` first, so `translation * rotation * scaling` scales, then turns, then moves;
  raymath's `MatrixMultiply(a, b)` is `b * a`. `m * v` transforms a point, and `q * v`
  turns a vector. `to_mat4()`, `to_quat()`, `to_vec2()` and their `from_` give `std`'s
  types, and `Clamp` and `Lerp` are `f32`'s own `clamp` and `lerp`. raylib compiles
  raymath into itself, so nothing more is built, and it runs on any thread.
- **rcamera is `Camera3D`'s methods**, in [`src/camera.dz`](src/camera.dz), for a camera
  a program steers itself: `camera.yaw(angle, around_target)`, `pitch`, `roll`,
  `move_forward(distance, in_world_plane)`, `forward()`, `right()`, `view_matrix()`.
  raylib's `GetCameraUp` is `up_direction()`, since a method may not share the field `up`'s name.
- **rlgl is `rl::gl_<name>`**, in [`src/gl.dz`](src/gl.dz): `rl::gl_push_matrix()`,
  `rl::gl_begin(.TRIANGLES)`, `rl::gl_load_vertex_buffer(vertices[..], false)`. Its defines
  and enums are the binding's own enums, `GlDrawMode`, `GlMatrixMode`, `GlBlendFactor`
  among them, and where raylib's header has the same enum, `PixelFormat` or `BlendMode`,
  that one is taken. Data goes in as a slice, whose length is the size rlgl is given or is
  checked against what it reads, every mipmap level and cubemap face counted; pixels rlgl
  allocates come back as a `List`. A program pushes the matrix stack 28 deep at most, 3D
  modes counted, since rlgl writes past its 32 unchecked. `gl_set_shader` hands rlgl a copy
  of the location table that lasts, and `GlRenderBatch` owns a render batch. Not bound:
  `rlglInit`, `rlglClose` and `rlLoadExtensions`, which are the window's, and OpenGL 1.1's
  client arrays, which do nothing on the OpenGL 3.3 and WebGL raylib draws with.
- **A mesh's arrays are copies to read and slices to write**: `mesh.vertices()`,
  `mesh.set_colors(colors[..])`, each as long as the mesh has vertices, and its indices
  three to a triangle of them. `rl::Mesh::from_vertices(points[..])` makes a mesh of the
  program's own, which `upload` sends to the GPU. A write to an uploaded mesh reaches the
  GPU too, and an uploaded mesh keeps the arrays it was uploaded with.
- **A model's meshes are views of it**, `model.mesh(i).bounding_box()` and
  `model.mesh_mut(i).gen_tangents()`, and its materials and skeleton are read by index:
  `model.material_map(i, .METALNESS).value`, `model.find_bone("Palm2.R")`,
  `model.current_pose(bone)` for something held in a hand. `material.set_shader(&shader)`
  keeps the locations as a model does. An animation's keyframes are
  `anims.keyframe_pose(i, frame, bone)`.
- **A font's texture and glyphs are reachable**: `font.texture()`, the font's, to filter or
  draw, and `font.glyph(i)` and `font.rec(i)` by index, with `set_glyph` and `set_rec`.
  `rl::Font::from_data(data, padding, pack_method)` builds a font from `FontData`, an SDF
  one among them, and `Font::from_atlas` from an atlas of the program's.
- **A program's own data makes raylib's values**: `rl::Image::from_colors(pixels[..], w,
  h)`, `Image::from_data` in any `PixelFormat`, `image.data()`, `update_texture_colors`,
  and `rl::Wave::from_samples(samples[..], rate, channels)` for a sound made by the
  program. `Shader::load_fragment_from_memory(fs)` and the other one-stage loads leave the
  other stage raylib's, C's `NULL`, and `shader.location_at(i)` reaches all 32 locations.
- **A sound's and a music's stream is a view**, `music.stream()`, with its format and its
  stream processors, so music can be given an effect.
- **An `AutomationEventList` is edited** with `push`, `set_event`, `remove` and `clear`,
  each event checked as `play_automation_event` checks it.
- **What raylib 6.0 gets wrong is not inherited**: `model.is_valid()` is checked in Dazzle,
  since raylib's `IsModelValid` reads two buffer ids past a skinned mesh's seven; a model's
  drop frees the pose and bone matrices raylib's `UnloadModel` leaks; and a shader dropped
  while it is drawn with ends shader mode, where `UnloadShader` leaves rlgl reading the
  table it frees.
- `Rectangle` and `Color` have a few methods, in [`src/vector.dz`](src/vector.dz).
- **A C `long` is an `i64`**, which holds it on every system: it is 32 bits on Windows and
  the web, and 64 elsewhere.

**What a file holds is trusted in five formats.** Every loader was run on junk, on half of a
real file, and on a real header over junk: a missing or malformed file gives an empty value
in all but IQM and VOX models and BMFont `.fnt` fonts, which raylib reads past their end, and
M3D models and XM music, on which it can loop for good. Checking those is parsing them, so
load them from files you made, not from a stranger's.

Nothing is left under `#[review]`. What 0.2.0 set apart is written too:

- **raylib's text functions are written in Dazzle**, in [`src/text.dz`](src/text.dz):
  `text_replace`, `text_split`, `text_to_pascal` and the rest, and the UTF-8 codepoints,
  `load_codepoints` and `get_codepoint`. raylib's own write into static buffers of 1024
  bytes, and `TextInsert` copies from the wrong place and `TextToPascal` reads past the end
  of its text after a `_`.
- **Callbacks** are Dazzle functions: `set_load_file_text_callback(f)` and the other file
  ones, which run on the main thread, and `set_trace_log_callback(f)`, whose `va_list` a
  small C shim, [`c/dzraylib.c`](c/dzraylib.c), formats first. An audio stream's callback
  and processors run on the audio thread, so they are plain `fn`s, which may touch no plain
  static. `mem_alloc` is safe, and `mem_realloc` and `mem_free` are `unsafe`; all three,
  raylib's `calloc`, `realloc` and `free`, run on any thread.
- **Automation events** are an `AutomationEventList` of the module's own, in
  [`src/automation.dz`](src/automation.dz). `set_automation_event_list(list)` hands it to
  raylib and gives back the one it held, and `take_automation_event_list()` takes it back.
  A file is read by the binding, not by raylib, whose reader overruns its list and its stack.
  An event's type is its `kind`, since `type` is Dazzle's word. It is checked before it is
  played, because raylib indexes its keys and buttons with it unchecked.
- **A sound alias is a view of its sound**, `sound.alias()`, so it cannot outlive it.
- **`FontData` is a font's glyphs**, `FontData::load(…)`, with
  `gen_image_font_atlas(…)`. A size or padding that would make an atlas too big to allocate
  is refused, and so is a file that is not a font. `font.glyph_info(codepoint)` copies one
  glyph.
- **`get_window_handle()`** is the system's handle, for a program's own C, and null with no
  window. **`mesh.upload(dynamic)`** uploads a mesh once.

## Working on it

`dz check` lists what awaits review, and `dz test` runs the tests. To review a function,
answer its `#[review]` question in the code, a type of the module's own or a safer
signature, and remove the attribute.

When raylib has a new release, change the recipe's `version` and run `dz bind native --out .`
in this folder: what a person wrote is kept, functions the header added go in
`src/added.dz` under review, and those it changed or removed are marked for review again.

## License

MIT, as Dazzle is: see [`LICENSE`](LICENSE). raylib itself is under the zlib license, and
is fetched from [its own repository](https://github.com/raysan5/raylib), not copied here.
