#!/usr/bin/env python3
"""Build actual staged callback/epoll lifecycle with a non-killing host fixture."""
import argparse, hashlib, pathlib, runpy, subprocess, tempfile

here=pathlib.Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument("staged_module",type=pathlib.Path)
stage=p.parse_args().staged_module.resolve()
pins=runpy.run_path(str(here/"stage-lmkd.py"))
def read(pin,name):
    buf=(stage/name).read_bytes()
    if hashlib.sha256(buf).hexdigest()!=pin: raise ValueError("pin differs: "+name)
    return buf.decode()
src=read(pins["COMBINED"],"lmkd.cpp");read(pins["BP_OUT"],"Android.bp")
for name,pin in pins["HEADER_PINS"].items():read(pin,name)
def cut(start,end):
    if src.count(start)!=1:raise ValueError("source boundary: "+start)
    return src[src.index(start):src.index(end,src.index(start))]
callbacks=cut("static void rodin_memcg_event(int", "\n#endif\n\nstatic bool init_monitors")
destroy=cut("static void destroy_monitors() {","\nstatic void drop_reaper_comm")
prefix=r"""
#include "memcg-monitor.h"
#include <sys/eventfd.h>
#include <algorithm>
#include <utility>
#include <cassert>
#include <cstdlib>
#include <cstdarg>
#include <ctime>
#include <unistd.h>
#define __unused __attribute__((unused))
#define RODIN_LMKD_MEMCG2_LOCAL
static void logfmt(const char *,...) __attribute__((format(printf,1,2)));
static void logfmt(const char *,...) {}
#define ALOGE logfmt
#define ALOGI logfmt
enum vmpressure_level { VMPRESS_LEVEL_LOW, VMPRESS_LEVEL_MEDIUM, VMPRESS_LEVEL_CRITICAL };
constexpr int OOM_SCORE_ADJ_MAX=1000;
struct polling_params {};
struct event_handler_info { int data; void (*handler)(int,uint32_t,polling_params*); };
static int epollfd=-1,maxevents=0,level_oomadj[3]={1001,800,0};
static bool use_psi_monitors=false,use_rodin_memcg=false,wait_kill=false;
static unsigned long kill_timeout_ms=0;
static timespec last_kill_tm{};
static int proposals=0, last_adj=-1,legacy_destroys=0;
struct MonitorDouble {
    int event=-1;
    bool readable=true;
    wd_mem_pressure pressure=WD_MEM_NONE;
    int fd() const {return event;}
    void close_all(){if(event>=0)close(std::exchange(event,-1));}
    bool open_group(){if(!readable)return false; event=eventfd(0,EFD_CLOEXEC);return event>=0;}
    wd_mem_pressure update(RodinMemcgSnapshot*){return pressure;}
} rodin_memcg;
static bool is_waiting_for_kill(){return wait_kill;}
static long get_time_diff_ms(timespec*,timespec*){return 0;}
static void find_and_kill_process(int score,void*,void*,void*,timespec*,void*){
    // Record intent ONLY; this test never sends a signal.
    proposals++; last_adj=score;
}
static void destroy_mp_psi(vmpressure_level){legacy_destroys++;}
static void destroy_mp_common(vmpressure_level){legacy_destroys++;}
"""
suffix=r"""
int main(int argc,char** argv){
    if(argc!=2)return 2;
    auto mode=argv[1];
    epollfd=epoll_create1(EPOLL_CLOEXEC); assert(epollfd>=0);
    if(!strcmp(mode,"absent")) {
        rodin_memcg.readable=false;
        assert(!init_rodin_memcg() && !use_rodin_memcg && maxevents==0);
    } else if(!strcmp(mode,"register-error")) {
        close(epollfd);epollfd=-1;
        assert(!init_rodin_memcg() && rodin_memcg.fd()==-1 && maxevents==0);
    } else {
        for(int run=0; run<2; ++run) {
            assert(init_rodin_memcg() && use_rodin_memcg && !use_psi_monitors && maxevents==1);
            auto bits=EPOLLPRI|EPOLLERR; rodin_memcg.pressure=WD_MEM_HIGH;
            if(!strcmp(mode,"hangup")) bits|=EPOLLHUP;
            else if(!strcmp(mode,"error-only")) bits=EPOLLERR;
            else if(!strcmp(mode,"invalid-snapshot")) rodin_memcg.pressure=WD_MEM_INVALID;
            else if(!strcmp(mode,"quiet")) rodin_memcg.pressure=WD_MEM_NONE;
            else if(!strcmp(mode,"critical")) rodin_memcg.pressure=WD_MEM_CRITICAL;
            else if(!strcmp(mode,"cooldown")) kill_timeout_ms=100;
            else if(!strcmp(mode,"waiting")) wait_kill=true;
            else if(!strcmp(mode,"skip-score")) level_oomadj[VMPRESS_LEVEL_MEDIUM]=1001;
            else if(strcmp(mode,"high"))return 2;
            proposals=0; rodin_memcg_event(0,bits,nullptr);
            bool should_propose=!strcmp(mode,"high")||!strcmp(mode,"critical");
            assert(proposals==int(should_propose));
            if(should_propose)assert(last_adj==800);
            destroy_monitors();assert(!use_rodin_memcg && rodin_memcg.fd()==-1);
            assert(maxevents==0 && legacy_destroys==0);
        }
    }
    if(epollfd>=0)close(epollfd);
}
"""
with tempfile.TemporaryDirectory() as t:
    test=pathlib.Path(t)/"dispatch.cpp";bin=test.with_suffix("")
    test.write_text(prefix+callbacks+"\n"+destroy+suffix)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror","-I",str(stage),str(test),"-o",str(bin)],check=True)
    cases={"absent":0,"register-error":0,"quiet":0,"high":0,"critical":0,"cooldown":0,"waiting":0,
           "skip-score":0,"hangup":1,"error-only":1,"invalid-snapshot":1}
    for case,rc in cases.items():
        res=subprocess.run([bin,case],timeout=2)
        if res.returncode!=rc:raise SystemExit(f"{case}: got {res.returncode}, wanted {rc}")
    print(f"PASS host_callback_cases={len(cases)}; lifecycle=real_epoll_synthetic_fd; Android_boot=NOT_RUN")
