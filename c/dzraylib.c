#include <stdarg.h>
#include <stdio.h>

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
