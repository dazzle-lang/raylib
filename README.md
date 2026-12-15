# raylib for Dazzle

[raylib](https://www.raylib.com) 6.0 for [Dazzle](https://github.com/dazzle-lang/Dazzle),
spelt as Dazzle spells it: `rl::draw_text` calls the header's `DrawText`, and each
function's doc comment names the one it calls and its C declaration.

```toml
[dependencies]
rl  = { git = "https://github.com/dazzle-lang/raylib", version = "0.2.0" }
std = { open = true }
```

```dz
fn main() {
    rl::init_window(800, 450, "Dazzle + raylib")
    defer rl::close_window()
    rl::set_target_fps(60)

    while !rl::window_should_close() {
        rl::begin_drawing()
        rl::clear_background(rl::RAYWHITE)
        rl::draw_text("Hello from Dazzle", 190, 200, 40, rl::DARKGRAY)
        rl::draw_circle_v(rl::get_mouse_position(), 8, rl::MAROON)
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

`dz bind` wrote the first draft from `raylib.h` (Dazzle's spec §15.2). Every function has
been reviewed since, against raylib 6.0's source, and is safe to call: what raylib reaches
past its memory with, the binding checks first and panics, saying why.

- **`Image`, `Font`, `Sound`, `Music`, `Wave`, `Shader`, `Mesh`, `Model`, `Material`,
  `ModelAnimations` and `AudioStream` are types of this module**, each owning the library's
  value and freeing it in `drop`, with their functions as methods: `rl::Image::load("hero.png")`,
  `image.flip_horizontal()`, `font.draw_text_ex(…)`, `rl::Model::from_mesh(rl::Mesh::gen_cube(1.0,
  1.0, 1.0))`. What the GPU holds is freed through the window's context, and a sound or a
  stream through the audio device, so one still in scope after `close_window` or
  `close_audio_device` is left to the process's end rather than freed through what is gone.
  A `Music` loaded from memory keeps its own copy of the data raylib streams from.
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
  [`src/checks.dz`](src/checks.dz) and at each call: the gamepads, buttons, axes and touch
  points, which raylib checks against the top alone; an image's size, its rectangles, its
  formats, a canvas, a blur and a dither; a wave's format; the counts of the meshes and
  shapes raylib makes; a material's maps, a model's meshes and an animation's frames; a
  random range; a path of more than 250 bytes, which raylib copies into 256 on Windows;
  a shader uniform's numbers; and a texture's pixels, which raylib reads without a length.
- **A pointer and a count are a slice**, `rl::draw_line_strip(points[..], rl::RED)`, and what
  raylib returns in an array it allocated is a `List`, copied and freed: `image.colors()`,
  `rl::load_file_data(…)`, `rl::load_directory_files(…)`. Text raylib returns is a `String`,
  copied before its next call writes over it, a byte that is not UTF-8 read as `?`.
- **`Vector2` and `Vector3` have operators and `std`'s math**, `a + b`, `v.normalized()`,
  `v.to_vec2()`, and `Rectangle` and `Color` a few methods, in [`src/vector.dz`](src/vector.dz),
  written by hand and tested by `dz test`.
- **A C `long` is an `i64`**, which holds it on every system: it is 32 bits on Windows and
  the web, and 64 elsewhere.

**What a file holds is trusted in five formats.** Every loader was run on junk, on half of a
real file, and on a real header over junk: a missing or malformed file gives an empty value
in all but IQM and VOX models and BMFont `.fnt` fonts, which raylib reads past their end, and
M3D models and XM music, on which it can loop for good. Checking those is parsing them, so
load them from files you made, not from a stranger's.

What is set apart is still under `#[review]`, with the reason in place of the question, and a
program that calls it does not compile. `dz check` in this folder lists them:

- raylib's text functions, `text_replace` and the rest, and its UTF-8 codepoints: a `String`
  and `std` do them, safely, and a `char` of a `str` is a codepoint;
- callbacks raylib calls from C, with a `va_list` or on the audio thread, and `mem_alloc`;
- automation events, which raylib records into a list it keeps;
- a sound alias, which must not outlive the sound it plays;
- `get_window_handle`, the system's handle, for a program's own C.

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
