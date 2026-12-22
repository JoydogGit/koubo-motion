const fs=require('node:fs'), path=require('node:path');
process.chdir(__dirname);
const {bundle}=require('@remotion/bundler');
const {openBrowser,selectComposition,renderFrames}=require('@remotion/renderer');
const mode=process.argv[2]||'check';
const cache=path.resolve('../cache');
const out=mode==='full'?path.join(cache,'images'):path.resolve('../check');
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const start=Date.now();
 const serveUrl=await bundle({entryPoint:path.resolve('index.tsx'),publicDir:path.join(cache,'public'),outDir:path.join(cache,'app'),enableCaching:true});
 const browserExecutable=process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe';
 const puppeteerInstance=await openBrowser('chrome',{browserExecutable});
 try{
 const params={serveUrl,browserExecutable,puppeteerInstance,inputProps:{},timeoutInMilliseconds:70000};
 const composition=await selectComposition({...params,id:'Salon'});
 const pick=process.argv.slice(3).map(Number);
 const frames=pick;
 await renderFrames({...params,composition,outputDir:null,imageFormat:'png',...(mode==='full'&&!pick.length?{}:{frames}),concurrency:mode==='full'?6:4,
 onFrameBuffer:(buf,f)=>fs.writeFileSync(path.join(out,'r'+String(f).padStart(4,'0')+'.png'),buf),
 onStart:()=>console.log('Render',mode),onFrameUpdate:(n,i)=>{if(n%100===0)console.log(n,i,Math.round((Date.now()-start)/1000));}});
 }finally{await puppeteerInstance.close({silent:true})}
 console.log('Done',Math.round((Date.now()-start)/1000));
})().catch(e=>{console.error(e);process.exitCode=1});
