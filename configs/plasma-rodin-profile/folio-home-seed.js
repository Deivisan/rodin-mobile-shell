// SPDX-FileCopyrightText: 2026 Rodin contributors
// SPDX-License-Identifier: GPL-2.0-or-later
// Extra first-use layout step for the disposable KDE-Rodin bundle only.
(function () {
    var marker = "/lab-profile-config/kde-rodin-folio-home.enabled";
    var seed = "/home/lab/.config/rodin-folio-home.ini";
    if (userDataPath("", "") !== "/home/lab" || !fileExists(marker) || !fileExists(seed))
        return;
    // Do not apply a handset layout to multiple desktops or other containments.
    if (desktopsArray.length !== 1 || desktopsArray[0].type !== "org.kde.plasma.mobile.homescreen.folio")
        return;
    var desktop = desktopsArray[0];
    var oldGroup = desktop.currentConfigGroup;
    try {
        desktop.currentConfigGroup = [];
        if (desktop.configKeys.indexOf("Favourites") !== -1 || desktop.configKeys.indexOf("Pages") !== -1)
            return;
        desktop.currentConfigGroup = ["Folio"];
        // Preserve any explicitly configured layout, including empty favorites/pages.
        if (desktop.configKeys.length !== 0)
            return;

        var file = new ConfigFile(seed, "RodinHome");
        var preferred = JSON.parse(String(file.readEntry("dock")));
        var other = JSON.parse(String(file.readEntry("page")));
        if (!Array.isArray(preferred) || !Array.isArray(other)
                || preferred.length > 4 || other.length > 8)
            return;
        var seen = [];
        function discover(entries) {
            return entries.filter(function (id) {
                if (typeof id !== "string" || !/^[A-Za-z0-9_.+-]+\.desktop$/.test(id)
                        || seen.indexOf(id) !== -1)
                    return false;
                // KService is consulted at layout creation. Do NOT use
                // applicationPath(id): in Plasma 6.8.4 it passes an absolute
                // KService entryPath to QStandardPaths::locate and may return
                // empty for a real application. The seed admits top-level IDs
                // from /usr/share/applications; check the exact file again.
                if (!applicationExists(id) || !fileExists("/usr/share/applications/" + id))
                    return false;
                seen.push(id);
                return true;
            });
        }
        var dock = discover(preferred).map(function (id) {
            return {type: "application", storageId: id};
        });
        var page = discover(other).map(function (id, i) {
            return {type: "application", storageId: id, row: 2 + Math.floor(i / 4), column: i % 4};
        });
        if (dock.length === 0 && page.length === 0)
            return;
        desktop.writeConfig("favorites", JSON.stringify(dock));
        desktop.writeConfig("pages", JSON.stringify([page]));
    } catch (error) {
        // A malformed optional seed must not prevent the original layout boot.
        print("KDE-Rodin: ignored unusable first-use Folio seed");
    } finally {
        desktop.currentConfigGroup = oldGroup;
    }
})();
