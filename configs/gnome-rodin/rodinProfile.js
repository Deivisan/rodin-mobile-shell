// SPDX-License-Identifier: GPL-2.0-or-later
// Pure geometry, in stage units. Never infer an internal display from resolution alone.
export function safePanel(state, stageWidth, stageHeight) {
    if (!state || !Number.isFinite(stageWidth) || !Number.isFinite(stageHeight) ||
        stageWidth <= 0 || stageHeight <= 0 || stageWidth >= stageHeight ||
        state.modeWidth !== 1220 || state.modeHeight !== 2712 ||
        state.transform !== 0 || !state.internal || !state.single || !state.primary ||
        !Number.isFinite(state.scale) || state.scale <= 0 ||
        Math.abs(stageWidth - state.modeWidth / state.scale) > 1 ||
        Math.abs(stageHeight - state.modeHeight / state.scale) > 1)
        return null;
    // Round outwards; a rotated, mirrored, nested or external monitor gets no guessed inset.
    return {left: Math.floor(571 / state.scale), right: Math.ceil(649 / state.scale),
        height: Math.ceil(102 / state.scale)};
}

export function fromDisplayConfig(monitors, logical) {
    const group = logical.find(([, , , , primary]) => primary);
    if (!group || group[5].length !== 1)
        return null;
    const conn = group[5][0][0];
    if (!/^DSI(?:-[0-9]+)?$/.test(conn))
        return null;
    const physical = monitors.find(([spec]) => spec[0] === conn);
    if (!physical)
        return null;
    const unpack = value => value?.deepUnpack ? value.deepUnpack() : value;
    if (unpack(physical[2]['is-builtin']) !== true)
        return null;
    const current = physical[1].find(mode => unpack(mode[6]['is-current']) === true);
    if (!current)
        return null;
    return {modeWidth: current[1], modeHeight: current[2], primary: true, single: true,
        scale: group[2], transform: group[3], internal: true};
}

export function appAllowed(appId) {
    // Never uninstall dependencies or alter the launch/search policy of another desktop.
    return ['firefox.desktop', 'org.mozilla.firefox.desktop', 'org.gnome.Epiphany.desktop',
        'chromium.desktop', 'google-chrome.desktop', 'org.ladybird.Ladybird.desktop',
        'ladybird.desktop', 'ai.opencode.desktop.dev.desktop', 'ai.opencode.desktop.desktop',
        'org.telegram.desktop.desktop', 'telegramdesktop.desktop',
        'vlc.desktop', 'org.videolan.VLC.desktop'].includes(appId);
}
