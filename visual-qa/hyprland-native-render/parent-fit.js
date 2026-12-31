// Only the dedicated virtual KWin parent; no child layout or synthetic contents.
const nested = workspace.windowList().filter(w => String(w.resourceClass).toLowerCase() === "aquamarine");
if (nested.length === 1) {
    const w = nested[0];
    w.frameGeometry = Qt.rect(0, 0, 540, 960);
    w.fullScreen = true;
    const g = w.frameGeometry;
    print("RODIN_PARENT_FIT aquamarine " + g.x + " " + g.y + " " + g.width + " " + g.height);
} else {
    print("RODIN_PARENT_FIT refused: count=" + nested.length);
}
