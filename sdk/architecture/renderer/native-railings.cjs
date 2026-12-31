// Original meter-scale Chinese architectural railings; direct wall-edge geometry.
// No external textures or furniture IDs. All elements respect the segment endpoints.
'use strict'
const DreamNativeRailings=(()=>{
 const styles=['jade-railing','red-lattice-railing','euro-balustrade']
 function batches(T,group,H,names){
  const records=new Map()
  function add(g,color,x,y,z,rz=0){
   if(rz)g.rotateZ(rz)
   g.translate(x,y,z)
   if(H!==1)g.scale(1,H,1)
   if(!g.attributes.normal)g.computeVertexNormals()
   let a=records.get(color)
   if(!a)records.set(color,a={p:[],n:[],i:[]})
   const p=g.attributes.position,n=g.attributes.normal,o=a.p.length/3
   for(let i=0;i<p.count;i++){a.p.push(p.getX(i),p.getY(i),p.getZ(i));a.n.push(n.getX(i),n.getY(i),n.getZ(i))}
   if(g.index)for(const i of g.index.array)a.i.push(o+i)
   else for(let i=0;i<p.count;i++)a.i.push(o+i)
   g.dispose()
  }
  const box=(w,h,d,x,y,z,c,rz=0)=>{if(w>0&&h>0&&d>0)add(new T.BoxGeometry(w,h,d),c,x,y,z,rz)}
  const cyl=(rt,rb,h,x,y,z,c,sides=12)=>{if(rt>0&&rb>0&&h>0)add(new T.CylinderGeometry(rt,rb,h,sides),c,x,y,z)}
  const lathe=(points,x,y,z,c)=>add(new T.LatheGeometry(points.map(([r,y])=>new T.Vector2(r,y)),12),c,x,y,z)
  function petal(w,h,d,x,y,z,c,rz=0){const g=new T.SphereGeometry(1,8,6);g.scale(w/2,h/2,d/2);add(g,c,x,y,z,rz)}
  function finish(){for(const [c,a] of records){
   const g=new T.BufferGeometry()
   g.setAttribute('position',new T.Float32BufferAttribute(a.p,3))
   g.setAttribute('normal',new T.Float32BufferAttribute(a.n,3))
   g.setIndex(a.i);g.computeBoundingBox();g.computeBoundingSphere()
   const m=new T.MeshStandardMaterial({color:c,roughness:names.jade?.54:.64,metalness:0})
   const o=new T.Mesh(g,m);o.name=names.name;o.castShadow=o.receiveShadow=true;group.add(o)
  }}
  return {box,cyl,lathe,petal,finish}
 }
 function stone(T,group,L,H){
  const pale=0xe4e4d8,shadow=0xb8c8bd,light=0xf0eee1,relief=0xcadacf
  const b=batches(T,group,H,{jade:true,name:'白玉莲纹石栏 · 须弥座及莲式望柱'})
  // A continuous low carved plinth and profiled top coping run from end to end.
  b.box(L,.085,.22,0,.0425,0,pale)
  b.box(L,.022,.192,0,.096,0,shadow)
  b.box(L,.061,.156,0,.1375,0,light)
  // Segment count limited for unusually long architectural edges.
  const postW=Math.min(.184,L*.24),capW=Math.min(.235,L*.32)
  const tiny=L<.30
  const n=tiny?0:Math.min(64,Math.max(1,Math.ceil((L-capW)/1.48)))
  const positions=n===0?[0]:Array.from({length:n+1},(_,i)=>-L/2+capW/2+(L-capW)*i/n)
  for(const x of positions){
   b.box(capW,.10,.246,x,.145,0,pale)
   b.box(Math.min(postW+.035,capW),.035,.215,x,.21,0,light)
   // octagonal shaft, square capital and tiered cap
   b.cyl(postW*.50,postW*.50,.576,x,.514,0,pale,8)
   b.box(postW,.038,.187,x,.818,0,relief)
   b.box(capW,.039,.24,x,.8565,0,pale)
   b.box(capW*.87,.026,.208,x,.889,0,light)
   const r=Math.min(capW*.46,.104)
   b.cyl(r*.78,r,.043,x,.9235,0,pale,8)
   b.cyl(r*.48,r*.78,.035,x,.9625,0,relief,8)
   b.petal(r*.91,.123,r*.91,x,.9885,0,light)
  }
  if(!tiny){
   b.box(L,.055,.182,0,.76,0,shadow)
   b.box(L,.058,.213,0,.8165,0,pale)
   b.box(L,.022,.206,0,.8565,0,light)
   b.box(L,.060,.147,0,.198,0,pale)
   for(let i=0;i<n;i++){
    const a=positions[i]+postW*.43,z=positions[i+1]-postW*.43,span=z-a
    if(span<=.04)continue
    const count=Math.min(16,Math.max(1,Math.ceil(span/.35)))
    const step=span/count
    // Carved lotus balusters have real gaps rather than a patterned solid slab.
    for(let j=0;j<count;j++){
     const x=a+(j+.5)*step,r=Math.min(.061,step*.23)
     b.lathe([[r,.225],[r,.246],[r*.69,.276],[r*.38,.34],[r*.65,.385],
      [r*.96,.418],[r,.463],[r*.64,.505],[r*.43,.552],[r*.46,.62],
      [r*.69,.685],[r,.725],[r,.735]],x,0,0,pale)
     for(const dir of [-1,1]){
      const z=dir*r*.60
      b.petal(r*.75,.105,r*.97,x,.448,z,light)
      b.petal(r*.66,.080,r*.82,x-r*.42,.434,z,relief,.46)
      b.petal(r*.66,.080,r*.82,x+r*.42,.434,z,relief,-.46)
     }
     b.box(r*1.72,.025,.137,x,.266,0,relief)
    }
   }
  }else{
   // Small wall nib: one pier fills the narrow edge without skewed spans.
   b.box(L,.06,.193,0,.816,0,pale)
  }
  b.finish()
 }
 function wood(T,group,L,H){
  const dark=0x5e3028,red=0x86443a,edge=0xa75c44,highlight=0xc18a69
  const b=batches(T,group,H,{jade:false,name:'朱木回纹栏杆 · 榫接格扇'})
  const capW=Math.min(.17,L*.34),postW=Math.min(.131,L*.28)
  const n=L<.26?0:Math.min(64,Math.max(1,Math.ceil((L-capW)/1.42)))
  const positions=n===0?[0]:Array.from({length:n+1},(_,i)=>-L/2+capW/2+(L-capW)*i/n)
  b.box(L,.053,.16,0,.0265,0,dark)
  b.box(L,.035,.13,0,.0705,0,edge)
  for(const x of positions){
   b.box(capW,.10,.179,x,.090,0,dark)
   b.box(postW,.806,.137,x,.543,0,red)
   b.box(postW*.80,.765,.143,x,.55,0,red)
   b.box(capW,.035,.192,x,.9625,0,dark)
   b.box(capW*.88,.039,.174,x,.9995,0,edge)
   b.box(capW*.74,.031,.151,x,1.0345,0,red)
  }
  b.box(L,.060,.142,0,.913,0,dark)
  b.box(L,.022,.174,0,.954,0,edge)
  b.box(L,.06,.13,0,.166,0,red)
  if(n){
   b.box(L,.033,.101,0,.2315,0,edge)
   b.box(L,.034,.101,0,.855,0,edge)
   b.box(L,.036,.085,0,.302,0,dark)
   // Open stepped geometric fret cells, repeated symmetrically. All members
   // connect to a rail or another member; no decorative disconnected islands.
   for(let i=0;i<n;i++){
    const a=positions[i]+postW*.42,z=positions[i+1]-postW*.42,span=z-a
    if(span<=.025)continue
    const count=Math.min(18,Math.max(1,Math.ceil(span/.42))),w=span/count
    const t=Math.min(.027,w*.16),d=.073,y0=.247,y1=.838,c=(y0+y1)/2
    const h=y1-y0
    function line(x1,Y1,x2,Y2,col){
     if(Math.abs(x1-x2)<1e-9)b.box(t,Math.abs(Y1-Y2)+t,.072,x1,(Y1+Y2)/2,0,col)
     else b.box(Math.abs(x1-x2)+t,t,d,(x1+x2)/2,Y1,0,col)
    }
    for(let j=0;j<=count;j++)line(a+j*w,y0,a+j*w,y1,red)
    for(let j=0;j<count;j++){
     const x=a+(j+.5)*w
     // Mirror pairs of orthogonal return keys, meeting an inner rectangular ring.
     const dx=w*.27,dy=h*.22
     for(const sx of [-1,1])for(const sy of [-1,1]){
      const ix=x+sx*dx,iy=c+sy*dy,ox=x+sx*w/2,oy=c+sy*h/2
      line(ix,iy,ox,iy,red)
      line(ix,c+sy*h*.085,ix,iy,red)
      line(x,c+sy*h*.085,ix,c+sy*h*.085,edge)
      line(x,oy,x,iy,red)
      line(x,iy,ix,iy,edge)
     }
     line(x,c-h*.085,x,c+h*.085,edge)
    }
   }
  }else b.box(L,.06,.13,0,.302,0,red)
  b.finish()
 }
 function european(T,group,L,H){
  const stone=0xe9dfcd,shade=0xbba991,light=0xf1e9da,b=batches(T,group,H,{jade:false,name:'意式瓶形石栏 · 连续压顶与车旋柱'})
  const pier=Math.min(.235,L*.8),n=L<.30?0:Math.min(48,Math.max(1,Math.ceil((L-pier)/1.9)))
  const xs=n===0?[0]:Array.from({length:n+1},(_,i)=>-L/2+pier/2+(L-pier)*i/n)
  b.box(L,.10,.29,0,.05,0,shade);b.box(L,.045,.31,0,.1225,0,light)
  b.box(L,.07,.20,0,.18,0,stone);b.box(L,.075,.25,0,.9225,0,stone);b.box(L,.042,.31,0,1.0,0,light);b.box(L,.029,.28,0,1.035,0,shade)
  for(const x of xs){b.box(pier,.15,.32,x,.15,0,stone);b.box(pier*.76,.66,.225,x,.52,0,stone);b.box(pier,.09,.31,x,.87,0,shade);b.box(pier,.055,.32,x,1.022,0,light)}
  for(let i=0;i<n;i++){
   const a=xs[i]+pier*.45,z=xs[i+1]-pier*.45,span=z-a;if(span<.04)continue
   const count=Math.max(1,Math.ceil(span/.28)),step=span/count,r=Math.min(.086,step*.35)
   for(let j=0;j<count;j++){const x=a+(j+.5)*step
    b.lathe([[r,.215],[r,.255],[r*.63,.28],[r*.42,.33],[r*.64,.39],[r*.99,.47],[r,.53],[r*.70,.60],[r*.36,.70],[r*.41,.78],[r*.8,.835],[r*.91,.875],[r*.91,.89]],x,0,0,stone)
    b.box(r*1.97,.032,.19,x,.231,0,shade)
   }
  }
  b.finish()
 }
 function build(T,group,length,style,height){
  if(!styles.includes(style))return false
  if(!Number.isFinite(length)||length<=0)return true
  const H=(Number.isFinite(height)&&height>0?height:1.05)/1.05
  if(style==='jade-railing')stone(T,group,length,H)
  else if(style==='euro-balustrade')european(T,group,length,H)
  else wood(T,group,length,H)
  return true
 }
 return {build}
})()
if(typeof module!=='undefined')module.exports=DreamNativeRailings
if(typeof globalThis!=='undefined')globalThis.DreamNativeRailings=DreamNativeRailings
