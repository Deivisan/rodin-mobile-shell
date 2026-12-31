// SPDX-License-Identifier: MIT
#include "displaycutoutsmodel.h"
#include "deviceconfig.h"
#include <deviceinfo.h>
#include <QCoreApplication>
#include <QJsonArray>
#include <QJsonObject>
#include <QJsonDocument>
#include <QMetaProperty>
#include <cstdio>

class ProbeConfig : public DeviceConfig {
public:
    ProbeConfig() : DeviceConfig(nullptr) {}
    ~ProbeConfig() override = default;
};

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    ProbeConfig config;
    DeviceInfo info;
    DisplayCutoutsModel model;
    // Same properties bound by PanelItemRow.qml must exist in Qt's meta-object.
    for (const char *name : {"expanded", "orientation", "enabled", "lightMode"}) {
        const int index = model.metaObject()->indexOfProperty(name);
        if (index < 0) return 3;
        const auto property = model.metaObject()->property(index);
        if (!property.isReadable() || !property.isWritable() || !property.hasNotifySignal()) return 4;
    }
    if (!model.setProperty("enabled", true) ||
        !model.setProperty("orientation", QVariant::fromValue(Qt::PortraitOrientation))) return 5;
    auto rows = [&] {
        QJsonArray out;
        for (int i = 0; i < model.rowCount(QModelIndex()); ++i) {
            const QRect r = model.data(model.index(i, 0), Qt::DisplayRole).toRect();
            out.append(QJsonArray{r.x(), r.y(), r.width(), r.height()});
        }
        return out;
    };
    QJsonObject evidence{{"name", config.name()}, {"category", config.category()},
                        {"gu", info.gridUnit()}, {"height", int(config.collapsedPanelHeight())},
                        {"orientation", int(config.primaryOrientation())}, {"supported", int(config.supportedOrientations())},
                        {"collapsed", rows()}};
    if (!model.setProperty("lightMode", true)) return 6;
    evidence.insert("light", rows());
    if (!model.setProperty("expanded", true)) return 7;
    evidence.insert("expanded", rows());
    if (!model.setProperty("orientation", QVariant::fromValue(Qt::LandscapeOrientation))) return 8;
    evidence.insert("landscape", rows());
    if (!model.setProperty("orientation", QVariant::fromValue(Qt::PortraitOrientation)) ||
        !model.setProperty("enabled", false)) return 9;
    evidence.insert("disabled", rows());
    std::puts(QJsonDocument(evidence).toJson(QJsonDocument::Compact).constData());
}
