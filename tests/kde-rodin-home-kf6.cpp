// SPDX-License-Identifier: LGPL-2.0-or-later
// Match the storage-ID query used by Plasma's applicationExists, no app launch.
#include <QCoreApplication>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QStandardPaths>
#include <KService>
#include <QTextStream>

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    QJsonArray found;
    for (const auto &id : app.arguments().mid(1)) {
        const auto service = KService::serviceByStorageId(id);
        if (service && service->storageId() == id && QFileInfo::exists(service->entryPath())) {
            found.append(id);
            // Measure, not rely on the broken old Plasma QStandardPaths call.
            const auto located = QStandardPaths::locate(QStandardPaths::ApplicationsLocation, service->entryPath());
            if (located.isEmpty() && QFileInfo(service->entryPath()).isAbsolute())
                qInfo("KService valid but applicationPath-style locate empty");
        }
    }
    QTextStream(stdout) << QJsonDocument(found).toJson(QJsonDocument::Compact) << '\n';
    return 0;
}
