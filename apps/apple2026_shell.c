/***************************************************************************
 * RockPod shell runtime helpers (Apple2026 + Harbour families).
 ***************************************************************************/

#include "apple2026_shell.h"

#include <string.h>

#include "settings.h"

#if ROCKPOD_APPLE2026_IPOD
static bool skin_is(const char *setting, const char *name)
{
    const char *base = strrchr(setting, '/');
    base = base ? base + 1 : setting;
    size_t n = strlen(name);
    return !strncmp(base, name, n) && (base[n] == '.' || base[n] == '\0');
}

enum rockpod_shell_family rockpod_shell_family(void)
{
    if (skin_is(global_settings.wps_file, "Harbour")
     || skin_is(global_settings.sbs_file, "Harbour"))
        return ROCKPOD_SHELL_HARBOUR;
    if (skin_is(global_settings.wps_file, "Apple2026")
     || skin_is(global_settings.sbs_file, "Apple2026"))
        return ROCKPOD_SHELL_APPLE2026;
    return ROCKPOD_SHELL_NONE;
}

bool apple2026_theme_selected(void)
{
    return rockpod_shell_family() != ROCKPOD_SHELL_NONE;
}

bool harbour_theme_selected(void)
{
    return rockpod_shell_family() == ROCKPOD_SHELL_HARBOUR;
}

bool apple2026_quicksettings_enabled(void)
{
    return apple2026_theme_selected();
}
#endif
