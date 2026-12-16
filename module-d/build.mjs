import {build} from "esbuild";
import fs from "node:fs";
fs.mkdirSync("web",{recursive:true});
await build({entryPoints:["src/main.tsx"],bundle:true,external:["/web/*"],format:"esm",outfile:"web/app.js",target:"es2020",minify:true,legalComments:"eof",loader:{".woff2":"file"},assetNames:"[name]"});
for (const part of ["latin","cyrillic"]) fs.copyFileSync("node_modules/@fontsource-variable/golos-text/files/golos-text-"+part+"-wght-normal.woff2","web/"+part+".woff2");
const modules=["react","react-dom","scheduler","lucide-react","@fontsource-variable/golos-text"];
fs.writeFileSync("web/licenses.txt",modules.map(m=>m+"\n"+fs.readFileSync("node_modules/"+m+"/LICENSE","utf8")).join("\n\n"));
