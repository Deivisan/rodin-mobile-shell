/* SPDX-License-Identifier: Apache-2.0 */
/* No PSI or fabricated pressure: parse real cgroup-v2 memory.events counters. */
#ifndef RODIN_MEMCG_EVENTS_H
#define RODIN_MEMCG_EVENTS_H
typedef unsigned long long wd_u64;
struct wd_mem_events {wd_u64 high,max,oom,oom_kill;};
enum wd_mem_pressure {WD_MEM_INVALID=-1,WD_MEM_NONE=0,WD_MEM_HIGH=1,WD_MEM_CRITICAL=2};
static int wd_equal_key(const char *p, unsigned n, const char *s) {
    unsigned i=0;
    for(;i<n && s[i] && p[i]==s[i];i++){}
    return i==n && s[i]==0;
}
static int wd_number(const char *p, unsigned n, wd_u64 *out) {
    if(!n)return -1;
    wd_u64 val=0;
    for(unsigned i=0;i<n;i++) {
        if(p[i]<'0'||p[i]>'9')return -1;
        unsigned v=(unsigned)(p[i]-'0');
        if(val>((~(wd_u64)0)-v)/10)return -1;
        val=val*10+v;
    }
    *out=val;
    return 0;
}
static int wd_parse_events(const char *text,unsigned n,struct wd_mem_events *r) {
    if(!text||!r||!n||text[n-1]!='\n')return -1;
    unsigned flags=0,pos=0;
    struct wd_mem_events val={0,0,0,0};
    while(pos<n){
        unsigned k=pos, sep=pos;
        while(sep<n && text[sep]!=' ' && text[sep]!='\n')sep++;
        if(sep==k||sep==n||text[sep]!=' ')return -1;
        pos=sep+1;unsigned end=pos;
        while(end<n&&text[end]!='\n')end++;
        wd_u64 x;
        if(end==n||wd_number(text+pos,end-pos,&x))return -1;
        unsigned f=0;
        if(wd_equal_key(text+k,sep-k,"high")){f=1;val.high=x;}
        else if(wd_equal_key(text+k,sep-k,"max")){f=2;val.max=x;}
        else if(wd_equal_key(text+k,sep-k,"oom")){f=4;val.oom=x;}
        else if(wd_equal_key(text+k,sep-k,"oom_kill")){f=8;val.oom_kill=x;}
        if(f&&(flags&f))return -1;
        flags|=f;
        pos=end+1;
    }
    if(flags!=15)return -1;
    *r=val;return 0;
}
static enum wd_mem_pressure wd_event_delta(struct wd_mem_events a,struct wd_mem_events b) {
    if(b.high<a.high || b.max<a.max || b.oom<a.oom || b.oom_kill<a.oom_kill)
        return WD_MEM_INVALID;
    /* oom_kill counts local tasks killed by ANY OOM killer, including an
     * ancestor/global OOM. Victim location does not identify this budget as
     * the source; retain regression checks, never escalate on this alone. */
    if(b.max>a.max || b.oom>a.oom)return WD_MEM_CRITICAL;
    if(b.high>a.high)return WD_MEM_HIGH;
    return WD_MEM_NONE;
}
#endif
