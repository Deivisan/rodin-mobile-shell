#include <core/property.h>
#include <core/signal.h>
#include <cstdlib>
#include <iostream>
int main() {
    core::Property<int> p{3};
    int changes=0, observed=0;
    auto c=p.changed().connect([&](int v){++changes; observed=v;});
    p.set(3); // duplicate must not emit
    p.set(8);
    if (p.get()!=8 || changes!=1 || observed!=8 || !c.is_connected()) return 1;
    c.disconnect();
    p.set(10);
    if (changes!=1 || p.get()!=10) return 2;
    core::Signal<int> signal; int v=0;
    auto s=signal.connect([&](int n){v=n;});
    signal(42); s.disconnect(); signal(100);
    if (v!=42) return 3;
    std::cout << "PROPERTIES_SIGNAL_RODIN_PASS\n";
}
