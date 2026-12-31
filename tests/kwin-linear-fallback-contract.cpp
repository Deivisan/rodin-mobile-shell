#include "rodin_linear_fallback_contract.h"
#include <QHash>
#include <QSet>
#include <QList>
#include <cassert>
#include <iostream>
using namespace KWin::WaylandClient::RodinLinearFallback;
using M = QHash<uint32_t, QSet<uint64_t>>;
struct Tranche { uint64_t device; M formats; bool scanout; };
int main() {
    constexpr uint64_t main = 0xe200, other = 0xa102;
    constexpr uint64_t linear = DRM_FORMAT_MOD_LINEAR, bad = DRM_FORMAT_MOD_INVALID;
    const M valid{{DRM_FORMAT_ARGB8888,{linear,bad}},{DRM_FORMAT_XRGB8888,{linear}},{DRM_FORMAT_NV12,{linear}}};
    auto f = mainDeviceLinearFormats(QList<Tranche>{{main,valid,false}},main);
    assert(f.size()==2 && complete(f)); // AR24 + XR24, no extra format
    assert(f[DRM_FORMAT_ARGB8888].size()==1 && f[DRM_FORMAT_ARGB8888].contains(linear));
    assert(!f.contains(DRM_FORMAT_NV12));
    assert(eligible(true,false,true,f));
    assert(!eligible(false,false,true,f));
    assert(!eligible(true,true,true,f)); // existing exact device unchanged
    assert(!eligible(true,false,false,f)); // any hardware/multiple device path rejected
    assert(mainDeviceLinearFormats(QList<Tranche>{},main).isEmpty());
    assert(mainDeviceLinearFormats(QList<Tranche>{{other,valid,false}},main).isEmpty());
    assert(mainDeviceLinearFormats(QList<Tranche>{{main,valid,true}},main).isEmpty());
    assert(mainDeviceLinearFormats(QList<Tranche>{{main,valid,false}},uint64_t{0}).isEmpty());
    M onlyAr{{DRM_FORMAT_ARGB8888,{linear}}}, onlyXr{{DRM_FORMAT_XRGB8888,{linear}}};
    assert(!complete(mainDeviceLinearFormats(QList<Tranche>{{main,onlyAr,false},{other,onlyXr,false}},main)));
    assert(!complete(mainDeviceLinearFormats(QList<Tranche>{{main,onlyAr,false},{main,onlyXr,true}},main)));
    assert(complete(mainDeviceLinearFormats(QList<Tranche>{{main,onlyAr,false},{main,onlyXr,false}},main)));
    M nonLinear{{DRM_FORMAT_ARGB8888,{bad}},{DRM_FORMAT_XRGB8888,{bad}}};
    assert(!eligible(true,false,true,mainDeviceLinearFormats(QList<Tranche>{{main,nonLinear,false}},main)));
    assert(!eligible(true,false,true,mainDeviceLinearFormats(QList<Tranche>{{main,onlyAr,false}},main)));
    std::cout<<"16 contract assertions PASS (actual helper header, no compositor/device)\n";
}
