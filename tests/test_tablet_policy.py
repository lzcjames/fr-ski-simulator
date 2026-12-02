#!/usr/bin/env python3
"""Exercise the actual patched Quality / fit / loop / governor with deterministic clocks."""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from tablet_performance import patch_tablet_performance
from engine_v2 import UPSTREAM_SHA

def between(s,a,b):
    start=s.index(a)
    return s[start:s.index(b,start+len(a))]
def main():
    raw=Path(sys.argv[1]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==UPSTREAM_SHA
    src=patch_tablet_performance(raw.decode("utf-8"))
    quality=between(src,"const Quality = (() => {","// ===== 01_gfx.js =====")
    render=between(src,"function loop(now) {","// a Quality level into the modules")
    prelude="""
const assert = require('node:assert/strict');
const storage=new Map();
const localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,String(v)),removeItem:k=>storage.delete(k)};
const navigator={userAgent:'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15)',platform:'MacIntel',maxTouchPoints:5,hardwareConcurrency:6};
const window={matchMedia:()=>({matches:false})};
const matchMedia=window.matchMedia;
const document={hidden:false,createElement:()=>({getContext:()=>null}),getElementById:()=>null};
const location={search:''};
const clamp=(x,a,b)=>Math.max(a,Math.min(x,b));
const QS=new URLSearchParams('');
const XR={active:false},self={},devicePixelRatio=2;
const View={w:1180,h:820,measure(){}};
const Render={scale:1,W:0,H:0,resize(w,h){this.W=w;this.H=h}};
let draws=0,lastT=0;
const App={ready:true,paused:false,resumeK:1,gfx:{caps:{backend:'webgl2'}},applyQuality(){fit()}};
const Sound={syncPause(){},frame(){},pauseBlocked(){return true}};
const UI={frame(){},lost(){}};
function requestAnimationFrame(){}
function tick(){draws++}
function reportError(e){throw e}
"""
    checks="""
Quality.decide();
assert.equal(Quality.ipad,true);assert.equal(Quality.pick,'auto');assert.equal(Quality.tier,1);assert.equal(Quality.target,30);
assert.equal(storage.has('cs.q.pick'),false);
fit();const full=Render.W*Render.H;assert.ok(full<=1203000&&full>1100000);
Render.scale=.75;fit();const low=Render.W*Render.H;
assert.ok(low/full>.55&&low/full<.575);
console.log('PASS iPad auto and actual capped pixels '+full+' -> '+low);
storage.set('cs.q.pick','0');Quality.decide();assert.equal(Quality.tier,0);assert.equal(Quality.pick,0);
assert.equal(Quality.step(1),false);
location.search='?quality=2&fps=60';Quality.decide();
assert.equal(Quality.pick,2);assert.equal(Quality.target,60);assert.equal(storage.get('cs.q.pick'),'0');
location.search='';storage.clear();Quality.decide();
assert.equal(Quality.step(-1),false);assert.equal(Quality.tier,1);
assert.equal(Quality.step(1),true);assert.equal(Quality.tier,2);
assert.equal(Quality.step(-1),true);assert.equal(Quality.tier,1);
assert.equal(Quality.setTarget(42),false);assert.equal(Quality.setTarget(60),true);
assert.equal(storage.get('cs.q.fps.v21'),'60');
navigator.userAgent='Desktop Chrome';navigator.platform='Linux';navigator.maxTouchPoints=0;
storage.clear();Quality.decide();assert.equal(Quality.ipad,false);assert.equal(Quality.tier,0);assert.equal(Quality.target,60);
console.log('PASS explicit picks, visit override, target persistence and desktop detection');
Gov.on=false;Quality.setTarget(30);draws=0;lastT=0;frResetSample();
for(let i=1;i<=120;i++)loop(i*1000/60);
assert.equal(draws,60);assert.ok(Math.abs(Quality.metrics.fps-30)<.01);
App.paused=true;loop(100000);App.paused=false;
loop(100000+1000/60);assert.equal(draws,60);
Quality.setTarget(60);lastT=0;draws=0;frResetSample();
for(let i=1;i<=120;i++)loop(i*1000/60);
assert.equal(draws,120);assert.ok(Math.abs(Quality.metrics.fps-60)<.01);
console.log('PASS 30/60 frame cadence and measured render intervals');
Gov.on=true;Quality.setTarget(30);Render.scale=1;frResetSample();
for(let i=1;i<=600;i++)govern(i*1000/30,1/30);
assert.equal(Render.scale,1);
frResetSample();Render.scale=1;fit();
const initialTier=Quality.tier, initialPixels=Render.W*Render.H;
let reductions=0;
for(let i=1;i<=300;i++){
  const tier=Quality.tier,scale=Render.scale;
  govern(i*50,.05);
  if(Quality.tier>tier||Render.scale<scale)reductions++;
}
assert.ok(reductions>0,'low rate must trigger a scale or tier reduction');
assert.ok(Quality.tier>=initialTier);
assert.ok(Render.W*Render.H<initialPixels,'low rate must reduce actual render pixels');
console.log('PASS 30 target preserves 30 FPS; low rate reduces pixels '+initialPixels+' -> '+Render.W*Render.H+' with '+reductions+' reductions');
"""
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"tablet.cjs"
        p.write_text(prelude+quality+render+checks,encoding="utf-8")
        subprocess.run(["node",str(p)],check=True)
if __name__=="__main__":main()
