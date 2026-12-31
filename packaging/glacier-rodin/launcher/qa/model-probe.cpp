// SPDX-License-Identifier: MIT
#include "homescreenappmodel.h"
#if __has_include("rodinuiprofile.h")
#include "rodinuiprofile.h"
#endif
#include <QCoreApplication>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <cstdio>

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
#if __has_include("rodinuiprofile.h")
    if (app.arguments().contains(QStringLiteral("--status-profile"))) {
        std::puts(RodinUiProfile::enabledFor("GLACIER_RODIN_HOST_STATUS") ? "true" : "false");
        return 0;
    }
#endif
    HomescreenAppModel model; // the actual Glacier runtime constructor/load()/save()
    const QJsonObject snapshot {
        { QStringLiteral("dock"), QJsonArray::fromStringList(model.dockApps()) },
        { QStringLiteral("desktop"), QJsonArray::fromVariantList(model.desktopApps()) }
    };
    std::puts(QJsonDocument(snapshot).toJson(QJsonDocument::Compact).constData());
}
