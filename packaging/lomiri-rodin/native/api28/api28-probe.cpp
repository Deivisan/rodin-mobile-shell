// SPDX-License-Identifier: MIT
#include <lomiri/api/Version.h>
#include <lomiri/shell/application/ApplicationManagerInterface.h>
#include <lomiri/shell/application/ApplicationInfoInterface.h>
#include <lomiri/shell/application/MirSurfaceInterface.h>
#include <type_traits>
using namespace lomiri::shell::application;
static_assert(std::is_base_of<QAbstractListModel,ApplicationManagerInterface>::value, "QtMir application model ABI");
static_assert(std::is_base_of<QObject,ApplicationInfoInterface>::value, "QtMir app object ABI");
static_assert(std::is_base_of<QObject,MirSurfaceInterface>::value, "QtMir surface object ABI");
int main() {
    return lomiri::api::major_version() == 0 && lomiri::api::minor_version() >= 2 ? 0 : 3;
}
