// SPDX-License-Identifier: Apache-2.0
// Run only as the sole member of wd-rodin-high-event-canary.service.
// This is a probe of genuine kernel counter/poll behavior. It neither kills
// processes, sets a single cgroup knob, accesses global PSI nor boots Android.
#include "memcg-monitor.h"
#include <array>
#include <chrono>
#include <string>
#include <thread>
#include <sys/epoll.h>
#include <sys/mman.h>
#include <sys/prctl.h>
constexpr size_t MiB=1024U*1024U;
static void need(bool ok, const char* reason) {
    if(!ok){ std::fprintf(stderr,"FAIL:%s\n",reason); std::exit(1); }
}
static std::string readfd(int fd, bool cgroup) {
    std::array<char,2048> b{};
    if(cgroup){struct statfs st{}; need(!fstatfs(fd,&st)&&st.f_type==CGROUP2_SUPER_MAGIC,"not-cgroup2");}
    need(lseek(fd,0,SEEK_SET)==0,"seek");
    ssize_t n;
    do {n=read(fd,b.data(),b.size());}while(n<0&&errno==EINTR);
    need(n>0&&static_cast<size_t>(n)<b.size()&&b[n-1]=='\n',"read");
    return std::string(b.data(),n);
}
static std::string text(const std::string& path, bool cgroup=true) {
    const int fd=open(path.c_str(),O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
    need(fd>=0,"open-readonly"); auto result=readfd(fd,cgroup); close(fd);return result;
}
static wd_u64 num(const std::string& path) {
    auto t=text(path);wd_u64 value=0;
    need(!wd_number(t.data(),static_cast<unsigned>(t.size()-1),&value),"bounded-numeric"); return value;
}
int main() {
    alarm(9);
    const auto raw=text("/proc/self/cgroup",false);
    constexpr const char* leaf="/wd-rodin-high-event-canary.service";
    need(raw.starts_with("0::/")&&raw.ends_with(std::string(leaf)+"\n")&&raw.find("..")==std::string::npos&&raw.find('\n')==raw.size()-1,"dedicated-service-only");
    const auto root=std::string("/sys/fs/cgroup")+raw.substr(3,raw.size()-4);
    need(text(root+"/cgroup.procs")==std::to_string(getpid())+"\n","not-alone");
    const auto high=num(root+"/memory.high"), max=num(root+"/memory.max");
    need(high==8*MiB && max==32*MiB,"wrong-unit-limits");
    // If swap controller is absent there is no safe per-unit no-swap guarantee.
    need(num(root+"/memory.swap.max")==0,"no-swap-required");
    const int events=open((root+"/"+RODIN_BUDGET_EVENTS).c_str(),O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
    need(events>=0,"events-open");
    const int ep=epoll_create1(EPOLL_CLOEXEC); need(ep>=0,"epoll");
    epoll_event ev{};ev.events=EPOLLPRI|EPOLLERR;ev.data.fd=events;
    need(!epoll_ctl(ep,EPOLL_CTL_ADD,events,&ev),"epoll-add");
    auto snapshot=[&] { RodinMemcgSnapshot x{};auto b=readfd(events,true);
        need(!wd_parse_events(b.data(),static_cast<unsigned>(b.size()),&x.counters),"event-parse");
        x.current=num(root+"/memory.current");x.high=num(root+"/memory.high");x.max=num(root+"/memory.max");return x;};
    auto before=snapshot();
    need(before.current<high && !before.counters.oom && !before.counters.oom_kill && !before.counters.max,"not-cold");
    need(epoll_wait(ep,&ev,1,100)==0,"phantom-wakeup");
    constexpr size_t limit=12*MiB, block=64*1024;
    const long page=sysconf(_SC_PAGESIZE);need(page>0&&block%static_cast<unsigned long>(page)==0,"bad-page");
    auto* p=static_cast<unsigned char*>(mmap(nullptr,limit,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
    need(p!=MAP_FAILED,"bounded-map");
    size_t touched=0;
    bool woke=false;
    while(touched<limit && !woke) {
        for(size_t i=touched;i<touched+block;i+=page) {p[i]=0x5a;}
        touched+=block;
        int n=epoll_wait(ep,&ev,1,0); need(n>=0,"epoll-step"); woke=n==1;
    }
    if(!woke) woke=epoll_wait(ep,&ev,1,1000)==1;
    need(woke&&ev.data.fd==events&&rodin_budget_notification(ev.events),"no-real-notification");
    auto during=snapshot(); need(rodin_pressure_decision(before,during)==WD_MEM_HIGH,"no-local-high");
    need(during.counters.high>before.counters.high && !during.counters.oom && !during.counters.max && !during.counters.oom_kill,"max-or-oom");
    need(!munmap(p,limit),"unmap");
    RodinMemcgSnapshot after{};
    for(unsigned n=0;n<15;n++){
        after=snapshot();
        if(after.current<high)break;
        std::this_thread::sleep_for(std::chrono::milliseconds(50));}
    need(after.current<high && rodin_pressure_decision(during,after)==WD_MEM_NONE,"not-recovered");
    need(!after.counters.oom&&!after.counters.oom_kill&&!after.counters.max,"unexpected-oom");
    std::printf("PASS source=memory.events.local cold_poll=quiet pollpri=true soft_high_delta=%llu max=0 oom=0 oom_kill=0 decision=HIGH recovered=NONE\n"
                "private_bounds_bytes=%llu/%llu touched_bytes=%zu current_before_during_after=%llu/%llu/%llu\n",
                during.counters.high-before.counters.high,high,max,touched,before.current,during.current,after.current);
    close(ep);close(events);return 0;
}
