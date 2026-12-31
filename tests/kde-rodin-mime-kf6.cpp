// SPDX-License-Identifier: LGPL-2.0-or-later
// Read-only preferred MIME provider lookup using the actual KDE library.
#include <QCoreApplication>
#include <KApplicationTrader>
#include <KService>
#include <QTextStream>

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    QTextStream out(stdout);
    for (const auto &mime : app.arguments().mid(1)) {
        const auto service = KApplicationTrader::preferredService(mime);
        out << mime << '=' << (service ? service->storageId() : QString()) << '\n';
    }
    return 0;
}
