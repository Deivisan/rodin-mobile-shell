// SPDX-License-Identifier: MIT
#include <QCoreApplication>
#include <QGSettings>
#include <QVariant>
int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    const QByteArray schema = argc > 1 ? argv[1] : "org.rodin.fixture";
    if (!QGSettings::isSchemaInstalled(schema)) return 3;
    QGSettings settings(schema);
    return settings.keys().isEmpty() ? 4 : 0;
}
