#ifndef APPS_SCROBBLER_H
#define APPS_SCROBBLER_H

#include <stdbool.h>

#define SCROBBLER_FILE "/.scrobbler.log"

void scrobbler_init(void);
void scrobbler_flush(void);
/* Scrobbles logged since the log file was last removed by an uploader. */
int scrobbler_pending_count(void);

#endif /* APPS_SCROBBLER_H */
