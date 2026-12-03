"""Use native cable circuits for the verified bidirectional cross-valley Arméra chairlift."""
def patch_domain_transfer(src):
    def rep(old,new):
        nonlocal src
        if src.count(old)!=1:raise ValueError("domain transfer anchor mismatch: "+old[:100])
        src=src.replace(old,new,1)
    rep("s3, name: Lf.n }); nch += nc;", "s3, name: Lf.n, id:Lf.id }); nch += nc;")
    rep("start(name) { const C = T.car, L = CAR.find(q => q.name === name); if (!L || C.run < 0.5) return false; const base = L.speed * C.clk + L.phase + (L.boost || 0); let bi = 0, bu = 1e9; for (let i = 0; i < L.nc; i++) { const u = (i * L.gap + base) % L.loop; if (u > 3 && u < bu) { bu = u; bi = i; } } C.ride = { L, i: bi, mul: Math.max(1, Math.min(9, L.len / 45 / L.speed)) }; return true; },",
        """start(name,id,reverse=false) {
          const C=T.car,L=CAR.find(q=>id?q.id===id:q.name===name);
          if(!L||C.run<.5)return false;
          const offset=reverse?L.len+Math.PI*L.arm:0;
          const base=L.speed*C.clk+L.phase+(L.boost||0);
          let bi=-1,bu=Infinity;
          for(let i=0;i<L.nc;i++){
            const u=(i*L.gap+base)%L.loop,rel=(u-offset+L.loop)%L.loop;
            if(rel>=0&&rel<L.len&&rel<bu){bu=rel;bi=i;}
          }
          if(bi<0)return false;
          C.ride={L,i:bi,offset,progress:bu,lastU:(bi*L.gap+base)%L.loop,reverse,mul:Math.max(1,Math.min(9,L.len/45/L.speed))};
          return true;
        },""")
    rep("pos() { const C = T.car, R = C.ride; if (!R) return null; const L = R.L, u = (R.i * L.gap + L.speed * C.clk + L.phase + (L.boost || 0)) % L.loop; place(L, Math.min(u, L.len - 0.5)); return [pl[0], pl[1], pl[2], pl[3], pl[4], u / L.len, L.type]; },",
        """pos(){
          const C=T.car,R=C.ride;if(!R)return null;
          const L=R.L,u=(R.i*L.gap+L.speed*C.clk+L.phase+(L.boost||0))%L.loop;
          R.progress+=Math.max(0,(u-R.lastU+L.loop)%L.loop);R.lastU=u;
          place(L,R.offset+Math.min(R.progress,L.len-.5));
          return [pl[0],pl[1],pl[2],pl[3],pl[4],R.progress/L.len,L.type];
        },""")
    rep("  const frTouch = () => coarse() || navigator.maxTouchPoints > 0;",
        """  const frTouch = () => coarse() || navigator.maxTouchPoints > 0;
  // Only the reviewed OSM id with oneway=no gets a reverse boarding option.
  // Never create a duplicate physical lift or pretend a zip line is a transfer.
  const frTransferIds=new Set(FR_RESORT.bidirectionalLiftIds||[]);
  const frLiftOptions=lifts.concat(lifts.filter(l=>frTransferIds.has(l.osmId)).map(l=>Object.assign({},l,{
    p:l.p.slice().reverse(),r:l.r.slice().reverse(),a0:l.a1,a1:l.a0,frReverse:true
  })));
  const frCanBoard=l=>l.a1-l.a0>20||frTransferIds.has(l.osmId);
  const frNearestLift=(x,z,max=34)=>{
    let best=null,dist=max*max;
    for(const l of frLiftOptions){
      if(!frCanBoard(l))continue;
      const b=l.p[0],d=(b[0]-x)**2+(b[1]-z)**2;
      if(d<dist){best=l;dist=d;}
    }
    return best;
  };""")
    rep("""    const p=Game.s.p;
    let best=null, dist=34*34;
    for (const l of lifts) {
      if (l.a1-l.a0<=20) continue;
      const b=l.p[0], d=(b[0]-p[0])**2+(b[1]-p[2])**2;
      if(d<dist){best=l;dist=d;}
    }""","    const p=Game.s.p, best=frNearestLift(p[0],p[2]);")
    rep("if(!q){delete frLiftBtn.dataset.action;delete frLiftBtn.dataset.lift;return;}",
        "if(!q){delete frLiftBtn.dataset.action;delete frLiftBtn.dataset.lift;delete frLiftBtn.dataset.liftId;delete frLiftBtn.dataset.direction;return;}")
    rep("frLiftBtn.dataset.action=q.kind;frLiftBtn.dataset.lift=q.lift.n;",
        "frLiftBtn.dataset.action=q.kind;frLiftBtn.dataset.lift=q.lift.n;frLiftBtn.dataset.liftId=q.lift.id;frLiftBtn.dataset.direction=q.lift.frReverse?'reverse':'forward';")
    rep("AVZ.lift.start(l.n)","AVZ.lift.start(l.n,l.id,!!l.frReverse)")
    rep("nearLift = null; for (const l of lifts) { const b = l.p[0]; if ((b[0] - px) ** 2 + (b[1] - pz) ** 2 < 34 * 34 && l.a1 - l.a0 > 20) { nearLift = l; break; } }",
        "nearLift = frNearestLift(px,pz);")
    rep("let ld = 1e18; outL = null; for (const l of lifts) { if (l.a1 - l.a0 <= 20) continue; const b = l.p[0], d = (b[0] - px) ** 2 + (b[1] - pz) ** 2; if (d < ld) { ld = d; outL = l; } }",
        "outL = frNearestLift(px,pz,Infinity);")
    return src
