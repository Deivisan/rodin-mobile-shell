#include <cassert>
#include <cstdlib>
#include "memcg-monitor.h"
int main(){
  constexpr wd_u64 mib=1024*1024;
  RodinMemcgSnapshot a{{0,0,0,0},200*mib,700*mib,900*mib}, b=a;
  assert(rodin_pressure_decision(a,b)==WD_MEM_NONE);
  b.current=750*mib;assert(rodin_pressure_decision(a,b)==WD_MEM_NONE);
  b.counters.high=1;assert(rodin_pressure_decision(a,b)==WD_MEM_HIGH);
  b.counters.max=1;assert(rodin_pressure_decision(a,b)==WD_MEM_CRITICAL);
  b.current=500*mib;assert(rodin_pressure_decision(a,b)==WD_MEM_NONE);
  b=a;b.high=600*mib;assert(rodin_pressure_decision(a,b)==WD_MEM_INVALID);
  b=a;b.max=1025*mib;assert(rodin_pressure_decision(a,b)==WD_MEM_INVALID);
  b=a;b.high=0;assert(rodin_pressure_decision(a,b)==WD_MEM_INVALID);
  b=a;b.high=b.max;assert(rodin_pressure_decision(a,b)==WD_MEM_INVALID);
  a.counters.oom=5;b=a;b.counters.oom=4;assert(rodin_pressure_decision(a,b)==WD_MEM_INVALID);
  char temp[]="/tmp/wd-memcg-fixture.XXXXXX";
  char *path=mkdtemp(temp);assert(path);
  assert(!RodinMemcgMonitor::path_is_cgroup2(path));assert(rmdir(path)==0);
  RodinMemcgMonitor m;assert(m.fd()==-1);
  // This PC has no translated Android UID0; must reject the host cgroup.
  assert(!m.open_group());assert(m.fd()==-1);
  return 0;
}
