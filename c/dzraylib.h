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

#endif
