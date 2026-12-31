// SPDX-License-Identifier: MIT
#include "rodinhoststatus.h"
#include <QCoreApplication>
#include <QJsonDocument>
#include <QJsonObject>
#include <cstdio>

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    if (argc < 5) return 2;
    const QStringList args = app.arguments();
    RodinHostStatus status(true, args[2], args.mid(3));
    auto snapshot = [&] {
        const QJsonObject payload{{"battery", status.battery()}, {"wifi", status.wifi()}};
        std::puts(QJsonDocument(payload).toJson(QJsonDocument::Compact).constData());
        std::fflush(stdout);
    };
    QObject::connect(&status, &RodinHostStatus::changed, &app, snapshot);
    QTimer::singleShot(args[1].toInt(), &app, [&] { snapshot(); app.quit(); });
    return app.exec();
}
