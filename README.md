# raylib for Dazzle

[raylib](https://www.raylib.com) 6.0 for [Dazzle](https://github.com/dazzle-lang/Dazzle),
spelt as Dazzle spells it: `rl::draw_text` calls the header's `DrawText`, and each
function's doc comment names the one it calls and its C declaration.

```toml
[dependencies]
rl  = { git = "https://github.com/dazzle-lang/raylib", version = "0.1.0" }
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

`dz bind` wrote the first draft from `raylib.h` (Dazzle's spec §15.2). What a person has
reviewed since:

- **`Image`, `Font`, `Sound`, `Music`, `Wave` and `Shader` are types of this module**, each
  owning the library's value and freeing it in `drop`, with their functions as methods:
  `rl::Image::load("hero.png")`, `image.flip_horizontal()`, `font.draw_text_ex(…)`. A font
  and a shader are freed through the window's GL context, and a sound and a music stream
  through the audio device, so one still in scope after `close_window` or
  `close_audio_device` is left to the process's end rather than freed through what is gone.
- **`Vector2` and `Vector3` have operators and `std`'s math**, `a + b`, `v.normalized()`,
  `v.to_vec2()`, and `Rectangle` and `Color` a few methods, in [`src/vector.dz`](src/vector.dz),
  written by hand and tested by `dz test`.
- **A C `long` is an `i64`**, which holds it on every system: it is 32 bits on Windows and
  the web, and 64 elsewhere.

What is not reviewed is still under `#[review]`, and a program that calls it does not
compile. `dz check` in this folder lists every one, with what it asks: pointers to an
unknown number of values, and the types that hold them, `Mesh`, `Model`, `Material`, the
audio stream, and a sound alias, which must not outlive the sound it shares samples with.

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
