/* timer API renames (6.15/6.16) */
#ifndef __ASSEMBLY__
#include <linux/timer.h>
#define del_timer(t) timer_delete(t)
#define del_timer_sync(t) timer_delete_sync(t)
#define from_timer(var, cb_timer, field) timer_container_of(var, cb_timer, field)
#endif
