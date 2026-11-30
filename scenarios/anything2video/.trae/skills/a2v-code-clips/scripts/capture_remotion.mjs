// MA固定版本Remotion入口：源组件→真实PNG；不负责最终组装。
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const [requestPath] = process.argv.slice(2);
if (!requestPath) throw new Error('需要独立Remotion捕获请求路径');
const request = JSON.parse(fs.readFileSync(requestPath, 'utf8'));
const runtime = process.env.A2V_NODE_RUNTIME;
const require = createRequire(path.join(runtime, 'package.json'));
const {bundle} = require('@remotion/bundler');
const {selectComposition, renderFrames} = require('@remotion/renderer');
const capability = JSON.parse(fs.readFileSync(process.env.A2V_RUNTIME_CAPABILITIES,'utf8'));
const browser = capability.renderers.node.browser;
const browserPath = browser.path;
const chromeMode = browser.chrome_mode;
if (!browserPath || !fs.existsSync(browserPath)) throw new Error('缺初始化时实际Remotion浏览器路径');
if (!['headless-shell','chrome-for-testing'].includes(chromeMode)) {
  throw new Error('环境报告须明确实际浏览器的Remotion chrome_mode');
}
const {entry, composition_id, frames_dir, evidence_dir, width, height, count, fps} = request;
for (const value of [width,height,count,fps]) {
  if (!Number.isInteger(value) || value <= 0) throw new Error('Remotion原生composition需要正整数尺寸、帧数与fps');
}
if (fs.existsSync(frames_dir) && fs.readdirSync(frames_dir).length) throw new Error('帧目录须为空');
fs.mkdirSync(frames_dir,{recursive:true});
fs.mkdirSync(evidence_dir,{recursive:true});
const serveUrl = await bundle({
  entryPoint:entry,
  rootDir:runtime,
  publicDir:path.join(path.dirname(entry),'public'),
  outDir:request.bundle_dir,
  webpackOverride: config => ({
    ...config, resolve:{...config.resolve,
      modules:['node_modules',...(config.resolve?.modules||[]),path.join(runtime,'node_modules')]}
  })
});
const composition = await selectComposition({
  serveUrl,id:composition_id,inputProps:request.input_props||{},
  browserExecutable:browserPath,chromeMode
});
if (composition.width!==width || composition.height!==height ||
    composition.fps!==fps || composition.durationInFrames!==count) {
  throw new Error('真实composition与请求时间/尺寸不符');
}
let renderStarted = false;
const frameUpdates = [];
await renderFrames({
  serveUrl,composition,outputDir:frames_dir,imageFormat:'png',
  onStart:() => {renderStarted = true;},
  onFrameUpdate:(framesRendered,frameIndex,timeToRenderInMilliseconds) => {
    frameUpdates.push({framesRendered,frameIndex,timeToRenderInMilliseconds});
  },
  frameRange:[0,count-1],inputProps:request.input_props||{},
  browserExecutable:browserPath,chromeMode,concurrency:2
});
const files=fs.readdirSync(frames_dir).filter(name=>name.endsWith('.png'));
if(files.length!==count) throw new Error('Remotion源帧数量不符');
const sourceFrames=files.map(name=>{
  const match=name.match(/(\d+)\.png$/);
  if(!match) throw new Error('无法读取实际帧号:'+name);
  return {frame:Number(match[1]),name};
}).sort((a,b)=>a.frame-b.frame);
if(sourceFrames.some((item,index)=>item.frame!==index)) throw new Error('实际源帧编号不连续');
const normalized = request.normalized_frames_dir;
if(fs.existsSync(normalized) && fs.readdirSync(normalized).length) throw new Error('正常化帧目录须为空');
fs.mkdirSync(normalized,{recursive:true});
for(const item of sourceFrames) fs.copyFileSync(path.join(frames_dir,item.name),path.join(normalized,String(item.frame).padStart(6,'0')+'.png'));
const hash=filename=>crypto.createHash('sha256').update(fs.readFileSync(filename)).digest('hex');
const result={observed_at:new Date().toISOString(),implementation:'remotion',
  entry,entry_sha256:hash(entry),composition,frames_dir,normalized_frames_dir:normalized,
  browser_path:browserPath,chrome_mode:chromeMode,source_frames:sourceFrames,render_started:renderStarted,
  frame_updates:frameUpdates,status:'ready'};
const resultPath=path.join(evidence_dir,'remotion-frames.json');
fs.writeFileSync(resultPath,JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({result_path:resultPath,count,normalized_frames_dir:normalized}));
