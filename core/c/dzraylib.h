// What the Dazzle binding needs of C that raylib's header cannot give it. raylib hands its
// trace log callback a `va_list`, which Dazzle has no type for, so this formats each message
// and hands the binding its text (`set_trace_log_callback`).
#ifndef DZRAYLIB_H
#define DZRAYLIB_H

typedef void (*DzrlTraceLog)(int level, const char *text);

// Sets raylib's trace log callback to one that formats each message, cut at 1023 bytes, and
// calls `callback` with it; NULL gives raylib back its own printing.
void dzrl_set_trace_log_callback(DzrlTraceLog callback);

// The default shader's id, which raylib.h does not give: a shader that failed to load is
// it, and shares its location table (`Shader::set_location`).
unsigned int dzrl_default_shader_id(void);

// rlgl's `rlSetShader` keeps the location table it is given and reads it on every draw
// until another shader is set, which may be long after the call. This hands it a copy that
// lives as long as the program: the first `count` of `locs`, the rest of rlgl's 32 left -1.
// Equal tables share one copy, and a program has 64 different ones at most: 0 past them.
int dzrl_set_shader(unsigned int id, const int *locs, int count);

// The width and height of a 2D texture's first level as OpenGL has them, which
// `rlReadTexturePixels` writes whole into a buffer it sizes from the sizes it is given;
// -1 where OpenGL has no `glGetTexLevelParameteriv` to ask, OpenGL ES.
int dzrl_texture_width(unsigned int id);
int dzrl_texture_height(unsigned int id);

// A render batch of rlgl's (`rlLoadRenderBatch`) in memory of its own, whose address rlgl
// keeps once it is active; null where there is no room. Unloaded and freed by the second.
void *dzrl_load_render_batch(int numBuffers, int bufferElements);
void dzrl_unload_render_batch(void *batch);

// `size` bytes of DEFLATE data decompressed into memory `MemFree` frees, and how many there
// are; null where the data is not whole and valid. By stb_image, which raylib carries and
// which checks what it reads: raylib's `DecompressData` writes past its buffers on data that
// is not DEFLATE, and on any that comes to more than 64 MiB.
unsigned char *dzrl_inflate(const unsigned char *data, int size, int *out_size);

#endif
