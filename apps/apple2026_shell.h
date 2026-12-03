/* RockPod shell colour tokens; A26_* resolve to the active family (Apple2026 or Harbour). */
#ifndef APPS_APPLE2026_SHELL_H
#define APPS_APPLE2026_SHELL_H

#include <stdbool.h>

#include "config.h"
#include "lcd.h"

enum rockpod_shell_family
{
    ROCKPOD_SHELL_NONE = 0,
    ROCKPOD_SHELL_APPLE2026,
    ROCKPOD_SHELL_HARBOUR,
};

#if (MODEL_NUMBER == 5) || (MODEL_NUMBER == 71)

#define ROCKPOD_APPLE2026_IPOD 1
/* Full-bleed list chrome: viewport is LCD width; apply this indent to row content. */
#define A26_LIST_CONTENT_INSET 16

/* Harbour tokens from harbour docs/SPEC.md section 3; ground and hero are snapped to RGB565. */
#define HB_GROUND     LCD_RGBPACK(0x08, 0x10, 0x18) /* screen background   */
#define HB_SURFACE    LCD_RGBPACK(0x16, 0x1B, 0x22) /* cards, panels       */
#define HB_TILE       LCD_RGBPACK(0x1C, 0x1F, 0x2B) /* tiles               */
#define HB_RAISED     LCD_RGBPACK(0x22, 0x30, 0x3B) /* secondary buttons   */
#define HB_HERO       LCD_RGBPACK(0x10, 0x20, 0x28) /* hero card           */
#define HB_SELECTED   LCD_RGBPACK(0x16, 0x30, 0x2F) /* selected / on       */
#define HB_TEXT       LCD_RGBPACK(0xF2, 0xEF, 0xE9) /* primary, focus ring */
#define HB_MUTED      LCD_RGBPACK(0xA3, 0xAC, 0xB8) /* secondary text      */
#define HB_ACCENT     LCD_RGBPACK(0x7F, 0xD6, 0xC8) /* sea glass           */
#define HB_WARN       LCD_RGBPACK(0xF2, 0xB6, 0x6D) /* amber               */
#define HB_DIVIDER    LCD_RGBPACK(0x26, 0x2D, 0x36) /* hairlines, tracks   */
#define HB_TOGGLE_OFF LCD_RGBPACK(0x2A, 0x31, 0x3B)
#define HB_FOCUS_INSET 8
#define HB_FOCUS_RADIUS 7

enum rockpod_shell_family rockpod_shell_family(void);
bool apple2026_theme_selected(void);   /* true for any RockPod shell */
bool harbour_theme_selected(void);
bool apple2026_quicksettings_enabled(void);

#define ROCKPOD_SHELL_PICK(apple, harbour) \
    (harbour_theme_selected() ? (harbour) : (apple))

/* Shell background */
#define A26_SHELL_BG          ROCKPOD_SHELL_PICK(LCD_RGBPACK(255, 255, 255), HB_GROUND)
/* Primary body/header text */
#define A26_TEXT_PRIMARY      ROCKPOD_SHELL_PICK(LCD_RGBPACK(0, 0, 0), HB_TEXT)
/* Secondary metadata / support text */
#define A26_TEXT_SECONDARY    ROCKPOD_SHELL_PICK(LCD_RGBPACK(110, 110, 115), HB_MUTED)
/* Tertiary emphasis / progress fill */
#define A26_TEXT_TERTIARY     ROCKPOD_SHELL_PICK(LCD_RGBPACK(60, 60, 67), HB_MUTED)
/* Accent (Apple red / Harbour sea glass) */
#define A26_ACCENT            ROCKPOD_SHELL_PICK(LCD_RGBPACK(255, 45, 85), HB_ACCENT)
/* List separator / thin rail */
#define A26_SHELL_RAIL        ROCKPOD_SHELL_PICK(LCD_RGBPACK(198, 198, 200), HB_DIVIDER)
/* Active progress segment */
#define A26_PROGRESS_FILL     ROCKPOD_SHELL_PICK(LCD_RGBPACK(60, 60, 67), HB_ACCENT)
/* Unfilled progress track */
#define A26_PROGRESS_TRACK    ROCKPOD_SHELL_PICK(LCD_RGBPACK(229, 229, 234), HB_DIVIDER)
/* Statusbar battery remainder */
#define A26_BATTERY_REMAIN    ROCKPOD_SHELL_PICK(LCD_RGBPACK(199, 199, 204), HB_TOGGLE_OFF)
/* Splash "broken theme" panel fill */
#define A26_SPLASH_BROKEN_FILL ROCKPOD_SHELL_PICK(LCD_RGBPACK(242, 242, 246), HB_SURFACE)

#else

#define ROCKPOD_APPLE2026_IPOD 0

static inline enum rockpod_shell_family rockpod_shell_family(void)
{
    return ROCKPOD_SHELL_NONE;
}

static inline bool apple2026_theme_selected(void)
{
    return false;
}

static inline bool harbour_theme_selected(void)
{
    return false;
}

static inline bool apple2026_quicksettings_enabled(void)
{
    return false;
}

#endif

#endif /* APPS_APPLE2026_SHELL_H */
