"""Lossless large-domain data codecs. Exact f32 verification, no quantization."""
import base64,struct,copy
from itertools import groupby
GRID="f32-centimetre-predict-leb128-v1"
MASK="u8-rle-leb128-v1"
def b64(b):return base64.b64encode(b).decode("ascii")
def read(s):return base64.b64decode(s,validate=True)
def writevar(out,v):
    if not 0<=v<=0xffffffff:raise ValueError("varint overflow")
    while v>=128:out.append((v&127)|128);v>>=7
    out.append(v)
def readvar(raw,i):
    v=0
    for shift in (0,7,14,21,28):
        if i>=len(raw):raise ValueError("truncated varint")
        b=raw[i];i+=1
        if shift==28 and b>15:raise ValueError("varint overflow")
        v|=(b&127)<<shift
        if b<128:return v,i
    raise ValueError("invalid varint")
def predictor(q,i,nx):
    if i>=nx:
        return q[i-1]+q[i-nx]-q[i-nx-1] if i%nx else q[i-nx]
    return q[i-1] if i else 0
def encode_grid_exact(g,previous):
    n=g["nx"]*g["nz"];raw=read(g["h"])
    if g["fmt"]!="f32" or not 0<n<=900000 or len(raw)!=4*n:raise ValueError("bad raw grid")
    q=[];out=bytearray()
    for i,(v,) in enumerate(struct.iter_unpack("<f",raw)):
        x=round(v*100)
        if abs(x)>1000000 or struct.pack("<f",x/100)!=raw[i*4:i*4+4]:return previous
        delta=x-predictor(q,i,g["nx"]);q.append(x)
        writevar(out,2*delta if delta>=0 else -2*delta-1)
    e=dict(g,h=b64(out),codec=GRID)
    return e if len(e["h"])+len(GRID)+20<len(previous["h"]) else previous
def decode_grid_exact(g):
    n=g["nx"]*g["nz"]
    if g["fmt"]!="f32" or not 0<n<=900000:raise ValueError("bad grid")
    raw=read(g["h"]);out=bytearray(4*n);q=[];i=0
    for k in range(n):
        v,i=readvar(raw,i);x=predictor(q,k,g["nx"])+(v//2 if v%2==0 else -(v//2)-1)
        if abs(x)>1000000:raise ValueError("height overflow")
        q.append(x);struct.pack_into("<f",out,k*4,x/100)
    if i!=len(raw):raise ValueError("trailing grid bytes")
    r=dict(g,h=b64(out));del r["codec"];return r
def encode_mask(m):
    n=m["nx"]*m["nz"]
    if not 0<n<=2000000 or "codec" in m:raise ValueError("bad mask")
    e=dict(m,codec=MASK)
    for k in ("m","f"):
        raw=read(m[k])
        if len(raw)!=n:raise ValueError("mask length")
        out=bytearray()
        for v,group in groupby(raw):
            out.append(v);writevar(out,sum(1 for _ in group))
        e[k]=b64(out)
    return e if sum(len(e[k]) for k in ("m","f"))+50<sum(len(m[k]) for k in ("m","f")) else m
def decode_mask(m):
    if m.get("codec")!=MASK:raise ValueError("unknown mask codec")
    n=m["nx"]*m["nz"]
    if not 0<n<=2000000:raise ValueError("bad mask")
    r=dict(m);del r["codec"]
    for k in ("m","f"):
        raw=read(m[k]);out=bytearray();i=0
        while i<len(raw):
            v=raw[i];i+=1;c,i=readvar(raw,i)
            if c<=0 or len(out)+c>n:raise ValueError("invalid run")
            out.extend(bytes([v])*c)
        if len(out)!=n:raise ValueError("mask incomplete")
        r[k]=b64(out)
    return r
def encode_domain(raw,packed):
    if "gridRefs" in packed:raise ValueError("expected independent domain grids")
    out=copy.deepcopy(packed)
    out["grids"]=[encode_grid_exact(g,p) for g,p in zip(raw["grids"],packed["grids"],strict=True)]
    out["mask"]=encode_mask(raw["mask"])
    return out
JS=r"""
// Exact large-domain codecs; no changes to original geographic values.
function frRestoreDomain(D){
  const read=(src,state)=>{
    let v=0;
    for(let shift=0;shift<=28;shift+=7){
      if(state.i>=src.length)throw Error('Truncated domain varint');
      const b=src.charCodeAt(state.i++);
      if(shift===28&&b>15)throw Error('Domain varint overflow');
      v+=(b&127)*2**shift;
      if(b<128)return v;
    }
    throw Error('Invalid domain varint');
  };
  const b64=buf=>{
    let s='';for(let i=0;i<buf.length;i+=8192)s+=String.fromCharCode(...buf.subarray(i,i+8192));return btoa(s);
  };
  for(const g of D.grids){
    if(g.codec!=='f32-centimetre-predict-leb128-v1')continue;
    const n=g.nx*g.nz;
    if(g.fmt!=='f32'||!Number.isInteger(n)||n<=0||n>900000)throw Error('Bad domain grid');
    const src=atob(g.h),st={i:0},q=new Int32Array(n),out=new Uint8Array(4*n),view=new DataView(out.buffer);
    for(let i=0;i<n;i++){
      const p=i>=g.nx?(i%g.nx?q[i-1]+q[i-g.nx]-q[i-g.nx-1]:q[i-g.nx]):(i?q[i-1]:0);
      const v=read(src,st),x=p+(v%2===0?v/2:-(v+1)/2);
      if(Math.abs(x)>1000000)throw Error('Domain height overflow');
      q[i]=x;view.setFloat32(i*4,x/100,true);
    }
    if(st.i!==src.length)throw Error('Trailing domain grid bytes');
    g.h=b64(out);delete g.codec;
  }
  const m=D.mask;
  if(m&&m.codec){
    if(m.codec!=='u8-rle-leb128-v1')throw Error('Unknown domain mask');
    const n=m.nx*m.nz;
    if(!Number.isInteger(n)||n<=0||n>2000000)throw Error('Bad domain mask');
    for(const k of ['m','f']){
      const src=atob(m[k]),st={i:0},out=new Uint8Array(n);let pos=0;
      while(st.i<src.length){
        const v=src.charCodeAt(st.i++),c=read(src,st);
        if(c<=0||pos+c>n)throw Error('Bad domain mask run');
        out.fill(v,pos,pos+c);pos+=c;
      }
      if(pos!==n)throw Error('Incomplete domain mask');
      m[k]=b64(out);
    }
    delete m.codec;
  }
}
"""
if __name__=="__main__":
    import json,sys,subprocess
    raw=json.load(open(sys.argv[1]))
    from grid_codec import encode_grid,decode_data
    packed=dict(raw,grids=[encode_grid(g) for g in raw["grids"]])
    e=encode_domain(raw,packed)
    assert decode_data(e)==raw
    # Compare browser decoder on actual large grid and mask bytes.
    subset={k:e[k] for k in ("grids","mask")}
    node=JS+"\nconst d=JSON.parse(require('fs').readFileSync(0,'utf8'));frRestoreDomain(d);console.log(JSON.stringify(d));"
    actual=json.loads(subprocess.check_output(["node","-e",node],input=json.dumps(subset),text=True))
    assert actual=={k:raw[k] for k in ("grids","mask")}
    print(json.dumps({"passed":True,"rawMaskChars":sum(len(raw["mask"][k]) for k in ("m","f")),"packedMaskChars":sum(len(e["mask"][k]) for k in ("m","f")),"grids":[{"step":g["step"],"codec":g.get("codec"),"chars":len(g["h"])} for g in e["grids"]]}))
