#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include "raylib.h"
#include "rlgl.h"
#include "dzraylib.h"

// Set on the main thread and read on whichever thread logs, as raylib's own callback is.
static DzrlTraceLog dzrl_trace;

static void dzrl_trace_log(int level, const char *format, va_list args)
{
    char text[1024];
    vsnprintf(text, sizeof text, format, args);
    DzrlTraceLog callback = dzrl_trace;
    if (callback != NULL) callback(level, text);
}

void dzrl_set_trace_log_callback(DzrlTraceLog callback)
{
    dzrl_trace = callback;
    SetTraceLogCallback(callback != NULL ? dzrl_trace_log : NULL);
}

unsigned int dzrl_default_shader_id(void)
{
    return rlGetShaderIdDefault();
}

// Never freed nor changed once written, so a table rlgl still holds is always as it was given.
#define DZRL_TABLES 64
static int dzrl_tables[DZRL_TABLES][RL_MAX_SHADER_LOCATIONS];
static int dzrl_table_count;

int dzrl_set_shader(unsigned int id, const int *locs, int count)
{
    int table[RL_MAX_SHADER_LOCATIONS];
    for (int i = 0; i < RL_MAX_SHADER_LOCATIONS; i++) table[i] = (i < count) ? locs[i] : -1;

    int at = 0;
    while (at < dzrl_table_count && memcmp(dzrl_tables[at], table, sizeof table) != 0) at++;
    if (at == DZRL_TABLES) return 0;
    if (at == dzrl_table_count)
    {
        memcpy(dzrl_tables[at], table, sizeof table);
        dzrl_table_count++;
    }
    rlSetShader(id, dzrl_tables[at]);
    return 1;
}

// OpenGL's own, as `glad.h` has them: rlgl's header gives neither the function nor these.
#if defined(_WIN32) && !defined(_WIN64)
    #define DZRL_APIENTRY __stdcall
#else
    #define DZRL_APIENTRY
#endif
typedef void (DZRL_APIENTRY *DzrlGetTexLevelParameteriv)(unsigned int target, int level, unsigned int pname, int *params);
#define DZRL_GL_TEXTURE_2D     0x0DE1
#define DZRL_GL_TEXTURE_WIDTH  0x1000
#define DZRL_GL_TEXTURE_HEIGHT 0x1001

static int dzrl_texture_level(unsigned int id, unsigned int pname)
{
    int version = rlGetVersion();
    if (version == RL_OPENGL_ES_20 || version == RL_OPENGL_ES_30) return -1;
    void *address = rlGetProcAddress("glGetTexLevelParameteriv");
    if (address == NULL) return -1;
    // Copied rather than cast: C converts no object pointer to a function pointer.
    DzrlGetTexLevelParameteriv get;
    memcpy(&get, &address, sizeof get);
    int value = 0;
    // Bound as `rlReadTexturePixels` binds it. An id that is no 2D texture binds nothing, so
    // what is asked here is what was bound before, and what it reads there is texture 0,
    // which this leaves bound and which holds no pixels.
    rlEnableTexture(id);
    get(DZRL_GL_TEXTURE_2D, 0, pname, &value);
    rlDisableTexture();
    return value;
}

int dzrl_texture_width(unsigned int id)
{
    return dzrl_texture_level(id, DZRL_GL_TEXTURE_WIDTH);
}

int dzrl_texture_height(unsigned int id)
{
    return dzrl_texture_level(id, DZRL_GL_TEXTURE_HEIGHT);
}

void *dzrl_load_render_batch(int numBuffers, int bufferElements)
{
    rlRenderBatch *batch = (rlRenderBatch *)MemAlloc(sizeof(rlRenderBatch));
    if (batch != NULL) *batch = rlLoadRenderBatch(numBuffers, bufferElements);
    return batch;
}

void dzrl_unload_render_batch(void *batch)
{
    rlUnloadRenderBatch(*(rlRenderBatch *)batch);
    MemFree(batch);
}

// stb_image's, which raylib compiles into itself (`rtextures.c`) with raylib's allocators.
extern char *stbi_zlib_decode_noheader_malloc(const char *buffer, int len, int *outlen);

unsigned char *dzrl_inflate(const unsigned char *data, int size, int *out_size)
{
    return (unsigned char *)stbi_zlib_decode_noheader_malloc((const char *)data, size, out_size);
}
