// Original native structural components for Dream Workshop. Metered wall
// apertures/roof outlines are supplied by the architecture engine: no furniture IDs.
'use strict'
const DreamNativeArchitecture=(()=>{
 const texCache=new WeakMap()
 const hues={wood:0x603b31,mid:0x824b3b,dark:0x442e2b,gold:0xb49254,stone:0xa7a398,jade:0x8fae9e}
 function mesh(T,g,geometry,material,name){const m=new T.Mesh(geometry,material);m.name=name||'';m.castShadow=m.receiveShadow=true;g.add(m);return m}
 function batch(T,g,colors){
  const map=new Map(),mats=new Map()
  function add(geo,color,x=0,y=0,z=0,rz=0,ry=0){
   if(!map.has(color))map.set(color,{v:[],n:[],i:[]})
   const a=map.get(color),o=a.v.length/3
   if(rz)geo.rotateZ(rz);if(ry)geo.rotateY(ry);geo.translate(x,y,z)
   if(!geo.attributes.normal)geo.computeVertexNormals()
   const p=geo.attributes.position,n=geo.attributes.normal
   for(let i=0;i<p.count;i++){a.v.push(p.getX(i),p.getY(i),p.getZ(i));a.n.push(n.getX(i),n.getY(i),n.getZ(i))}
   if(geo.index)for(const i of geo.index.array)a.i.push(i+o);else for(let i=0;i<p.count;i++)a.i.push(i+o)
   geo.dispose()
  }
  function box(w,h,d,x,y,z,c,rz=0,ry=0){if(w>0&&h>0&&d>0)add(new T.BoxGeometry(w,h,d),c,x,y,z,rz,ry)}
  function cyl(rt,rb,h,x,y,z,c,sides=12){add(new T.CylinderGeometry(rt,rb,h,sides),c,x,y,z)}
  function finish(name){
   for(const [c,a] of map){const geo=new T.BufferGeometry()
    geo.setAttribute('position',new T.Float32BufferAttribute(a.v,3));geo.setAttribute('normal',new T.Float32BufferAttribute(a.n,3));geo.setIndex(a.i)
    geo.computeBoundingSphere()
    const mat=new T.MeshStandardMaterial({color:c,roughness:c===hues.gold?.35:.70,metalness:c===hues.gold?.35:0})
    mats.set(c,mat);mesh(T,g,geo,mat,name)
   }
  }
  return {box,cyl,add,finish}
 }
 function bar(b,x1,y1,x2,y2,z,t,d,c){
  const dx=x2-x1,dy=y2-y1,L=Math.hypot(dx,dy)
  b.box(L,t,d,(x1+x2)/2,(y1+y2)/2,z,c,Math.atan2(dy,dx))
 }
 function frame(b,x,y,w,h,th,d,c,z=0){
  b.box(w,th,d,x,y-h/2+th/2,z,c);b.box(w,th,d,x,y+h/2-th/2,z,c)
  b.box(th,h-2*th,d,x-w/2+th/2,y,z,c);b.box(th,h-2*th,d,x+w/2-th/2,y,z,c)
 }
 function fret(b,cx,cy,w,h,z,rows,cols,color){
  const ww=w/cols,hh=h/rows,t=Math.min(.021,ww*.075,hh*.075)
  for(let i=0;i<=cols;i++)b.box(t,h,.038,cx-w/2+i*ww,cy,z,color)
  for(let j=0;j<=rows;j++)b.box(w,t,.038,cx,cy-h/2+j*hh,z,color)
  for(let i=0;i<cols;i++)for(let j=0;j<rows;j++){
   const x=cx-w/2+(i+.5)*ww,y=cy-h/2+(j+.5)*hh
   const a=ww*.235,d=hh*.235
   // Four stepped interlocked corners enclosing an actual open diamond.
   bar(b,x-a,y,x,y+d,z,t,.037,color);bar(b,x,y+d,x+a,y,z,t,.037,color)
   bar(b,x+a,y,x,y-d,z,t,.037,color);bar(b,x,y-d,x-a,y,z,t,.037,color)
   for(const k of [-1,1]){bar(b,x+k*a,y,x+k*ww*.5,y,z,t,.037,color);bar(b,x,y+k*d,x,y+k*hh*.5,z,t,.037,color)}
  }
 }
 function latticeWindow(T,g,w,curtains,depth){
  const b=batch(T,g),h=1.64,s=.86,cy=s+h/2,d=Math.max(.07,depth)
  frame(b,0,cy,w+.15,h+.15,.085,d+.045,hues.dark)
  frame(b,0,cy,w+.045,h+.045,.041,d+.059,hues.mid)
  frame(b,0,cy,w-.07,h-.07,.055,.09,hues.wood)
  b.box(.055,h-.12,.095,0,cy,0,hues.wood)
  for(const sign of [-1,1]){
   const x=sign*(w-.21)/4,pw=(w-.25)/2
   frame(b,x,cy,pw,h-.20,.035,.068,hues.mid)
   fret(b,x,cy,pw-.07,h-.26,0,3,2,hues.wood)
   b.box(pw-.035,.025,.055,x,s+.11,0,hues.gold)
  }
  b.box(w+.20,.057,d+.13,0,s-.039,0,hues.dark)
  b.box(w+.13,.018,d+.15,0,s-.007,0,hues.mid)
  b.finish('中式棂窗 · 木格与窗套')
  // Slight transparent pale jade tone, no opaque scenery image. Real wall aperture remains open.
  const glass=new T.Mesh(new T.PlaneGeometry(w-.19,h-.19),new T.MeshStandardMaterial({color:0xb5d2c1,transparent:true,opacity:.13,depthWrite:false,side:T.DoubleSide}))
  glass.position.set(0,cy,0);g.add(glass)
  if(curtains){
   const c=batch(T,g),z=d/2+.12,upper=s+h+.11
   c.box(w+.46,.034,.034,0,upper,z,hues.gold)
   for(const sign of [-1,1]){
    c.box(.04,.09,.09,sign*(w/2+.19),upper,z,hues.gold)
    for(let i=0;i<7;i++){
     const x=sign*(w/2+.11-i*.058),height=h*.94
     c.box(.073,height,.049+(i%2)*.035,x,upper-.05-height/2,z-.024, i%2?0xe9e2c9:0xd9d1b8)
    }
   }
   c.finish('可选浅色束帘')
  }
 }
 function latticeDoor(T,g,w,open,depth){
  const h=2.2,half=w/2,d=Math.max(.07,depth),b=batch(T,g)
  for(const sign of [-1,1]){
   b.box(.095,h+.065,d+.066,sign*(half+.029),(h+.065)/2,0,hues.dark)
   b.box(.026,h-.06,d+.083,sign*(half-.043),(h-.06)/2,0,hues.mid)
   b.box(.12,.17,d+.11,sign*(half+.032),.085,0,hues.stone)
  }
  b.box(w+.15,.105,d+.078,0,h+.032,0,hues.dark)
  b.box(w+.11,.033,d+.10,0,h-.018,0,hues.gold)
  b.finish('落地双扇棂门 · 门框')
  const leafW=half-.048,lo=.018,hi=h-.042
  for(const sign of [-1,1]){
   const panel=new T.Group(),hinge=sign*(half-.024)
   panel.position.set(hinge,0,d/2-.016)
   panel.rotation.y=open?sign*Math.PI*.46:0
   g.add(panel)
   const a=batch(T,panel),x=-sign*leafW/2
   frame(a,x,(lo+hi)/2,leafW,hi-lo,.055,.072,hues.mid)
   a.box(leafW-.10,.68,.055,x,.415,0,hues.wood)
   frame(a,x,.415,leafW-.16,.55,.024,.070,hues.gold)
   a.box(leafW,.065,.076,x,.8,0,hues.mid)
   fret(a,x,1.46,leafW-.115,1.22,0,3,2,hues.dark)
   for(const z of [-.045,.045]){
    const grip=-sign*(leafW-.09)
    a.box(.033,.18,.018,grip,.98,z,hues.gold)
    a.add(new T.TorusGeometry(.033,.007,6,18),hues.gold,grip,.955,z)
   }
   a.finish('可开启棂门门扇')
  }
 }
 function colonnade(T,g,length,height=2.85){
  if(!(length>0&&height>=2.5))return
  const b=batch(T,g),post=Math.min(.21,length*.23),h=height
  b.box(length,.23,.26,0,h-.115,0,hues.dark)
  b.box(length,.065,.33,0,h-.253,0,hues.mid)
  b.box(length,.027,.35,0,h-.282,0,hues.gold)
  const margin=Math.min(.22,length*.22),span=Math.max(0,length-2*margin),bays=Math.max(1,Math.ceil(span/2.7))
  const xs=length<.65?[0]:Array.from({length:bays+1},(_,i)=>-span/2+i*span/bays)
  for(const x of xs){
   b.cyl(post*.73,post*.89,.10,x,.05,0,hues.stone,12)
   b.cyl(post*.60,post*.73,.09,x,.145,0,hues.stone,12)
   b.cyl(post*.45,post*.50,h-.63,x,(h-.63)/2+.19,0,hues.mid,12)
   b.cyl(post*.58,post*.45,.11,x,h-.39,0,hues.dark,12)
   b.box(post*1.65,.10,.27,x,h-.34,0,hues.wood)
   b.box(post*2.15,.075,.31,x,h-.25,0,hues.dark)
  }
  b.finish('原生柱梁游廊 · 通透墙段')
 }
 // French neoclassical set, real dimensions. The opening contract stays rectangular,
 // with opaque spandrels closing the corners to create a true round-headed glazing.
 function europeanWindow(T,g,w,curtains,depth){
  const s=.86,top=2.5,d=Math.max(.07,depth),R=Math.min(w*.44,.77),spring=top-R,
   ivory=0xe6dcc8,shadow=0xc4b49b,wood=0x4b4039,bronze=0xb19359
  const b=batch(T,g),r=R-.075,innerSpring=spring
  // Structural rectangular perimeter and rounded recess; both elevations decorated.
  for(const sign of [-1,1]){
   b.box(.115,top-s+.03,d+.025,sign*(w/2-.055),(s+top)/2,0,ivory)
   b.box(.06,innerSpring-s,.09,sign*r,(s+innerSpring)/2,0,wood)
  }
  b.box(w+.24,.075,d+.17,0,s-.035,0,shadow);b.box(w+.31,.045,d+.23,0,s+.018,0,ivory)
  b.box(2*r,.058,.09,0,s+.065,0,wood)
  const arch=Array.from({length:25},(_,i)=>[r*Math.cos(i*Math.PI/24),spring+r*Math.sin(i*Math.PI/24)])
  for(let i=0;i<arch.length-1;i++)bar(b,...arch[i],...arch[i+1],0,.066,.10,wood)
  const outer=Array.from({length:19},(_,i)=>[R*Math.cos(i*Math.PI/18),spring+R*Math.sin(i*Math.PI/18)])
  for(const z of [-d/2-.032,d/2+.032]){
   for(let i=0;i<outer.length-1;i++)bar(b,...outer[i],...outer[i+1],z,.11,.075,ivory)
   for(const k of [-1,1])b.box(.11,spring-s,.092,k*R,(s+spring)/2,z,ivory)
   b.box(.12,.19,.102,0,top+.015,z,shadow)
  }
  b.box(.051,spring-s,.085,0,(s+spring)/2,0,wood)
  b.box(2*r,.047,.086,0,spring,0,wood)
  for(const k of [-1,1]){b.box(r-.025,.039,.078,k*r/2,s+.49,0,wood);bar(b,0,spring,k*r*.70,spring+r*.70,0,.038,.077,wood)}
  b.finish('法式拱窗 · 石拱与木窗格')
  const stone=new T.MeshStandardMaterial({color:ivory,roughness:.79,side:T.DoubleSide})
  // Spandrels are solid extruded masonry rather than a transparent rectangular pane.
  for(const sign of [-1,1]){
   const sh=new T.Shape();sh.moveTo(0,top);sh.lineTo(sign*w/2,top);sh.lineTo(sign*w/2,spring);sh.lineTo(sign*R,spring)
   for(let i=1;i<=24;i++){const a=i*Math.PI/48;sh.lineTo(sign*R*Math.cos(a),spring+R*Math.sin(a))}
   sh.closePath();const geo=new T.ExtrudeGeometry(sh,{depth:d,bevelEnabled:false,curveSegments:1});geo.translate(0,0,-d/2);mesh(T,g,geo,stone,'拱窗填角')
  }
  const glassShape=new T.Shape();glassShape.moveTo(-r,s+.08);glassShape.lineTo(r,s+.08);glassShape.lineTo(r,spring);glassShape.absarc(0,spring,r,0,Math.PI,false);glassShape.closePath()
  mesh(T,g,new T.ShapeGeometry(glassShape,24),new T.MeshStandardMaterial({color:0xc7e0e0,transparent:true,opacity:.17,depthWrite:false,side:T.DoubleSide}),'拱形玻璃')
  if(curtains){const c=batch(T,g),z=d/2+.12;c.box(w+.25,.035,.035,0,top+.105,z,bronze)
   for(const side of [-1,1])for(let n=0;n<5;n++)c.box(.085,1.55,.05+(.018*(n%2)),side*(w/2+.06-n*.065),1.62,z, n%2?0xd5c7aa:0xe8dfca)
   c.finish('可选香槟色帘')}
 }
 function europeanDoor(T,g,w,open,depth){
  const d=Math.max(.07,depth),h=2.2,half=w/2,ivory=0xe6dcc8,shade=0xb8a88d,wood=0x354b49,gold=0xb69455
  const b=batch(T,g)
  for(const k of [-1,1]){
   b.box(.13,h+.10,d+.09,k*(half+.04),h/2,0,ivory)
   b.box(.19,.15,d+.14,k*(half+.04),.075,0,shade)
   b.box(.19,.095,d+.15,k*(half+.04),h-.015,0,ivory)
   for(const z of [-d/2-.05,d/2+.05])b.box(.036,h-.23,.035,k*(half+.04),h/2,z,shade)
  }
  b.box(w+.29,.10,d+.16,0,h+.05,0,ivory)
  b.box(w+.34,.035,d+.22,0,h+.118,0,shade)
  for(const z of [-d/2-.09,d/2+.09]){
   bar(b,-w/2-.16,h+.14,0,h+.36,z,.062,.065,ivory)
   bar(b,0,h+.36,w/2+.16,h+.14,z,.062,.065,ivory)
  }
  b.finish('古典门套 · 山花檐口')
  for(const k of [-1,1]){
   const leaf=new T.Group();leaf.position.set(k*(half-.023),0,d/2-.018);leaf.rotation.y=open?k*Math.PI*.46:0;g.add(leaf)
   const l=batch(T,leaf),ww=half-.043,x=-k*ww/2
   l.box(ww,h-.059,.072,x,(h-.059)/2+.016,0,wood)
   for(const z of [-.047,.047])for(const [cy,hh] of [[.46,.61],[1.49,1.03]]){
    frame(l,x,cy,ww-.13,hh,.037,.029,shade,z);frame(l,x,cy,ww-.219,hh-.10,.018,.036,gold,z)
   }
   for(const z of [-.055,.055]){l.box(.04,.16,.035,-k*(ww-.083),1.04,z,gold);l.add(new T.SphereGeometry(.031,12,8),gold,-k*(ww-.083),1.04,z*1.4)}
   l.finish('墨绿雕框门扇')
  }
 }
 function europeanColonnade(T,g,length,height=2.85){
  if(!(length>0&&height>=2.5))return
  const b=batch(T,g),ivory=0xe3d8c3,shadow=0xbcae94,light=0xf5ecda,capH=Math.min(.44,height*.16)
  const postW=Math.min(.36,length*.65),r=postW*.33,baseH=.22,shaftH=height-capH-.27-baseH
  b.box(length,.18,.36,0,height-.09,0,ivory)
  b.box(length,.042,.42,0,height-.20,0,light)
  b.box(length,.05,.34,0,height-.244,0,shadow)
  // Dentils under moulded entablature; repeated in real geometry.
  const N=Math.max(1,Math.ceil(length/.18)),step=length/N
  for(let i=0;i<N;i++)b.box(step*.53,.055,.39,-length/2+(i+.5)*step,height-.284,0,light)
  const span=Math.max(0,length-postW),count=length<.70?0:Math.min(24,Math.max(1,Math.ceil(span/2.65)))
  const positions=count===0?[0]:Array.from({length:count+1},(_,i)=>-span/2+span*i/count)
  for(const x of positions){
   b.box(postW,.087,.33,x,.0435,0,ivory);b.cyl(r*1.40,r*1.48,.045,x,.1095,0,shadow,18)
   b.cyl(r*1.22,r*1.32,.085,x,.1745,0,light,20)
   // Ionic tapered shaft with 16 shallow longitudinal flutes.
   const rings=8,segments=64,P=[],I=[]
   for(let j=0;j<=rings;j++){const t=j/rings,rr=r*(1-.17*t+.032*Math.sin(Math.PI*t));for(let i=0;i<=segments;i++){const a=i/segments*2*Math.PI,flute=rr*(.93+.07*Math.cos(16*a));P.push(x+flute*Math.cos(a),baseH+shaftH*t,flute*Math.sin(a))}}
   for(let j=0;j<rings;j++)for(let i=0;i<segments;i++){const q=j*(segments+1)+i;I.push(q,q+segments+1,q+1,q+1,q+segments+1,q+segments+2)}
   const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(P,3));geo.setIndex(I);geo.computeVertexNormals();b.add(geo,ivory)
   const y=height-capH-.27
   b.cyl(r*1.23,r*.86,.055,x,y+.03,0,shadow,18);b.cyl(r*1.4,r*1.23,.07,x,y+.089,0,light,20)
   for(const k of [-1,1])for(const z of [-r*.59,r*.59])b.add(new T.TorusGeometry(r*.40,r*.105,7,18),shadow,x+k*r*.93,y+.16,z)
   b.box(postW,.095,.33,x,y+.25,0,ivory)
   b.box(postW,.12,.34,x,height-.33,0,light)
  }
  b.finish('爱奥尼柱廊 · 凹槽柱、涡卷柱头与齿饰檐口')
 }
 const colors={slate:[0x455b64,0x253c42],clay:[0xad593c,0x773728],moss:[0x40645a,0x213f39],coffee:[0x735444,0x4b352d],sand:[0xc5a37c,0x95714f]}
 function tileMap(T){
  if(texCache.has(T))return texCache.get(T)
  const c=document.createElement('canvas');c.width=128;c.height=128;const x=c.getContext('2d')
  x.fillStyle='#dadada';x.fillRect(0,0,128,128)
  for(let i=0;i<128;i++){const v=Math.floor(215+25*Math.sin(i/128*Math.PI*2));x.fillStyle='rgb('+[v,v,v].join(',')+')';x.fillRect(i,0,1,128)}
  x.fillStyle='#676767';x.fillRect(0,0,4,128);x.fillRect(0,0,128,8)
  x.fillStyle='#fff9';x.fillRect(8,8,3,120);x.fillRect(0,10,128,3)
  const t=new T.CanvasTexture(c);t.wrapS=t.wrapT=T.RepeatWrapping;t.colorSpace=T.SRGBColorSpace;t.anisotropy=4
  texCache.set(T,t);return t
 }
 function rectPart(part){
  const b=part.bounds,loop=part.loops?.[0]?.points
  if(!loop||part.loops.length!==1||b.width<1||b.depth<1)return false
  let a=0
  for(let i=0;i<loop.length;i++){const p=loop[i],q=loop[(i+1)%loop.length];a+=p[0]*q[1]-q[0]*p[1]
   if(!((Math.abs(p[0]-q[0])<1e-6&&(Math.abs(p[0]-b.l)<1e-6||Math.abs(p[0]-b.r)<1e-6))||(Math.abs(p[1]-q[1])<1e-6&&(Math.abs(p[1]-b.t)<1e-6||Math.abs(p[1]-b.b)<1e-6))))return false
  }
  return Math.abs(Math.abs(a)/2-b.width*b.depth)<1e-4
 }
 function roof(T,plan,height,config,fallback){
  const g=new T.Group();g.name='中式飞檐四坡顶';g.facadeEnds=[];let peak=height
  const [tile,edge]=colors[config.color]||colors.slate
  const tiles=new T.MeshStandardMaterial({color:tile,map:tileMap(T),roughness:.77,side:T.DoubleSide})
  const edgeMat=new T.MeshStandardMaterial({color:edge,roughness:.74})
  const trimMat=new T.MeshStandardMaterial({color:0x58352c,roughness:.75})
  const goldMat=new T.MeshStandardMaterial({color:0xb4975d,roughness:.42,metalness:.23})
  const v=(p)=>new T.Vector3(...p)
  function tube(parent,ps,r,mat){if(ps.length<2)return;const curve=new T.CatmullRomCurve3(ps.map(v));mesh(T,parent,new T.TubeGeometry(curve,Math.max(8,ps.length*3),r,7,false),mat)}
  for(const part of plan){
   if(!rectPart(part)){
    const old=fallback([part],height,{...config,kind:'hip'});g.add(old);peak=Math.max(peak,height+(old.userData.rise||0));g.userData.fallback=true;continue
   }
   const b=part.bounds,parent=new T.Group();g.add(parent)
   const hw=b.width/2,hd=b.depth/2
   // Keep independent neighboring rooflets from intersecting; inset and
   // back-to-back courtyards can have less than the usual half-metre eaves.
   const near=plan.filter(p=>p!==part).map(p=>{const q=p.bounds;return Math.max(0,q.l-b.r,b.l-q.r,q.t-b.b,b.t-q.b)})
   const clearance=near.length?Math.max(.04,Math.min(...near)*.45):.56
   const over=Math.min(.56,Math.min(hw,hd)*.24,clearance),X=hw+over,Z=hd+over
   const axis=hw>=hd?'x':'z',half=Math.min(hw,hd)
   const ry=height+.15,rise=Math.tan(config.pitch*Math.PI/180)*half
   const lift=Math.min(.32,.10+over*.38,rise*.38)
   const corners=[[-X,-Z],[X,-Z],[X,Z],[-X,Z]]
   const ridge=axis==='x'?Math.max(0,hw-hd):Math.max(0,hd-hw)
   const ends=axis==='x'?[[-ridge,0],[ridge,0],[ridge,0],[-ridge,0]]:[[0,-ridge],[0,-ridge],[0,ridge],[0,ridge]]
   const at=(i,u,t)=>{
    const j=(i+1)%4,f=(a,b)=>a+(b-a)*u,A=[f(corners[i][0],corners[j][0]),f(corners[i][1],corners[j][1])],B=[f(ends[i][0],ends[j][0]),f(ends[i][1],ends[j][1])]
    const curl=lift*(1-t)**3*Math.abs(2*u-1)**5
    return [b.cx+A[0]*(1-t)+B[0]*t,ry+rise*(.52*t+.48*t*t)+curl,b.cz+A[1]*(1-t)+B[1]*t]
   }
   const trim=batch(T,parent)
   // Structural perimeter fascia follows the wall-top bounds, with a sealed underside.
   trim.box(b.width+.12,.15,b.depth+.12,b.cx,height+.075,b.cz,hues.dark)
   for(const sign of [-1,1]){
    trim.box(b.width+.12,.11,.22,b.cx,height+.032,b.cz+sign*hd,hues.wood)
    trim.box(.22,.11,b.depth+.12,b.cx+sign*hw,height+.032,b.cz,hues.wood)
   }
   trim.finish('原生连续檐梁')
   for(let i=0;i<4;i++){
    const A=corners[i],B=corners[(i+1)%4],L=Math.hypot(A[0]-B[0],A[1]-B[1]),nu=Math.max(14,Math.ceil(L/.32)),nt=16
    const P=[],UV=[],I=[]
    for(let j=0;j<=nt;j++)for(let k=0;k<=nu;k++){const u=k/nu,t=j/nt;P.push(...at(i,u,t));UV.push(u*L/.26,t*half/.32)}
    for(let j=0;j<nt;j++)for(let k=0;k<nu;k++){const a=j*(nu+1)+k,b=a+1,c=a+nu+1,d=c+1;I.push(a,b,c,b,d,c)}
    const geom=new T.BufferGeometry();geom.setAttribute('position',new T.Float32BufferAttribute(P,3));geom.setAttribute('uv',new T.Float32BufferAttribute(UV,2));geom.setIndex(I);geom.computeVertexNormals()
    mesh(T,parent,geom,tiles,'弧形瓦面')
    const rim=Array.from({length:17},(_,k)=>at(i,k/16,0));tube(parent,rim,.045,edgeMat)
    tube(parent,Array.from({length:17},(_,k)=>at(i,0,k/16)),.055,edgeMat)
    // Close the projecting eaves to a straight horizontal underside; trim is visibly curved.
    const Q=[],J=[],V=[],F=[]
    for(let k=0;k<=16;k++){
     const p=at(i,k/16,0),u=k/16,wallA=[[-hw,-hd],[hw,-hd],[hw,hd],[-hw,hd]],a=wallA[i],b0=wallA[(i+1)%4]
     Q.push(...p,p[0],height+.025,p[2]);V.push(p[0],height+.025,p[2],b.cx+a[0]+(b0[0]-a[0])*u,height+.025,b.cz+a[1]+(b0[1]-a[1])*u)
    }
    for(let k=0;k<16;k++){const a=2*k;J.push(a,a+1,a+2,a+1,a+3,a+2);F.push(a,a+1,a+2,a+1,a+3,a+2)}
    const q=new T.BufferGeometry();q.setAttribute('position',new T.Float32BufferAttribute(Q,3));q.setIndex(J);q.computeVertexNormals()
    const mat=trimMat.clone();mat.side=T.DoubleSide;mesh(T,parent,q,mat,'飞檐封边')
    const soffit=new T.BufferGeometry();soffit.setAttribute('position',new T.Float32BufferAttribute(V,3));soffit.setIndex(F);soffit.computeVertexNormals();mesh(T,parent,soffit,new T.MeshStandardMaterial({color:0x8c6246,roughness:.85,side:T.DoubleSide}),'檐下木板')
   }
   const ridgeY=ry+rise
   const a=axis==='x'?[b.cx-ridge,ridgeY,b.cz]:[b.cx,ridgeY,b.cz-ridge],z=axis==='x'?[b.cx+ridge,ridgeY,b.cz]:[b.cx,ridgeY,b.cz+ridge]
   if(ridge>.02)tube(parent,[a,[b.cx,ridgeY+.035,b.cz],z],.074,edgeMat)
   for(const [k,p] of [a,z].entries()){
    if(k===1&&ridge<.02)continue
    const sign=k?1:-1,f=.14
    const crest=new T.Group();crest.position.set(...p);parent.add(crest)
    const q=batch(T,crest)
    q.cyl(.05,.12,.075,0,.035,0,hues.dark)
    q.cyl(.022,.047,.16,0,.145,0,hues.gold)
    q.finish('山脊收头')
    peak=Math.max(peak,ridgeY+.23)
   }
   peak=Math.max(peak,ry+rise,ry+lift)
  }
  g.userData.rise=peak-height
  return g
 }
 return {latticeWindow,latticeDoor,colonnade,europeanWindow,europeanDoor,europeanColonnade,roof,rectPart}
})()
if(typeof module!=='undefined')module.exports=DreamNativeArchitecture
if(typeof globalThis!=='undefined')globalThis.DreamNativeArchitecture=DreamNativeArchitecture
