"""v2.1: conservative iPad startup, actual frame cadence, and a resolution governor.

Keep upstream game physics, geographic data, controls and shader features intact.
"""
def patch_tablet_performance(src):
    def rep(old,new):
        nonlocal src
        if src.count(old)!=1:raise ValueError("tablet performance anchor mismatch: "+old[:100])
        src=src.replace(old,new,1)
    rep("  const KP = 'cs.q.pick', KA = 'cs.q.auto';",
        "  const KP = 'cs.q.pick', KA = 'cs.q.auto.v21', KF = 'cs.q.fps.v21';")
    rep("  const Q = { LEVELS, pick: 0, tier: 0, guess: 0, gpu: '', why: '', L: LEVELS[0], subs: [], downs: 0, ups: 0 };",
        "  const Q = { LEVELS, pick: 'auto', tier: 0, guess: 0, gpu: '', why: '', L: LEVELS[0], subs: [], downs: 0, ups: 0, ipad: false, target: 60, metrics: null };")
    rep("  // the GPU's own name (the page can usually read it), sorted into a first guess.",
        """  // iPadOS desktop-style Safari can identify itself as Macintosh; touch is the discriminator.
  Q.isIPad = () => /iPad/i.test(navigator.userAgent || '') ||
    (/MacIntel|Macintosh/i.test((navigator.platform || '')+' '+(navigator.userAgent || '')) && navigator.maxTouchPoints > 1);
  Q.autoTier = (learned, guess, ipad) => Math.max(ipad ? 1 : 0, learned == null ? guess : learned);
  Q.setTarget = function (fps) {
    if (fps !== 30 && fps !== 60) return false;
    Q.target=fps; put(KF)(String(fps));
    for (const f of Q.subs) try { f(Q.tier,'target'); } catch(e) { console.warn('Quality',e); }
    return true;
  };
  // the GPU's own name (the page can usually read it), sorted into a first guess.""")
    rep("    const p = get(KP); Q.pick = p === '0' || p === '1' || p === '2' ? +p : p === 'auto' ? 'auto' : 0;\n    const phone = handheld(); Q.gpu = gpuName();",
        """    const p = get(KP);
    Q.ipad=Q.isIPad();
    const explicit = forced === '0' || forced === '1' || forced === '2';
    Q.pick = explicit ? +forced : p === '0' || p === '1' || p === '2' ? +p : 'auto';
    const fps=qs.get('fps'), storedFps=get(KF);
    Q.target = fps === '30' || fps === '60' ? +fps : storedFps === '30' || storedFps === '60' ? +storedFps : Q.ipad ? 30 : 60;
    const phone = handheld() || Q.ipad; Q.gpu = gpuName();""")
    rep("    Q.guess = g;",
        "    if (Q.ipad) { g=Math.max(g,1); why += ', iPad safe start'; }\n    Q.guess = g;")
    rep("    Q.tier = forced != null && LEVELS[+forced] ? +forced : Q.pick !== 'auto' ? Q.pick : learned != null ? learned : g;\n    Q.why = forced != null ? 'address' : Q.pick !== 'auto' ? 'picked' : learned != null ? 'remembered' : why;",
        """    Q.tier = Q.pick !== 'auto' ? Q.pick : Q.autoTier(learned,g,Q.ipad);
    Q.why = explicit ? 'address' : Q.pick !== 'auto' ? 'picked' : learned != null ? 'remembered' : why;""")
    rep("    if (!Q.auto()) return false;",
        "    if (!Q.auto() || (Q.ipad && d < 0 && Q.tier <= 1)) return false;")
    rep("    const a = get(KA), t = next !== 'auto' ? next : a === '0' || a === '1' || a === '2' ? +a : Q.guess;",
        "    const a = get(KA), t = next !== 'auto' ? next : Q.autoTier(a === '0' || a === '1' || a === '2' ? +a : null,Q.guess,Q.ipad);")
    # Keep existing caps and shadow presets. Fix the scale order: the cap is
    # computed at full resolution, then the adaptive scale is applied.
    rep("let k = Math.min(devicePixelRatio || 1, PL.maxDpr || 2, L.maxDpr) * Render.scale;",
        "let k = Math.min(devicePixelRatio || 1, PL.maxDpr || 2, L.maxDpr);")
    rep("if (px > cap) k *= Math.sqrt(cap / px);",
        "if (px > cap) k *= Math.sqrt(cap / px); k *= Render.scale;")
    # 30 target is a real cadence limit, not a promise of 30 hardware FPS.
    # No extra loop or busy-wait; do not alter the existing dt clamp.
    rep("  const raw = (now - lastT) / 1000, dt = clamp(raw, 1 / 240, 1 / 20); lastT = now;",
        """  const raw = (now - lastT) / 1000;
  if (Quality.target === 30 && raw < 1 / 30 - 0.002) return;
  const dt = clamp(raw, 1 / 240, 1 / 20); lastT = now;""")
    rep("try { tick(dt * App.resumeK, true); UI.frame(dt); govern(now, raw); }",
        "try { tick(dt * App.resumeK, true); UI.frame(dt); frMeasureFrame(raw); govern(now, raw); }")
    rep("  if (!App.ready || App.paused || XR.active || document.hidden || App.previewVisible === false) { lastT = now;",
        "  if (!App.ready || App.paused || XR.active || document.hidden || App.previewVisible === false) { lastT = now; frResetSample();")
    rep("function govern(now, raw) {",
        """const FrSample={seconds:0,frames:0};
function frResetSample(){
  FrSample.seconds=FrSample.frames=0;
  Gov.acc=Gov.n=0; Gov.t0=0; Gov.slow=Gov.fast=Gov.calm=0;
}
function frMeasureFrame(raw){
  if (!(raw>0)) return;
  FrSample.seconds+=raw;FrSample.frames++;
  if(FrSample.seconds<1)return;
  const fps=FrSample.frames/FrSample.seconds;
  Quality.metrics={fps:Math.round(fps*10)/10,target:Quality.target,tier:Quality.tier,
    scale:Render.scale,width:Render.W,height:Render.H,backend:App.gfx?.caps?.backend||null,
    samples:FrSample.frames,elapsed:FrSample.seconds};
  FrSample.seconds=FrSample.frames=0;
  const el=document.getElementById('fr-fps-meter');
  if(el) {
    el.hidden=!(Quality.ipad||QS.get('perf')==='1');
    const text=Math.round(fps)+' FPS / '+Quality.target+' · '+Math.round(Render.scale*100)+'%';
    if(el.textContent!==text)el.textContent=text;
    el.title=Render.W+' × '+Render.H+' · '+(Quality.metrics.backend||'');
  }
}
function govern(now, raw) {""")
    rep("  if (!Gov.on || raw > 1) return;",
        "  if (!Gov.on || !(raw > 0)) return;")
    rep("  if (avg > 1 / 50) { Gov.slow++; Gov.fast = 0; } else if (avg < 1 / 57)",
        "  const slowFps=Quality.target===30?27:50, fastFps=Quality.target===30?29:57;\n  if (avg > 1 / slowFps) { Gov.slow++; Gov.fast = 0; } else if (avg < 1 / fastFps)")
    rep("avg > 1 / 36 ? 0.8 : 0.9","avg > 1 / (Quality.target===30?20:36) ? 0.8 : 0.9")
    rep("  if (avg < 1 / 57 && Render.scale >= 1)","  if (avg < 1 / fastFps && Render.scale >= 1)")
    rep("Quality.on((t, from) => { if (from === 'pick') { Render.scale = 1; Gov.slow = Gov.fast = Gov.downs = Gov.calm = 0; } App.applyQuality(); });",
        """Quality.on((t, from) => {
  if(from==='target'){frResetSample();return;}
  if (from === 'pick') { Render.scale = 1; Gov.slow = Gov.fast = Gov.downs = Gov.calm = 0; frResetSample(); }
  App.applyQuality();
});""")
    # FPS mode buttons use original settings handler and its real aria state.
    rep("tx('data-act', 'q', Quality.pick !== 'auto', Quality.label()) : '')));",
        "tx('data-act', 'q', Quality.pick !== 'auto', Quality.label()) + tx('data-act','fps30',Quality.target===30,'30 FPS') + tx('data-act','fps60',Quality.target===60,'60 FPS') : '')));")
    rep("else if (a === 'q') Quality.cycle(); else if (a === 'tut')",
        "else if (a === 'q') Quality.cycle(); else if (a === 'fps30' || a === 'fps60') Quality.setTarget(a==='fps30'?30:60); else if (a === 'tut')")
    rep("    if(d.act==='q'||b.id==='o-q')return typeof Quality!=='undefined'&&Quality.pick!=='auto';",
        "    if(d.act==='fps30'||d.act==='fps60')return Quality.target===+d.act.slice(3);\n    if(d.act==='q'||b.id==='o-q')return typeof Quality!=='undefined'&&Quality.pick!=='auto';")
    rep("navCard.innerHTML = '<div class=\"avz-routehud-mode\">自由滑行</div><div class=\"avz-mini-name\"></div><div class=\"avz-mini-meta\"></div>';",
        """navCard.innerHTML = '<div class="avz-routehud-mode">自由滑行</div><div class="avz-mini-name"></div><div class="avz-mini-meta"></div><small id="fr-fps-meter" hidden style="display:block;margin-top:3px;font:400 10px/1.3 system-ui,sans-serif;font-variant-numeric:tabular-nums;pointer-events:none">— FPS</small>';
    navCard.querySelector('#fr-fps-meter').style.removeProperty('display');""")
    return src
