#include <core/property.h>
#include <core/posix/this_process.h>
#include <core/posix/process.h>
#include <unistd.h>
#include <cstdio>
int main() {
    core::Property<int> p(3);
    int signal=0;
    auto c=p.changed().connect([&](int v){signal=v;});
    p.set(7); c.disconnect();
    if (signal!=7) return 1;
    if (core::posix::this_process::instance().pid()!=getpid() ||
        core::posix::this_process::parent().pid()!=getppid()) return 2;
    std::puts("PROCESS_PROVIDER_RODIN_PASS");
}
