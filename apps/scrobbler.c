/* Rockpod core Last.fm logger: appends finished tracks to /.scrobbler.log
 * (Audioscrobbler portable player format) so no plugin export step is needed.
 * Licensed under the GNU GPL v2 or later. */

#include <stdio.h>
#include <string.h>

#include "config.h"
#include "appevents.h"
#include "audio.h"
#include "file.h"
#include "kernel.h"
#include "metadata.h"
#include "mutex.h"
#include "rbpaths.h"
#include "settings.h"
#include "timefuncs.h"
#include "version.h"
#include "misc.h"
#include "playback.h"
#include "scrobbler.h"

#define SCROBBLER_MIN_LENGTH_MS   (30 * 1000)
#define SCROBBLER_MAX_REQUIRED_MS (240 * 1000)
#define SCROBBLER_BUFSZ 4096
#define SCROBBLER_ENTRY_MAX 768

static char scrobbler_buf[SCROBBLER_BUFSZ];
static size_t scrobbler_used;
static int scrobbler_buffered;
static struct mutex scrobbler_mtx;

static void copy_field(char *dst, size_t dstsz, const char *src)
{
    size_t i = 0;
    if (src)
    {
        for (; *src && i + 1 < dstsz; src++)
            dst[i++] = (*src == '\t' || *src == '\n' || *src == '\r') ? ' ' : *src;
    }
    dst[i] = '\0';
}

static void scrobbler_write_locked(void)
{
    if (scrobbler_used == 0)
        return;

    bool fresh = !file_exists(SCROBBLER_FILE);
    int fd = open(SCROBBLER_FILE, O_WRONLY | O_CREAT | O_APPEND, 0666);
    if (fd < 0)
        return;

    if (fresh)
    {
        fdprintf(fd, "#AUDIOSCROBBLER/1.1\n#TZ/UNKNOWN\n"
                     "#CLIENT/Rockpod " TARGET_NAME " %s\n", rbversion);
    }

    if (write(fd, scrobbler_buf, scrobbler_used) == (ssize_t)scrobbler_used)
    {
        scrobbler_used = 0;
        scrobbler_buffered = 0;
    }
    close(fd);
}

void scrobbler_flush(void)
{
    mutex_lock(&scrobbler_mtx);
    scrobbler_write_locked();
    mutex_unlock(&scrobbler_mtx);
}

static bool scrobbler_listened(const struct mp3entry *id3)
{
    unsigned long need = id3->length / 2;
    if (need > SCROBBLER_MAX_REQUIRED_MS)
        need = SCROBBLER_MAX_REQUIRED_MS;
    return id3->elapsed >= need;
}

static void scrobbler_track_finish(unsigned short id, void *ev_data)
{
    (void)id;
    struct mp3entry *id3 = ((struct track_event *)ev_data)->id3;

    if (!global_settings.audioscrobbler || !id3)
        return;
    if (id3->length < SCROBBLER_MIN_LENGTH_MS || !scrobbler_listened(id3))
        return;

#if CONFIG_RTC
    unsigned long started = mktime(get_time()) - id3->elapsed / 1000;
#else
    unsigned long started = 0;
#endif

    static char artist[160], album[160], title[200];
    const char *name = id3->title;
    if (!name || !*name)
    {
        name = strrchr(id3->path, '/');
        name = name ? name + 1 : id3->path;
    }
    copy_field(artist, sizeof(artist), id3->artist ? id3->artist : id3->albumartist);
    if (!artist[0])
        return; /* Last.fm rejects scrobbles without an artist. */
    copy_field(album, sizeof(album), id3->album);
    copy_field(title, sizeof(title), name);

    mutex_lock(&scrobbler_mtx);
    if (scrobbler_used + SCROBBLER_ENTRY_MAX > SCROBBLER_BUFSZ)
        scrobbler_write_locked();
    if (scrobbler_used + SCROBBLER_ENTRY_MAX <= SCROBBLER_BUFSZ)
    {
        char tracknum[12] = "";
        if (id3->tracknum > 0)
            snprintf(tracknum, sizeof(tracknum), "%d", id3->tracknum);
        int n = snprintf(scrobbler_buf + scrobbler_used,
                         SCROBBLER_BUFSZ - scrobbler_used,
                         "%s\t%s\t%s\t%s\t%lu\tL\t%lu\t%s\n",
                         artist, album, title, tracknum,
                         (unsigned long)(id3->length / 1000), started,
                         id3->mb_track_id ? id3->mb_track_id : "");
        if (n > 0 && scrobbler_used + n < SCROBBLER_BUFSZ)
        {
            scrobbler_used += n;
            scrobbler_buffered++;
        }
    }
    mutex_unlock(&scrobbler_mtx);
}

int scrobbler_pending_count(void)
{
    int total = 0;
    mutex_lock(&scrobbler_mtx);
    int fd = open(SCROBBLER_FILE, O_RDONLY);
    if (fd >= 0)
    {
        static char line[SCROBBLER_ENTRY_MAX];
        while (read_line(fd, line, sizeof(line)) > 0)
        {
            if (line[0] != '#' && line[0] != '\0')
                total++;
        }
        close(fd);
    }
    total += scrobbler_buffered;
    mutex_unlock(&scrobbler_mtx);
    return total;
}

void scrobbler_init(void)
{
    mutex_init(&scrobbler_mtx);
    add_event(PLAYBACK_EVENT_TRACK_FINISH, scrobbler_track_finish);
}
