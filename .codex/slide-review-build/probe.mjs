import { FileBlob, PresentationFile } from 'file:///C:/Users/pc/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
try {const p=await PresentationFile.importPptx(await FileBlob.load('C:/Users/pc/Downloads/Slide.pptx')); console.log(await p.inspect({kind:'slide,textbox',maxChars:2000}));}catch(e){console.log(e.message);}
