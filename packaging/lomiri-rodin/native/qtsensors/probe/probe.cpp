// SPDX-License-Identifier: MIT
#include <QCoreApplication>
#include <QOrientationSensor>
int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    QOrientationSensor sensor;
    // Links real class/Qt ABI. Running this probe is separate, never start sensor hardware.
    return sensor.isActive() ? 3 : 0;
}
