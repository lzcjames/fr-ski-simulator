// Real browser emulation; not a physical iPad benchmark.
const s=window.__ski,Q=s.m.Quality,R=s.m.Render,A=s.app();
const result={passed:true,checks:[],warnings:[]},wait=ms=>new Promise(r=>setTimeout(r,ms));
function check(label,pass,details={}){result.checks.push({label,passed:!!pass,...details});if(!pass)throw Error(label);}
async function until(pred,label,ms=45000){const t=performance.now()+ms;while(performance.now()<t){if(pred())return;await wait(150);}throw Error('Timed out: '+label);}
async function tapButton(sel){
 const el=document.querySelector(sel);if(!el)throw Error('missing '+sel);
 const r=el.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;
 check(sel+' hit test',r.width>0&&r.height>0&&el.contains(document.elementFromPoint(x,y)));
 await tap(x,y,80);
}
try{
 check('iPadOS desktop UA and touch detected',Q.ipad===true,{ua:navigator.userAgent,platform:navigator.platform,touch:navigator.maxTouchPoints,dpr:devicePixelRatio});
 check('Fresh iPad starts automatic balanced or lower',Q.pick==='auto'&&Q.tier>=1&&Q.target===30,{tier:Q.tier,target:Q.target,why:Q.why});
 check('Initial render within balanced pixel budget',R.W*R.H<=1203000,{width:R.W,height:R.H});
 await s.ui().go();await until(()=>s.ui().state==='run'&&s.map.seen,'route picker');
 s.map.open(false);A.paused=false;
 await until(()=>!s.avz.pickOpen&&s.game().mode==='run','run');
 await until(()=>Q.metrics&&Q.metrics.samples>0,'actual rendered-frame sample');
 check('Actual FPS metrics exposed',Number.isFinite(Q.metrics.fps)&&Q.metrics.fps>0&&Q.metrics.width>0&&Q.metrics.target===30,{metrics:Q.metrics});
 const meter=document.getElementById('fr-fps-meter');
 check('FPS meter visible',meter&&!meter.hidden&&meter.getBoundingClientRect().width>0&&/FPS/.test(meter.textContent));
 await snap('02-ipad-auto');
 s.map.open(true,'other');await until(()=>document.querySelector('[data-act="fps60"]'),'performance settings');
 await tapButton('[data-act="fps60"]');
 check('60 FPS selectable',Q.target===60&&document.querySelector('[data-act="fps60"]')?.getAttribute('aria-pressed')==='true');
 await tapButton('[data-act="q"]');
 check('Explicit high remains available',Q.pick===0&&Q.tier===0,{tier:Q.tier});
 // Return to auto without persisting high. This is the same settings control.
 for(let i=0;i<3;i++)await tapButton('[data-act="q"]');
 check('Auto restores safe iPad tier',Q.pick==='auto'&&Q.tier>=1);
 await tapButton('[data-act="fps30"]');
 check('30 FPS selectable',Q.target===30&&document.querySelector('[data-act="fps30"]')?.getAttribute('aria-pressed')==='true');
 s.map.open(false);A.paused=false;
 await until(()=>!s.avz.pickOpen,'resume');
 // At the high-DPR viewport, scaling must reduce actual pixels even when the cap binds.
 const original=R.scale;R.scale=1;A.fit();const full=R.W*R.H;
 R.scale=.75;A.fit();const small=R.W*R.H;
 check('Resolution governor lowers capped target pixels',small<full*.60&&small>full*.50,{full,small});
 R.scale=original;A.fit();
 check('Ready after settings changes',A.ready&&s.game().mode==='run');
 await snap('03-ipad-auto-resumed');
}catch(e){result.passed=false;result.warnings.push(String(e.stack||e));}
return result;
