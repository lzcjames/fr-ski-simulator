// Opt-in refinement of the verified iPad 9 startup-compatible artifact.
// Keep original safe entry and standard production game unchanged.
import {createHash} from 'node:crypto';
import {ipadSafe} from './ipad-safe-v212.mjs';

export function ipadClear(original) {
  let s=ipadSafe(original);
  const oldData=s.match(/^const AVZ_DATA = .*$/m)?.[0];
  const rep=(a,b)=>{if(s.split(a).length!==2)throw Error('ipad clear anchor: '+a.slice(0,100));s=s.replace(a,()=>b);};
  // Startup remains at 400k pixels. Raise the cap only when actually skiing.
  rep("const PL = self.COLD_SMOKE || {}, L = Quality.L; View.measure(); let k = Math.min(devicePixelRatio || 1, PL.maxDpr || 2, L.maxDpr);",
      "const PL = self.COLD_SMOKE || {}, L = Quality.L; View.measure(); const frPlay = App.ready && UI.state === 'run'; let k = Math.min(devicePixelRatio || 1, PL.maxDpr || 2, frPlay ? 1.25 : 1);");
  rep("const px = View.w * View.h * k * k, cap = +QS.get('maxpx') || Math.min(PL.maxPx || 3.4e6, L.maxPx); if (px > cap) k *= Math.sqrt(cap / px); k *= Render.scale;",
      "const px = View.w * View.h * k * k, cap = Math.min(PL.maxPx || 3.4e6, frPlay ? (QS.get('sharp') === '0' ? 650000 : 900000) : 400000); if (px > cap) k *= Math.sqrt(cap / px); k *= Render.scale;");
  rep("const floor = Quality.L.floor;", "const floor = App.ready && UI.state === 'run' ? 0.75 : Quality.L.floor;");
  rep("const text=Math.round(fps)+' FPS / '+Quality.target+' · '+Math.round(Render.scale*100)+'%';",
      "const text=Math.round(fps)+' FPS / '+Quality.target+' · '+Render.W+'×'+Render.H;");
  // Preserve low-memory graphics allocations when cycling presets.
  rep("Render.motionBlur = L.blur; Trees.far = L.far;\n  if (first) { Render.shadowRes = L.shadow; Post.bloomLevels = L.bloom; return; }\n  Render.setShadowRes(L.shadow);\n  if (Post.bloomLevels !== L.bloom) { Post.bloomLevels = L.bloom; if (Render.W) Post.resize(Render.W, Render.H); }",
      "Render.motionBlur = false; Trees.far = Math.min(L.far,380);\n  if (first) { Render.shadowRes = 512; Post.bloomLevels = 4; return; }\n  Render.setShadowRes(512);\n  if (Post.bloomLevels !== 4) { Post.bloomLevels = 4; if (Render.W) Post.resize(Render.W, Render.H); }");
  // Safari audio is created and resumed from user interaction, not asynchronous boot.
  rep("  A.init = function () {\n    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;\n    try { A.ctx = new AC({ latencyHint: 'interactive' }); A.rig = A.build(A.ctx); } catch (e) { console.warn('audio unavailable', e); A.ctx = null; A.rig = null; return; }",
      `  A.init = function (gesture) {
    if (!gesture || (A.ctx && A.rig)) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { A.audioError='Web Audio unavailable'; return; }
    const make = () => {
      let ctx; try { ctx = new AC({latencyHint:'interactive'}); } catch(e) { ctx = new AC(); }
      try { Promise.resolve(ctx.resume()).catch(e=>{A.audioError=String(e);}); } catch(e) { A.audioError=String(e); }
      return ctx;
    };
    A.audioError='';
    for (const music of [true,false]) {
      let ctx;
      try {
        ctx=make(); A.rig=A.build(ctx,{music}); A.ctx=ctx; A.audioMode=music?'full':'effects'; A.audioError=''; break;
      } catch(e) {
        A.audioError=String(e); console.warn('audio graph unavailable',e);
        if(ctx)try { Promise.resolve(ctx.close()).catch(()=>{}); }catch(_){}
        A.ctx=null; A.rig=null;
      }
    }
    if (!A.ctx || !A.rig) return;`);
  rep("  A.unlock = function () {\n    if (!A.ctx) return; A.unlocked = true;\n    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) { }\n    A.syncPause();\n    if (!A.pauseBlocked()) A.rig.fade(A.on ? A.level : 0, A.ctx.currentTime, 0.5);\n  };",
      `  A.unlock = function () {
    if (!App.ready) return;
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch(e) {}
    if (!A.ctx || !A.rig) A.init(true);
    if (!A.ctx || !A.rig) return;
    A.unlocked=true;
    const ctx=A.ctx;
    if(ctx.state !== 'running' && ctx.state !== 'closed' && !A.gesturePending) {
      A.gesturePending=true;
      try {
        const p=ctx.resume();
        Promise.resolve(p).then(()=>{A.gesturePending=false;A.audioError='';A.syncPause();},e=>{A.gesturePending=false;A.audioError=String(e);});
      } catch(e) {A.gesturePending=false;A.audioError=String(e);}
    }
    A.rig.fade(!A.pauseBlocked() && A.on ? A.level : 0,ctx.currentTime,0.12);
  };`);
  rep("  A.setOn = function (on) { A.on = on; if (A.rig && A.unlocked)",
      "  A.setOn = function (on) { A.on = on; if(on) A.unlock(); if (A.rig && A.unlocked)");
  rep("    if(ctx.state===wanted||A.pauseSwitchPending)return;",
      "    if(ctx.state===wanted||A.pauseSwitchPending||A.gesturePending)return;\n    if(!blocked && performance.now()-(A.lastResumeTry||-1e9)<1000)return;\n    if(!blocked) A.lastResumeTry=performance.now();");
  rep("  const EV = ['pointerdown', 'touchend', 'keydown', 'click'];\n  const arm = () => { try { if (Sound.ctx && !Sound.unlocked) Sound.unlock(); } catch (e) { } if (Sound.unlocked) EV.forEach(t => removeEventListener(t, arm, true)); };\n  EV.forEach(t => addEventListener(t, arm, true));",
      `  const EV = ['pointerup', 'touchend', 'keydown', 'click'];
  const arm = () => { try { if (Sound.on && (!Sound.ctx || Sound.ctx.state !== 'running')) Sound.unlock(); } catch(e) { console.warn('audio gesture',e); } };
  EV.forEach(t => addEventListener(t, arm, true));
  // An explicit gesture target and readable state for Safari interruptions.
  let retry;
  setInterval(()=>{
    if(!App.ready) return;
    if(!retry){
      retry=document.createElement('button');retry.type='button';retry.id='fr-audio-retry';
      retry.style.cssText='position:fixed;z-index:10000;right:12px;top:calc(env(safe-area-inset-top,0px) + 72px);padding:8px 12px;border:1px solid #ffffff70;border-radius:12px;background:#102234e8;color:white;font:14px system-ui;pointer-events:auto;';
      retry.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();Sound.setOn(true);Sound.unlock();});
      document.body.appendChild(retry);
    }
    const st=Sound.ctx?.state || 'not-started';
    retry.hidden=!Sound.on || Sound.pauseBlocked() || st==='running';
    retry.textContent=Sound.audioError?'声音未启动 · 重试':'🔊 开启声音';
    retry.title=st+(Sound.audioMode?' · '+Sound.audioMode:'')+(Sound.audioError?' · '+Sound.audioError:'');
    window.__frAudioState={state:st,mode:Sound.audioMode||null,error:Sound.audioError||null};
  },500);`);
  if(!oldData || s.match(/^const AVZ_DATA = .*$/m)?.[0]!==oldData)throw Error('changed geographic data');
  return s;
}
