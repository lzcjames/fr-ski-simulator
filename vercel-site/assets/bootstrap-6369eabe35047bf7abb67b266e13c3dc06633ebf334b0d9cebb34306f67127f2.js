// Restore exact IEEE-754 float words before the unchanged legacy engine boots.
function frRestoreHeights(g) {
  if (!Object.hasOwn(g, 'codec')) return g;
  if (g.codec !== 'f32-xor-leb128-v1' || g.fmt !== 'f32') throw Error('Unknown grid codec');
  const n = g.nx * g.nz;
  if (!Number.isInteger(n) || n <= 0 || n > 900000) throw Error('Invalid grid size');
  const src = atob(g.h), buf = new Uint8Array(n * 4), view = new DataView(buf.buffer);
  let i = 0, prev = 0;
  for (let k = 0; k < n; k++) {
    let v = 0;
    for (let shift = 0; shift <= 28; shift += 7) {
      if (i >= src.length) throw Error('Truncated grid');
      const b = src.charCodeAt(i++);
      if (shift === 28 && b > 15) throw Error('Grid word overflow');
      v |= (b & 127) << shift;
      if (b < 128) break;
    }
    prev = (prev ^ v) >>> 0;
    view.setUint32(k * 4, prev, true);
  }
  if (i !== src.length) throw Error('Trailing grid bytes');
  // Chunk to avoid argument limits on mobile browsers.
  let binary = '';
  for (let i = 0; i < buf.length; i += 8192) binary += String.fromCharCode(...buf.subarray(i, i + 8192));
  g.h = btoa(binary);
  delete g.codec;
  return g;
}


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

frRestoreDomain(AVZ_DATA);
AVZ_DATA.grids=AVZ_DATA.grids.map(frRestoreHeights);
if (AVZ_DATA.gridRefs) { const g=AVZ_DATA.grids; AVZ_DATA.grids=AVZ_DATA.gridRefs.map(i=>g[i]); delete AVZ_DATA.gridRefs; }
// Removed Avoriaz-only LiDAR building table.
// Removed old-resort data mutation.
// Removed old-resort data mutation.
// Removed old-resort data mutation.
