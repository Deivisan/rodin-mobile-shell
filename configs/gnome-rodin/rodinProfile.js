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

// Narrow, centred touch grip only. Otherwise let apps/WM handle the original input.
export function seamDirection(a, b, side, x, y) {
    const vertical = side === 'top' || side === 'bottom';
    if (!vertical && side !== 'left' && side !== 'right')
        return null;
    for (const r of [a,b])
        if (!r || ![r.x,r.y,r.width,r.height].every(Number.isFinite) || r.width <= 0 || r.height <= 0)
            return null;
    if (![x,y].every(Number.isFinite))
        return null;
    const near = side === 'top' || side === 'left';
    const lo = vertical ? 'y' : 'x', len = vertical ? 'height' : 'width';
    const cross = vertical ? 'x' : 'y', crossLen = vertical ? 'width' : 'height';
    const boundary = near ? a[lo] + a[len] : a[lo];
    if (Math.abs(boundary - (near ? b[lo] : b[lo] + b[len])) > 2)
        return null;
    const from = Math.max(a[cross],b[cross]);
    const to = Math.min(a[cross]+a[crossLen],b[cross]+b[crossLen]);
    const span = Math.min(88,(to-from)/2);
    if (span <= 0 || Math.abs((vertical ? x : y) - (from+to)/2) > span/2 ||
        Math.abs((vertical ? y : x) - boundary) > 10)
        return null;
    return {top:'S',bottom:'N',left:'E',right:'W'}[side];
}
