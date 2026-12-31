function tag(w) {return (String(w.resourceClass)+" "+String(w.caption)).toLowerCase();}
const ws=workspace.windowList();
const top=ws.find(w=>tag(w).includes("dolphin"));
const bottom=ws.find(w=>tag(w).includes("konsole"));
if(top&&bottom&&top!==bottom) {
 workspace.activeWindow=top; workspace.slotWindowQuickTileTop();
 workspace.activeWindow=bottom; workspace.slotWindowQuickTileBottom();
 print("RODIN_KWIN_TILE_REQUESTED");
}
for (const w of workspace.windowList()) {
 const s=tag(w); if(s.includes("dolphin")||s.includes("konsole")) {const g=w.frameGeometry;print("RODIN_KWIN_WINDOW "+s+" "+g.x+" "+g.y+" "+g.width+" "+g.height);}
}
