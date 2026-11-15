import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from 'file:///C:/Users/pc/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
try {
const p=await PresentationFile.importPptx(await FileBlob.load('E:/P-148/.codex/slide-review-build/candidate-v2.pptx'));
for(let i=0;i<10;i++){const b=await p.slides.getItem(i).export({format:'png',scale:1});await fs.writeFile(`E:/P-148/.codex/slide-review-build/arial-${i+1}.png`,new Uint8Array(await b.arrayBuffer()));}
console.log('Arial deck rendered: 10 slides');
}catch(e){console.log(e.message);process.exitCode=1;}
