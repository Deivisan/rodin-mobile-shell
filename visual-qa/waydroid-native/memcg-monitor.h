/* SPDX-License-Identifier: Apache-2.0 */
/*
 * Experimental Android LMKD backend. It receives genuine cgroup-v2 memory
 * high/max/OOM counter events, not PSI. It never opens /proc/pressure,
 * changes cgroup limits, writes triggers, or invents pressure samples.
 */
#ifndef RODIN_MEMCG_MONITOR_H
#define RODIN_MEMCG_MONITOR_H
#include "memcg-events.h"
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <sys/statfs.h>
#include <sys/epoll.h>
#include <unistd.h>
#include <linux/magic.h>

// Charge/usage is hierarchical, but only a notification for the guest's OWN
// boundary authorizes a guest-wide reclaim decision. Do not fall back to
// memory.events where application subgroups' events are counted too.
constexpr const char *RODIN_BUDGET_EVENTS = "memory.events.local";
static inline bool rodin_budget_notification(uint32_t events) {
    // kernfs may combine EPOLLERR with EPOLLPRI on a normal change.
    // A HUP or ERR alone is a lost/invalid source, not pressure.
    return (events & EPOLLPRI) && !(events & EPOLLHUP);
}

struct RodinMemcgSnapshot {
    wd_mem_events counters;
    wd_u64 current,high,max;
};

static inline wd_mem_pressure rodin_pressure_decision(const RodinMemcgSnapshot &prev,
                                                       const RodinMemcgSnapshot &now) {
    constexpr wd_u64 ceiling=1024ULL*1024*1024;
    if(!now.high || now.high>=now.max || now.max>ceiling ||
       now.high!=prev.high || now.max!=prev.max)
        return WD_MEM_INVALID;
    wd_mem_pressure delta=wd_event_delta(prev.counters,now.counters);
    if(delta==WD_MEM_INVALID)return delta;
    if(now.current<now.high)return WD_MEM_NONE; // reclaim already succeeded
    return delta; // no event counters => no invented pressure
}

class RodinMemcgMonitor final {
    int dirfd_=-1,eventfd_=-1,currentfd_=-1,highfd_=-1,maxfd_=-1;
    RodinMemcgSnapshot prev_{};
    static bool cgroupfs(int fd) {
        struct statfs st{};
        return fd>=0 && fstatfs(fd,&st)==0 && st.f_type==CGROUP2_SUPER_MAGIC;
    }
    static bool read_local(int fd,char *b,size_t cap,size_t *n) {
        if(fd<0||!b||!cap||lseek(fd,0,SEEK_SET)<0)return false;
        ssize_t rc;
        do{rc=read(fd,b,cap);}while(rc<0 && errno==EINTR);
        if(rc<=0 || static_cast<size_t>(rc)>=cap || b[rc-1]!='\n')return false;
        *n=static_cast<size_t>(rc);return true;
    }
    static bool read_number(int fd,wd_u64 *n) {
        char b[80];size_t len=0;
        return read_local(fd,b,sizeof(b),&len)&&wd_number(b,(unsigned)(len-1),n)==0;
    }
    bool snapshot(RodinMemcgSnapshot *x) const {
        char b[768];size_t n=0;
        return read_local(eventfd_,b,sizeof(b),&n)&&
            wd_parse_events(b,(unsigned)n,&x->counters)==0&&
            read_number(currentfd_,&x->current)&&read_number(highfd_,&x->high)&&
            read_number(maxfd_,&x->max)&& x->high>0 && x->high<x->max &&
            x->max<=1024ULL*1024*1024;
    }
    static bool mapped_uid0() {
        FILE *f=fopen("/proc/self/uid_map","re");
        if(!f)return false;
        unsigned long inner=0,outer=0,count=0;
        const int rc=fscanf(f,"%lu %lu %lu",&inner,&outer,&count);
        fclose(f);
        return rc==3&&inner==0&&outer!=0&&count>=65536;
    }
    int node(const char *name) const {
        int fd=openat(dirfd_,name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
        if(fd>=0&&!cgroupfs(fd)){close(fd);return -1;}
        return fd;
    }
public:
    RodinMemcgMonitor() = default;
    ~RodinMemcgMonitor(){close_all();}
    RodinMemcgMonitor(const RodinMemcgMonitor&)=delete;
    RodinMemcgMonitor&operator=(const RodinMemcgMonitor&)=delete;
    static bool path_is_cgroup2(const char *path) {
        int fd=open(path,O_DIRECTORY|O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
        bool ok=cgroupfs(fd);
        if(fd>=0)close(fd);
        return ok;
    }
    bool open_group() {
        close_all();
        // Only a guest root mount; the host's ordinary root group has max.
        // Deliberately require finite bounds *and* translated uid 0.
        if(!mapped_uid0())return false;
        dirfd_=open("/sys/fs/cgroup",O_DIRECTORY|O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
        if(!cgroupfs(dirfd_)){close_all();return false;}
        eventfd_=node(RODIN_BUDGET_EVENTS);currentfd_=node("memory.current");
        highfd_=node("memory.high");maxfd_=node("memory.max");
        if(!snapshot(&prev_)){close_all();return false;}
        return true;
    }
    int fd()const{return eventfd_;}
    wd_mem_pressure update(RodinMemcgSnapshot *x) {
        if(!x||!snapshot(x))return WD_MEM_INVALID;
        const auto d=rodin_pressure_decision(prev_,*x);
        if(d!=WD_MEM_INVALID)prev_=*x;
        return d;
    }
    void close_all() {
        int *list[]={&eventfd_,&currentfd_,&highfd_,&maxfd_,&dirfd_};
        for(auto f:list){if(*f>=0)close(*f);*f=-1;}
    }
};
#endif
