// Tests the QML expressions extracted from an exact staged ActionDrawer.qml.
// No compositor, device, graphics stack or session is started.
import {readFileSync} from "node:fs";
import {test,expect} from "bun:test";
const path=process.env.RODIN_PATCHED_QML;
if(!path) throw new Error("RODIN_PATCHED_QML must point to the isolated patched QML");
const qml=readFileSync(path,"utf8");
const expr=(name:string) => {
 const line=qml.match(new RegExp('^\\s*(?:readonly )?property [a-z]+ '+name+': (.+)$','m'));
 if(!line) throw new Error("missing expression "+name);
 return line[1];
}
const fn=Function("width","height","gridUnit","convergenceModeEnabled",`
 const ShellSettings={Settings:{convergenceModeEnabled}};
 const Kirigami={Units:{gridUnit}};
 const MobileShell={ActionDrawer:{Portrait:"portrait",Landscape:"landscape"}};
 const largePortraitThreshold=${expr("largePortraitThreshold")};
 const rodinHandsetPortrait=${expr("rodinHandsetPortrait")};
 return ${expr("mode")};
`);
const cases: [string,number,number,number,boolean,string][]=[
 ["Rodin DSI logical portrait",813,1808,18,false,"portrait"],
 ["Rodin native panel portrait",1220,2712,18,false,"portrait"],
 ["Rodin prior smaller virtual portrait",450,1000,18,false,"portrait"],
 ["Rodin rotated",1808,813,18,false,"landscape"],
 ["Rodin docked portrait wide",813,1808,18,true,"landscape"],
 ["Rodin docked desktop",1920,1080,18,true,"landscape"],
 ["portrait tablet not handset aspect",800,1200,18,false,"landscape"],
 ["wide portrait outside Rodin range",1400,2800,18,false,"landscape"],
 ["original narrow portrait unchanged (even docked)",500,1000,18,true,"portrait"],
 ["threshold equality preserved",630,1000,18,false,"portrait"],
 ["gridUnit changes retain actual Rodin portrait",813,1808,24,false,"portrait"],
];
for(const [name,w,h,g,d,expected] of cases) test(name,()=>expect(fn(w,h,g,d)).toBe(expected));
