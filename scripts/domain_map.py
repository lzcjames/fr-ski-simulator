"""Show complete OSM inventory on the full-domain map, with unknown grades intact."""
def patch_domain_map(src):
    def rep(old,new):
        nonlocal src
        if src.count(old)!=1:raise ValueError("domain map anchor mismatch: "+old[:100])
        src=src.replace(old,new,1)
    rep("const routeInk=c=>routeType(c)==='branch'?BRANCH_COL:c.fun?PLAY_COL:DCOL[c.d];",
        "const routeInk=c=>routeType(c)==='branch'?BRANCH_COL:c.fun?PLAY_COL:(DCOL[c.d]||'#7b8794');")
    rep("const routeDash = (c,k=1) => routeType(c)==='park' ? [10/k,5/k] : routeType(c)==='branch' ? [9/k,4/k,1.5/k,4/k] : [];",
        "const routeDash = (c,k=1) => routeType(c)==='park' ? [10/k,5/k] : routeType(c)==='branch' ? [9/k,4/k,1.5/k,4/k] : (c.d==null||c.k==='connection')?[5/k,4/k]:[];")
    rep("const points=courses.flatMap(c=>c.r).concat(starts.map(startReal));",
        "const points=courses.flatMap(c=>c.r).concat(starts.map(startReal),FR_RESORT.fullDomain?pistes.flatMap(p=>p.r):[],FR_RESORT.fullDomain?lifts.flatMap(l=>l.r):[]);")
    rep("  for(const l of lifts)stroke(l.r,LIFT_COL,.8,[2,4],sel<0?.65:.22);",
        """  if(FR_RESORT.fullDomain)for(const p of pistes)stroke(p.r,routeInk(p),sel<0?1.35:.9,routeDash(p),sel<0?.85:.30);
  for(const l of lifts)stroke(l.r,LIFT_COL,.8,[2,4],sel<0?.65:.22);""")
    rep("    {label:'Free start',color:FREE_COL,shape:'diamond',kind:'free',on:type==='free'},",
        """    ...(FR_RESORT.fullDomain?[{label:'Unrated / connection',color:'#7b8794',shape:'dashed',kind:'unrated',on:false}]:[]),
    {label:'Free start',color:FREE_COL,shape:'diamond',kind:'free',on:type==='free'},""")
    rep("+ DCOL[d] + ';box-shadow:", "+ (DCOL[d]||'#7b8794') + ';box-shadow:")
    rep(":DNAME[hereD])+' · 海拔 '",":(DNAME[hereD]||'未分级雪道'))+' · 海拔 '")
    return src
