# raylib for Dazzle

[raylib](https://www.raylib.com) 6.0 for [Dazzle](https://github.com/dazzle-lang/Dazzle), as
a module that owns what raylib hands out: the window, the audio device, and every texture,
shader, model, font and sound are values of the program's, freed when they go out of scope;
drawing happens in a frame the window begins, and its modes end as their scopes do; a load
that fails says so. Each function's doc comment names the raylib function it calls and its C
declaration.

```toml
[dependencies]
rl  = { git = "https://github.com/dazzle-lang/raylib", version = "0.6.0" }
std = { open = true }
```

0.6.0 needs Dazzle 0.7, which until its release is a `dz` built from Dazzle's `master`. On
Dazzle 0.6, use `version = "0.5.1"`; on 0.5.0, 0.4.0.

```dz
struct Game {
    pub window: rl::Window
}

on start() !-> Game {
    let mut window = rl::Window::open(800, 450, "Dazzle + raylib") or return
    window.set_target_fps(60)
    return Game{ window: window }
}

on tick(game: &mut Game) -> Flow {
    if game.window.should_close() {
        return .Stop
    }
    let d = game.window.begin_drawing()
    d.clear_background(.RAYWHITE)
    d.draw_text("Hello from Dazzle", 190, 200, 40, .DARKGRAY)
    d.draw_circle_v(rl::get_mouse_position(), 8, .MAROON)
    return .Continue
}
```

`dz build` fetches this module and raylib itself, at the commits your project's
`dazzle.lock` pins, and builds raylib from the recipe in [`dazzle.toml`](dazzle.toml) for
Windows, Linux, macOS and the web (`dz build --target web`). On Linux raylib needs the X11
and OpenGL development packages (`libx11-dev`, `libgl1-mesa-dev`, and the Xrandr,
Xinerama, Xcursor and Xi ones).

## Examples

Each folder of [`examples/`](examples) is a program of its own over this module, `rl = {
path = "../.." }`, which reads no file, so it runs from anywhere: `dz run examples/shapes`.
Each takes `--frames N`, to draw that many frames and stop, `dz run examples/shapes --
--frames 120`; CI builds every one on each system.

| Example | What it shows |
|---|---|
| [`basic_window`](examples/basic_window/src/main.dz) | a window, and text drawn in it each frame |
| [`input`](examples/input/src/main.dz) | the keyboard, the mouse and its wheel, a key's name, and text typed into a box |
| [`shapes`](examples/shapes/src/main.dz) | the 2D shapes, drawn by a function the frame is given, and rectangles and circles colliding |
| [`textures`](examples/textures/src/main.dz) | images made and edited in memory, textures of them, and a render texture drawn into outside the frame |
| [`camera_3d`](examples/camera_3d/src/main.dz) | a camera orbiting a 3D scene drawn by a function generic over `rl::Draw`, and a cube picked with a ray from the mouse |
| [`models`](examples/models/src/main.dz) | generated meshes as models, turned by quaternions and lit by the program's own shader through a uniform, for the desktop and the web |
| [`shaders`](examples/shaders/src/main.dz) | a shader of the program's own and its uniforms: their locations, an array of structs one field at a time, a uniform raylib fills under another name, and values set once, every frame and between two draws, from the keyboard |
| [`audio`](examples/audio/src/main.dz) | notes synthesized into a `Wave`, played as `Sound`s from the keyboard and the mouse, and silence where there is no audio device |

## The window, the frame and its modes

`rl::Window::open(width, height, title)` opens raylib's window, or gives an error where one is
open already or the system gives none, and the window closes when the value goes out of
scope. Flags raylib reads only as it opens one are its fourth argument:
`rl::Window::open(800, 450, "title", .{ .VSYNC_HINT, .MSAA_4X_HINT })`. What raylib does to the
window, and the frame's time, are its methods: `window.set_target_fps(60)`,
`window.frame_time()`, `window.width()`, `window.set_state(.WINDOW_TOPMOST)`,
`window.toggle_fullscreen()`, `window.set_icon(&image)`, `window.dropped_files()`; a monitor is
`window.current_monitor()` or `window.monitor(i)`, a `Monitor`, with `width()`, `name()` and
the rest.

Everything drawn is drawn in a frame, `let d = window.begin_drawing()`, which raylib shows when
`d` goes out of scope (`EndDrawing`), at the end of the tick. Its modes are begun from
it and end with their scopes, in the order they began:

```dz
let d = window.begin_drawing()
d.clear_background(.RAYWHITE)
{
    let m = d.begin_mode_3d(camera)
    m.draw_model(&model, Vec3::ZERO, 1.0, .WHITE)
    m.draw_grid(10, 1.0)
}
d.draw_fps(10, 10)
```

`begin_mode_2d`, `begin_mode_3d`, `begin_texture_mode(&target)`, `begin_shader_mode(&shader)`,
`begin_blend_mode(.ADDITIVE)`, `begin_scissor_mode(x, y, w, h)` and `begin_vr_stereo_mode`
each give a mode that draws as the frame does, and a mode may begin another. A frame and its
modes are views, so they live in a function's locals: the compiler holds a mode to the frame
it was begun in, a texture mode to its render texture and a shader mode to its shader, which
cannot be dropped while it is drawn with. Drawing into a render texture outside a frame is
`window.begin_texture_mode(&target)`.

Every drawing function is a method of `rl::Draw`, the trait the frame and its modes share and
no other type can implement: a function that draws in any of them takes `fn draw_world<view D:
rl::Draw>(d: &D)`, and one that draws in a frame alone takes `d: &rl::Frame`. raylib's own
shapes, `d.draw_rectangle_rec(…)`, and what draws a texture, a font, a model or a mesh,
`d.draw_texture(&texture, x, y, .WHITE)`, `d.draw_text_ex(&font, …)`, `d.draw_model(&model,
…)`, `d.draw_mesh(&mesh, &material, transform)`, are each one.

## What the program owns

A `Texture`, `RenderTexture`, `Shader`, `Font`, `Image`, `Mesh`, `Model`, `Material`,
`ModelAnimations`, `Wave`, `Sound`, `Music` and `AudioStream` each owns raylib's value and
frees it when it goes out of scope. Each moves and is never copied, so it is freed once:

- **A texture another owns is lent by reference.** `font.texture()` and `target.texture()`
  are a `&Texture` of the font or the render texture, which the compiler holds to it.
  `font.texture().set_filter(.BILINEAR)` filters a font's atlas.
- **A model owns its textures.** raylib's `UnloadModel` leaves the textures its file loaded,
  so `rl::Model::load` takes them, and frees them with the model. `model.set_material_texture(i,
  .ALBEDO, texture)` takes the texture too, and keeps the one it replaces until it goes.
  `material.set_texture(.ALBEDO, texture)` takes it, and frees the one it replaces.
- **A texture drawn with by raylib's shapes**, `rl::set_shapes_texture(&texture, source)`,
  gives raylib back its own before it is freed; **a shader drawn with** cannot be dropped
  while its shader mode lasts.
- **Each value keeps the window or audio device it was made for.** One that outlives it is
  left to the process's end, never freed through the window open now, which numbers its
  textures and shaders from the start again: what it holds in memory alone, a font's glyphs or
  a model's arrays, is freed whatever the window. A model or a material keeps its own copy of
  the default shader's location table, which raylib frees as the window closes.
- **The audio device** is `rl::AudioDevice::open()`, closed when it goes out of scope, with
  `set_master_volume` and the mixed processors as its methods. Declared before the sounds it
  plays, it closes after them: playing, stopping or changing a sound, music or a stream with
  no device open stops the program, as raylib would lock a mutex it has destroyed.
- **A model draws with a shader of the program's**: `model.set_shader(&shader)`, or
  `set_material_shader(i, &shader)` for one material. The model keeps its own copy of the
  shader's location table, one for each shader it is given, which raylib reads on every draw.
- **A model's meshes are views of it**, `model.mesh(i).bounding_box()` and
  `model.mesh_mut(i).gen_tangents()`; `d.draw_model_mesh(&model.mesh(i), &material,
  transform)` draws one alone. Its materials and skeleton are read by index:
  `model.material_map(i, .METALNESS).value`, `model.find_bone("Palm2.R")`,
  `model.current_pose(bone)`. An animation is found by its name, `anims.find("Run")`.
- **A sound alias and a stream are views** of their sound or music, `sound.alias()` and
  `music.stream()`, so they cannot outlive it.

## Loads that fail

Every load of a file or of memory, and every save and export, is `!-> T`: its error's `code`
is one of `rl::RaylibError`'s, and its message names the file.

```dz
let font = rl::Font::load("ui.ttf") or { e ->
    if e.code == rl::RaylibError::NotFound as u32 {
        eprintln!("{}", e.message)
    }
    return
}
```

| `RaylibError` | What failed |
|---|---|
| `NotFound` | the file is not there |
| `Unreadable` | raylib could not read it, or a shader did not compile: its log says more |
| `NoWindow` | it goes to the GPU, and no window is open |
| `NoAudioDevice` | it plays, and the audio device is not open |
| `NotWritten` | raylib could not write the file |

raylib's own loads give an empty value, its default font or its default shader instead, and
say why only in the log: a shader whose files are not there draws as if nothing were wrong.
`rl::Shader::load(vs, fs) or …` says so, and so does a model in which raylib reads no meshes.
`rl::Image::load_anim(file)` gives the image and its frame count, `(Image, usize)`.

## Indices, counts and handles

Where raylib numbers what it holds in an array, a model's meshes, materials and bones, an
animation, a glyph or a touch point, the number is a `usize`, as a `List`'s are, and so is a
count of them: `for i in 0..model.mesh_count()`. What raylib hands out to pass back is a
value of its own type, never a number to make up:

- **`UniformLocation`**: `shader.location_of("lightDir")`, `none` where the shader takes no such
  uniform, and `shader.location(.MATRIX_MVP)`. It is its shader's, and `set_value` panics for
  another shader's, which OpenGL would take as a uniform of another number. `AttribLocation`
  is a vertex attribute's, `shader.attrib_location_of(…)`.
- **`Gamepad`**: `rl::Gamepad::at(0)`, `none` from 4 on, raylib's count, with
  `is_button_down(.RIGHT_FACE_DOWN)`, `axis_movement(.LEFT_X)` and the rest.
- **`Monitor`**: `window.monitor(i)` and `window.current_monitor()`.

## raylib's types, input and math

- **raylib's enums are its parameters' types**: `rl::is_key_down(.LEFT)`,
  `d.begin_blend_mode(.ADDITIVE)`, `image.set_format(.UNCOMPRESSED_GRAYSCALE)`, and
  `rl::KeyboardKey::LEFT` where nothing says which enum. Each is an enum of the binding's own,
  written from `raylib.h` in [`core/src/enums.dz`](core/src/enums.dz) and held to its values by `dz
  test`, so it has `name()`, `from_value` and `variants()`. A function that returns a key
  returns raylib's `int`, since raylib may give a GLFW key it has no name for:
  `rl::KeyboardKey::from_value(rl::get_key_pressed() as i64)`.
- **Window flags and gestures are sets**, `#[flags]` enums: `.{ .VSYNC_HINT,
  .WINDOW_RESIZABLE }`, `window.set_state(.WINDOW_TOPMOST)`, and
  `rl::get_gesture_detected().has(.TAP)`.
- **The colours are `Color`'s**: `.RAYWHITE` where a colour is wanted, and
  `rl::Color::RAYWHITE` anywhere else.
- **Nothing of raylib's header is reached but through this module**: each type, constant and
  function a program uses is the binding's own, `rl::VrDeviceInfo`, `rl::PI`,
  `rl::RAYLIB_VERSION` among them, converted to raylib's at the call.
- **A pointer and a count are a slice**, `d.draw_line_strip(points[..], .RED)`, and what
  raylib returns in an array it allocated is a `List`, copied and freed: `image.colors()`,
  `rl::load_file_data(…)`, `rl::load_directory_files(…)`. Text raylib returns is a `String`,
  copied before its next call writes over it, a byte that is not UTF-8 read as `?`.
- **Text given to raylib is a `&str`**: a literal, a `String`, `format!(…)` or a slice of one,
  `d.draw_text(format!("score: {}", score), 10, 10, 20, .BLACK)`. C reads text to a zero byte,
  which a `&str` need not end in, so each function copies it first, and text with a zero byte
  in it stops there. What raylib keeps, the window's title, the window keeps a copy of, so any
  text is a title. A callback raylib calls with text, a file loader's or the log's, is given a
  `&str`.
- **The vectors, matrix and quaternion are `std`'s**: `Vec2`, `Vec3`, `Vec4`, `Mat4` and
  `Quat`, where raylib's header has `Vector2`, `Vector3`, `Vector4`, `Matrix` and
  `Quaternion`, so a program does its math with `std`'s methods and operators and hands the
  result to raylib as it is: `v.normalized()`, `a.cross(b)`, `v.move_towards(target, step)`,
  `Mat4::look_at(…)`, `q.slerp(r, t)`, `2.0 * v`. Matrices compose as `Mat4` does, `a * b`
  applying `b` first; raymath's `MatrixMultiply(a, b)` is `b * a`. raylib draws through
  OpenGL, so its projections are `Mat4::perspective(…, .MinusOneToOne)` and
  `orthographic(…, .MinusOneToOne)`. The vectors go to raylib as they are; a `Mat4` holds a
  column at a time and raylib's `Matrix` a row, so a matrix is copied over at the call, a
  few nanoseconds.
- **raymath is what `std`'s math does not do**, in [`core/src/math.dz`](core/src/math.dz): a
  trait for each type, `Vector2Math` to `QuaternionMath`, which needs no import, so
  `v.line_angle(end)`, `v.barycenter(a, b, c)`, `Mat4::frustum(…)`,
  `Mat4::rotation_xyz(angles)`, `q.nlerp(r, t)` and `Quat::from_euler_xyz(…)` are called as
  `std`'s own methods are, and `rl::float_equals(a, b)`. Each function `std` computes the
  same is left to `std`, and [`core/src/std_agrees_test.dz`](core/src/std_agrees_test.dz)
  holds the two alike, row by row; raymath's `MatrixDecompose` undoes a scale only when it
  is even on every axis, and `std`'s `decompose` any.
- **rcamera is `Camera3D`'s methods**, in [`core/src/camera.dz`](core/src/camera.dz):
  `camera.yaw(angle, around_target)`, `pitch`, `roll`, `move_forward(distance,
  in_world_plane)`, `forward()`, `right()`, `up_direction()`, `view_matrix()`.
- **rlgl is `rl::gl`**, in [`gl/src/gl.dz`](gl/src/gl.dz), each name without the prefix
  rlgl's C carries: `rlPushMatrix` is `rl::gl::push_matrix()`, `rlBegin(RL_TRIANGLES)`
  `rl::gl::begin(.TRIANGLES)`, `rlRenderBatch` `rl::gl::RenderBatch`. The types it shares
  with the rest of the binding are the same types, and its matrices `std`'s `Mat4`. Data goes
  in as a slice whose length is checked; a program pushes the matrix stack 28 deep at most,
  3D modes counted, since rlgl writes past its 32 unchecked. Its uniform functions take a
  `UniformLocation`. Not bound: `rlglInit`, `rlglClose` and `rlLoadExtensions`, which are the
  window's, and OpenGL 1.1's client arrays.
- **A mesh's arrays are copies to read and slices to write**: `mesh.vertices()`,
  `mesh.set_colors(colors[..])`. `rl::Mesh::from_vertices(points[..])` makes a mesh of the
  program's own, which `upload` sends to the GPU.
- **A program's own data makes raylib's values**: `rl::Image::from_colors(pixels[..], w, h)`,
  `rl::Texture::from_image(&image)`, `texture.update_colors(colors[..])`,
  `rl::Wave::from_samples(samples[..], rate, channels)` and `rl::Sound::from_wave(&wave)`.
- **Callbacks** are Dazzle functions: `rl::set_load_file_text_callback(f)` and the other file
  ones, and `rl::set_trace_log_callback(f)`, whose `va_list` a small C shim,
  [`core/c/dzraylib.c`](core/c/dzraylib.c), formats first. An audio stream's callback and processors run
  on the audio thread, so they are plain `fn`s.
- **raylib's text functions are written in Dazzle**, in [`core/src/text.dz`](core/src/text.dz):
  raylib's own write into static buffers of 1024 bytes.

## What raylib gets wrong, and the binding does not

Every function has been reviewed against raylib 6.0's source: what raylib reaches past its
memory with, the binding checks first and panics, saying why, in
[`core/src/checks.dz`](core/src/checks.dz) and at each call. Besides those checks:

- **`UnloadModel` leaves the textures `LoadModel` loaded**: a model frees them.
- **`FileCopy` gives 1 for a copy and 0 for an empty file it did not copy, and `FileMove`
  takes its success for a failure**, leaving the file where it was: `rl::file_copy` and
  `rl::file_move` are written from raylib's reads and writes.
- **`IsModelValid` reads two buffer ids past a skinned mesh's seven**: `model.is_valid()` is
  written in Dazzle. A model's drop frees the pose and bone matrices `UnloadModel` leaks.
- **`UnloadShader` while its shader is drawn with** leaves rlgl reading the table it frees: a
  shader mode holds its shader, and a dropped shader ends shader mode first.
- **`DecompressData` writes past its memory** on data that is not DEFLATE, and on any that
  comes to more than 64 MiB: `rl::decompress_data` is stb_image's reader, which raylib
  carries, and gives an error for what is not whole.
- **A TrueType font** none of whose codepoints it holds, or whose table directory runs past its
  end, is refused, where raylib's atlas read 95 glyphs of none and stb_truetype read past it.
- **Automation events** are read by the binding, not by raylib, whose reader overruns its list
  and its stack, and each is checked before it is played.

**What a file holds is trusted in five formats.** Every loader was run on junk, on half of a
real file, and on a real header over junk: a missing or malformed file gives an error in all
but IQM and VOX models and BMFont `.fnt` fonts, which raylib reads past their end, and M3D
models and XM music, on which it can loop for good. Checking those is parsing them, so load
them from files you made, not from a stranger's.

## Versions

| This module | raylib | Dazzle |
|---|---|---|
| 0.6.0 | 6.0 | 0.7 or later |
| 0.5.1 | 6.0 | 0.6 or later |
| 0.5.0 | 6.0 | 0.6 or later; changes what a program writes, below |
| 0.4.0 | 6.0 | 0.5.0 or later; changes what a program writes, below |
| 0.3.3 | 6.0 | 0.5.0 or later |
| 0.2.0 | 6.0 | 0.4.1 |

0.6.0 is 0.5.1 for Dazzle 0.7, where a program starts at `on start` and its frames are `on
tick`: the examples and the program above are written so. The binding itself is unchanged.

0.5.1 changes nothing a program writes. A `Material` or a `Model` kept past its window no
longer has raylib read the table of shader locations the window freed; `Material::default`
and posing a model want a window open; playing or changing a sound, music or a stream with no
audio device open panics, where raylib locked a mutex it had destroyed; and `decompress_data`
no longer writes past its memory.

0.5.0 changes what a program written for 0.4.0 writes, so that raylib's vectors are the
vectors of every other binding:

- **`rl::Vector2`, `rl::Vector3`, `rl::Vector4`, `rl::Matrix` and `rl::Quaternion` are
  `Vec2`, `Vec3`, `Vec4`, `Mat4` and `Quat`.** `to_vec2()`, `from_vec2()` and the rest go;
  `Vector2::zero()` is `Vec2::ZERO`, `Quaternion::identity()` `Quat::IDENTITY`.
- **What `std` has is `std`'s, by its name**: `v.angle(w)` is `v.angle_to(w)`, `reflected`
  `reflect`, `inverted` `recip`, `clamped` `clamp`, `refracted` `refract`, `projected`
  `project_onto`, `rejected` `reject_from`, `rotated_around` `rotated`, `Vector2`'s
  `cross` `perp_dot`; `m * v` is `m.transform_point(v)` and `q * v` stays; `m.inverse()`
  is a `Mat4?`; `Quaternion::between` is `Quat::from_rotation_arc`, `from_matrix`
  `from_mat4`, `to_matrix` `to_mat4`; `approx_eq` takes its tolerance, and raymath's own is
  `float_equals`. `rl::normalize`, `rl::remap` and `rl::wrap` are `f32`'s `inverse_lerp`,
  `remap` and `wrap`.
- **Three are renamed, being raymath's own and not `std`'s**: `clamped_length(min, max)` is
  `clamp_length_between`, `Quaternion::from_euler` and `to_euler` are `from_euler_xyz` and
  `to_euler_xyz` (raymath turns around x, then y, then z; `std`'s `from_euler` around z,
  then x, then y), and `lerp` on a quaternion is `lerp_components`. A scalar added to a
  vector, `v + 1.0`, is `v.add_value(1.0)`.

0.4.0 changes what a program written for 0.3.3 writes, so that the program owns what raylib
hands out, a failure is one, and there is one way to do each thing:

- **The window is a value.** `rl::init_window(w, h, title)` and `rl::close_window()` are
  `let mut window = rl::Window::open(w, h, title) or …`, and `rl::set_config_flags(flags)` its
  fourth argument. The window's functions are its methods, without `get_` and `window`:
  `window.should_close()`, `window.set_target_fps(60)`, `window.frame_time()`,
  `window.width()` for `get_screen_width()`, `window.set_title(…)`, `window.set_icon(&image)`
  for `image.set_window_icon()`, `window.handle()` for `get_window_handle()`. A monitor is a
  `Monitor`: `window.monitor(i).width()` for `get_monitor_width(i)`.
- **Drawing is the frame's.** `rl::begin_drawing()` … `rl::end_drawing()` is `let d =
  window.begin_drawing()`, and each `rl::draw_*` is `d.draw_*`. `begin_mode3_d(camera)` …
  `end_mode3_d()` is `let m = d.begin_mode_3d(camera)`, and so for each mode:
  `shader.begin()` … `end_shader_mode()` is `d.begin_shader_mode(&shader)`. `draw_line3_d`
  and the other `3_d`s are `draw_line_3d`. `model.draw(…)` is `d.draw_model(&model, …)`,
  `mesh.draw(…)` `d.draw_mesh(&mesh, …)`, `font.draw_text_ex(…)` `d.draw_text_ex(&font, …)`.
- **Textures are owned.** `rl::load_texture(f)` is `rl::Texture::load(f)`, `image.texture()`
  `rl::Texture::from_image(&image)`, `image.cubemap(l)` `rl::Texture::cubemap_from_image(&image,
  l)`, `rl::load_render_texture(w, h)` `rl::RenderTexture::load(w, h)`, and
  `unload_texture` and `unload_render_texture` are gone. `rl::set_texture_filter(t, f)` is
  `t.set_filter(f)`, `rl::update_texture(t, …)` `t.update(…)`, and so for the others;
  `target.texture` is `target.texture()`, a texture's fields its methods, `t.width()`, and
  draws take `&texture`. `Image::load_from_texture(t)` is `Image::from_texture(&t)`,
  `Image::load_from_screen()` `Image::from_screen()`, `Image::get_clipboard()`
  `Image::from_clipboard()`, an `Image?`. `rl::get_shapes_texture()` is gone.
- **Loads, saves and exports are `!-> T`**, and want an `or`: each that gave an empty value or
  a `bool` gives an error instead. `AutomationEventList::load` and `FontData::load` give an
  error where they gave `none`. `Image::load_anim(f, &mut frames)` is `Image::load_anim(f)`,
  which gives `(Image, usize)`. `rl::file_rename` and the other file functions that gave an
  `int` are `!-> void`, and `rl::file_text_find_index` gives a `usize?`.
- **The audio device is a value.** `rl::init_audio_device()` and `rl::close_audio_device()` are
  `let audio = rl::AudioDevice::open() or …`, `rl::set_master_volume(v)`
  `audio.set_master_volume(v)`, `rl::attach_audio_mixed_processor(f)`
  `audio.attach_mixed_processor(f)`. `wave.sound()` is `rl::Sound::from_wave(&wave)`.
- **Indices and counts are `usize`**: a model's, an animation's, a mesh's, a font's glyphs, a
  touch point's. `mesh.update_buffer`'s offset is one too.
- **Handles are types.** `shader.get_location(name)` is `shader.location_of(name)`, a
  `UniformLocation?`, and `shader.location(i)` gives one too; `set_value` and the rest take
  one, and so do `rl::gl::set_uniform*`. `get_location_attrib` is `attrib_location_of`. A
  gamepad is `rl::Gamepad::at(i)`: `rl::is_gamepad_button_down(0, b)` is
  `pad.is_button_down(b)`, and `rl::get_gamepad_button_pressed()` gives a `GamepadButton?`.
- **Text is a `&str`.** Each function that took a `&cstr` takes a `&str`: `s.as_cstr()` is
  `s`, and `String(text).as_cstr()` `text`. `Window::open` and `set_title` take any text, not
  a literal alone, and the file and log callbacks are given a `&str`.
- **rlgl is `rl::gl`.** Each `rl::gl_<name>` is `rl::gl::<name>`, `rl::gl_push_matrix()`
  `rl::gl::push_matrix()`, each `rl::Gl<Type>` `rl::gl::<Type>`, `rl::GlRenderBatch`
  `rl::gl::RenderBatch`, and each `rl::GL_<CONSTANT>` `rl::gl::<CONSTANT>`.

## How it is built

The binding is three modules of this repository, so that rlgl is `rl::gl` and the rest is
`rl`:

| Module | Folder | What it is |
|---|---|---|
| `raylib` | the root | what programs depend on: it has no code of its own, and its manifest exports `core`'s names as its own and makes `gl` public |
| `raylib::core` | [`core/`](core) | raylib's recipe, and all of the binding but rlgl: the types, the window, drawing, everything a program owns |
| `raylib::gl` | [`gl/`](gl) | rlgl, over `core`, whose types its signatures name and export |

A program never names `core`: `rl::core` is no name, and neither is raylib's C. What is `pub`
in `core` and not in the root's `export` list is shared with `gl` alone, and
[`tools/check_exports.py`](tools/check_exports.py), which CI runs, says what is missing from
the list or should not be in it. A name a program is meant to reach is added to the root's
`dazzle.toml`; one only `gl` uses, to the script's `INTERNAL`.

## Working on it

`dz check .` checks the three modules, and `dz test .` runs every module's tests. To review a
function, answer its `#[review]` question in the code, a type of the module's own or a safer
signature, and remove the attribute.

When raylib has a new release, change the recipe's `version`, in `core/dazzle.toml`, and run
`dz bind native --out .` in `core/`: what a person wrote is kept, functions the header added
go in `core/src/added.dz` under review, and those it changed or removed are marked for review
again. `dz bind` reads `core/src` alone, so rlgl's functions, which are `gl/`'s, are added
again as new: move what it adds of rlgl's to `gl/`, or leave it out.

## License

MIT, as Dazzle is: see [`LICENSE`](LICENSE). raylib itself is under the zlib license, and
is fetched from [its own repository](https://github.com/raysan5/raylib), not copied here.
