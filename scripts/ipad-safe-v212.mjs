// Standalone opt-in compatibility candidate for the exact v2.1.2 full-domain artifact.
// Do not change the default game. SHA256 is checked against the locally generated candidate.
import {createHash} from 'node:crypto';
const pairs=[
  [
    "const Quality = (() => {",
    "// Explicit low-memory startup variant; no change to geographic or physics data.\nconst FR_LOW_MEMORY = true;\nconst FR_STARTUP = {steps:[],safe:true};\nwindow.__frStartup = FR_STARTUP;\nconst Quality = (() => {"
  ],
  [
    "const phone = handheld() || Q.ipad; Q.gpu = gpuName();",
    "const phone = handheld() || Q.ipad; Q.gpu = FR_LOW_MEMORY ? 'compatibility' : gpuName();"
  ],
  [
    "    Q.L = LEVELS[Q.tier];\n    return Q.tier;",
    "    if (FR_LOW_MEMORY) { Q.pick=2; Q.tier=2; Q.target=30; Q.why='low-memory startup'; }\n    Q.L = LEVELS[Q.tier];\n    return Q.tier;"
  ],
  [
    "    { name: '流畅', maxDpr: 1, maxPx: 0.7e6, floor: 0.6, shadow: 1024, blur: false, dust: 0.5, glitter: 0.45, far: 380, bloom: 5 },",
    "    { name: '流畅', maxDpr: 1, maxPx: FR_LOW_MEMORY ? 400000 : 0.7e6, floor: 0.6, shadow: FR_LOW_MEMORY ? 512 : 1024, blur: false, dust: 0.5, glitter: 0.45, far: 380, bloom: FR_LOW_MEMORY ? 4 : 5 },"
  ],
  [
    "let kTex = null; const KN = 1024;",
    "let kTex = null; const KN = FR_LOW_MEMORY ? 512 : 1024;"
  ],
  [
    "lD = null; const LN = 4096;",
    "lD = null; const LN = FR_LOW_MEMORY ? 1024 : 4096;"
  ],
  [
    "const texSz = (gfx.caps && gfx.caps.maxTex && gfx.caps.maxTex < 4096) ? 2048 : 4096;",
    "const texSz = FR_LOW_MEMORY ? 1024 : ((gfx.caps && gfx.caps.maxTex && gfx.caps.maxTex < 4096) ? 2048 : 4096);"
  ],
  [
    "T._signCount256 = T.signs.length; T._signCanvas = cv;",
    "T._signCount256 = T.signs.length; if (!FR_LOW_MEMORY) T._signCanvas = cv;"
  ],
  [
    "signTex = gfx.texture({ w: texSz, h: texSz, format: 'rgba8', wrap: 'clamp', filter: 'linear', data: new Uint8Array(D0.buffer) });",
    "signTex = gfx.texture({ w: texSz, h: texSz, format: 'rgba8', wrap: 'clamp', filter: 'linear', data: new Uint8Array(D0.buffer) });\n        if (FR_LOW_MEMORY) { cv.width=cv.height=1; shCv.width=shCv.height=1; emCv.width=emCv.height=1; }"
  ],
  [
    "gfx = g; const t0 = performance.now();\n    if (opt.farW)",
    "gfx = g; const t0 = performance.now();\n    if (FR_LOW_MEMORY) {\n      V.farW=V.farH=V.cityW=V.cityH=1;\n      V.farA=V.farB=V.cityA=V.cityB=Tex.black;\n      V.shTex=gfx.texture({w:1,h:1,format:'r8',filter:'linear',wrap:'clamp',data:new Uint8Array([0])});\n      V.towers=[]; V.ready=true; V.stats={safe:true,syntheticVistaSkipped:true}; return;\n    }\n    if (opt.farW)"
  ],
  [
    "V.updateShadow = function (now) {\n    if (!job)",
    "V.updateShadow = function (now) {\n    if (FR_LOW_MEMORY) return;\n    if (!job)"
  ],
  [
    "const want = QS.get('backend') || (gpuFellBack() || xrOK ? 'webgl2' : null);",
    "const want = FR_LOW_MEMORY ? 'webgl2' : (QS.get('backend') || (gpuFellBack() || xrOK ? 'webgl2' : null));"
  ],
  [
    "const manual = QS.has('manual'), step = async (f, name) => { if (stage) stage(f, name); if (!manual) await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0))); };",
    "const manual = QS.has('manual'), step = async (f, name) => {\n    if (name) { FR_STARTUP.steps.push({progress:f,name,ms:Math.round(performance.now())}); try { sessionStorage.setItem('fr-lowmem-stage',name); } catch(e) {} }\n    if (stage) stage(f, name); if (!manual) await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)));\n  };"
  ],
  [
    "Render.init(gfx, canvas); Sky.init(gfx); Terrain.init(gfx); Post.init(gfx); Skier.init(gfx);",
    "Render.init(gfx, canvas);\n  await step(0.365,'天空着色器'); Sky.init(gfx);\n  await step(0.375,'地形网格'); Terrain.init(gfx);\n  await step(0.385,'画面效果'); Post.init(gfx);\n  await step(0.395,'人物模型'); Skier.init(gfx);"
  ],
  [
    "  Town.init(gfx);\n  await step(0.56",
    "  await step(0.50,'小镇和缆车'); Town.init(gfx);\n  await step(0.56"
  ],
  [
    "Nebula.init(gfx, +QS.get('nebres') || (gfx.caps.maxTex >= 4096 && (navigator.deviceMemory || 8) >= 4 ? 1536 : 768)); Clouds.init(gfx, +QS.get('cloudres') || 0);",
    "Nebula.init(gfx, FR_LOW_MEMORY ? 512 : (+QS.get('nebres') || (gfx.caps.maxTex >= 4096 && (navigator.deviceMemory || 8) >= 4 ? 1536 : 768))); Clouds.init(gfx, FR_LOW_MEMORY ? 96 : (+QS.get('cloudres') || 0));"
  ],
  [
    "  App.ready = true;\n}",
    "  App.ready = true; FR_STARTUP.ready=true; try { sessionStorage.removeItem('fr-lowmem-stage'); } catch(e) {}\n}"
  ]
];
export function ipadSafe(source){
  const before=source.match(/^const AVZ_DATA = .*$/m)?.[0];
  if(!before)throw Error('missing terrain payload');
  for(const [a,b] of pairs){
    if(source.split(a).length!==2)throw Error('unexpected anchor: '+a.slice(0,100));
    source=source.replace(a,()=>b);
  }
  if(source.match(/^const AVZ_DATA = .*$/m)?.[0]!==before)throw Error('changed terrain payload');
  if(createHash('sha256').update(source).digest('hex')!=='003f11835068d555c30f19477fee47c6ec59231a175bcf32b3c70ede7544beab')throw Error('candidate hash mismatch');
  return source;
}
