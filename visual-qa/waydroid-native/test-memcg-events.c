#include <assert.h>
#include <string.h>
#include "memcg-events.h"
static int parse(const char*s,struct wd_mem_events*r){return wd_parse_events(s,(unsigned)strlen(s),r);}
int main(void){
 struct wd_mem_events initial,cur;
 assert(!parse("low 0\nhigh 4\nmax 3\noom 2\noom_kill 1\noom_group_kill 1\n",&initial));
 assert(initial.high==4&&initial.max==3&&initial.oom==2&&initial.oom_kill==1);
 assert(wd_event_delta(initial,initial)==WD_MEM_NONE);
 cur=initial;cur.high++;assert(wd_event_delta(initial,cur)==WD_MEM_HIGH);
 cur=initial;cur.max++;assert(wd_event_delta(initial,cur)==WD_MEM_CRITICAL);
 cur=initial;cur.oom++;assert(wd_event_delta(initial,cur)==WD_MEM_CRITICAL);
 cur=initial;cur.oom_kill++;assert(wd_event_delta(initial,cur)==WD_MEM_NONE);
 cur.high++;assert(wd_event_delta(initial,cur)==WD_MEM_HIGH);
 cur.max++;assert(wd_event_delta(initial,cur)==WD_MEM_CRITICAL);
 cur=initial;cur.high++;cur.max++;assert(wd_event_delta(initial,cur)==WD_MEM_CRITICAL);
 cur=initial;cur.max--;assert(wd_event_delta(initial,cur)==WD_MEM_INVALID);
 assert(!parse("oom 2\nmax 3\nhigh 4\noom_kill 1\n",&cur));
 assert(parse("high 4\nmax 3\noom 2\n",&cur));
 assert(parse("high 4\nhigh 5\nmax 3\noom 2\noom_kill 1\n",&cur));
 assert(parse("high -1\nmax 3\noom 2\noom_kill 1\n",&cur));
 assert(parse("high 18446744073709551616\nmax 3\noom 2\noom_kill 1\n",&cur));
 assert(!parse("high 18446744073709551615\nmax 3\noom 2\noom_kill 1\n",&cur));
 assert(parse("high 4\nmax 3\noom 2\noom_kill 1",&cur));
 assert(parse("high\nmax 3\noom 2\noom_kill 1\n",&cur));
 assert(parse("high 4\nmax 3\noom 2\noom_kill 1 garbage\n",&cur));
 assert(parse("high 4\nmax  3\noom 2\noom_kill 1\n",&cur));
 return 0;
}
