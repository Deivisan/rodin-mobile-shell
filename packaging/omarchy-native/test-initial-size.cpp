#include "RodinNestedSize.hpp"
#include <cassert>
int main() {
    using Aquamarine::Rodin::parseInitialSize;
    const auto mobile = parseInitialSize("500x1112");
    assert(mobile && mobile->first == 500 && mobile->second == 1112);
    const auto qa = parseInitialSize("540x960");
    assert(qa && qa->first == 540 && qa->second == 960);
    assert(parseInitialSize("200x4096"));
    for (const char* s : {"","x960","540x","540X960","540x960p","540x960x960","199x960","500x4097",
                         "-540x960","540x-960"," 540x960","540x960 ","540.0x960","99999999999999999x960"})
        assert(!parseInitialSize(s));
}
