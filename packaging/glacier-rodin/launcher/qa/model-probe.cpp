// SPDX-License-Identifier: MIT
#include "homescreenappmodel.h"
#include <QCoreApplication>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <cstdio>

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    HomescreenAppModel model; // the actual Glacier runtime constructor/load()/save()
    const QJsonObject snapshot {
        { QStringLiteral("dock"), QJsonArray::fromStringList(model.dockApps()) },
        { QStringLiteral("desktop"), QJsonArray::fromVariantList(model.desktopApps()) }
    };
    std::puts(QJsonDocument(snapshot).toJson(QJsonDocument::Compact).constData());
}
