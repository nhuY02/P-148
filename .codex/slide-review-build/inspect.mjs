import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from 'file:///C:/Users/pc/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
try {
 const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/pc/Downloads/Slide.pptx'));
 const result=await p.inspect({kind:'slide,textbox',maxChars:100000});
 await fs.writeFile('E:/P-148/.codex/slide-review-build/inspect.json',JSON.stringify(result.records,null,2));
 const b=await p.export({format:'png',montage:true,scale:0.5});
 await fs.writeFile('E:/P-148/.codex/slide-review-build/before.png',new Uint8Array(await b.arrayBuffer()));
 console.log('Rendered');
}catch(e){console.log(e.stack?.split('\n').slice(0,5).join('\n'));}
