// Shared public procedural flat-lot renderer (editor, SDK, gallery).
const DreamLotScene=(()=>{
const palette={grass:0x8eaa75,gravel:0xc4b6a0,stone:0xa9a99f,sand:0xe6d0ab,water:0x538f86,wood:0x987651}
function build(T,lot,furniture){
 const root=new T.Group(), mats=new Map()
 function mat(color,roughness=.86){let m=mats.get(color);if(!m){m=new T.MeshStandardMaterial({color,roughness});mats.set(color,m)}return m}
 function mesh(group,geom,color,x,y,z){const m=new T.Mesh(geom,mat(color));m.position.set(x,y,z);m.castShadow=m.receiveShadow=true;group.add(m);return m}
 const box=(g,w,h,d,c,x,y,z)=>mesh(g,new T.BoxGeometry(w,h,d),c,x,y,z)
 const cyl=(g,r1,r2,h,c,x,y,z,n=12)=>mesh(g,new T.CylinderGeometry(r1,r2,h,n),c,x,y,z)
 const oval=(g,w,h,d,c,x,y,z)=>{const m=mesh(g,new T.SphereGeometry(1,12,8),c,x,y,z);m.scale.set(w/2,h/2,d/2);return m}
 const direct=(g,geo,col,x,y,z)=>mesh(g,geo,col,x,y,z)
 const centerX=lot.x+lot.size/2,centerZ=lot.z+lot.size/2
 box(root,lot.size,.26,lot.size,0x8a8270,centerX,-.16,centerZ)
 const turf=box(root,lot.size,.035,lot.size,palette[lot.ground],centerX,-.0375,centerZ)
 if(lot.ground==='grass'&&typeof document!=='undefined'){
   const tile=document.createElement('canvas');tile.width=tile.height=256;const ctx=tile.getContext('2d')
   ctx.fillStyle='#a2ae7e';ctx.fillRect(0,0,256,256);let seed=123456
   const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
   for(let i=0;i<9500;i++){const x=rnd()*256,y=rnd()*256;ctx.strokeStyle=['#4f704244','#b9c68b88','#72935777','#d6d9ac55'][i%4];ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+(rnd()-.5)*3,y-1-rnd()*4);ctx.stroke()}
   const tex=new T.CanvasTexture(tile);tex.colorSpace=T.SRGBColorSpace;tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(lot.size/2,lot.size/2);tex.anisotropy=4
   // Texture belongs to this scene only.
   turf.material=turf.material.clone();turf.material.color.set(0xffffff);turf.material.map=tex
 }
 for(const [i,p] of lot.patches.entries()){
   const y=.006+i*.00012
   const g=new T.Group();g.position.set(p.x,y,p.z);g.rotation.y=(p.angle??0)*Math.PI/180;root.add(g)
   if(p.shape==='ellipse'){
     const m=cyl(g,.5,.5,.009,palette[p.material],0,0,0,64);m.scale.set(p.w,1,p.d)
   }else box(g,p.w,.009,p.d,palette[p.material],0,0,0)
   if(p.material==='stone'||p.material==='wood'){
     const nx=Math.min(18,Math.max(1,Math.round(p.w/.55))),nz=Math.min(28,Math.max(1,Math.round(p.d/.55)))
     for(let a=0;a<nx;a++)for(let b=0;b<nz;b++){
       const px=(a+.5)*p.w/nx-p.w/2,pz=(b+.5)*p.d/nz-p.d/2
       if(p.shape==='ellipse'&&(px/(p.w/2))**2+(pz/(p.d/2))**2>.78)continue
       box(g,p.w/nx-.022,.013,p.d/nz-.022,[0xc9c4b6,0xbdb9ad,0xb0afa5,0xcac8bc,0xbabbb2][(a*13+b*7)%5],px,.01,pz)
     }
   }
   if(p.material==='water'){
     const rim=p.shape==='ellipse'?new T.TorusGeometry(.5,.018,6,64):null
     if(rim){
       const m=direct(g,rim,0xa4a396,0,.02,0);m.rotation.x=Math.PI/2;m.scale.set(p.w,p.d,1)
       for(let i=0;i<32;i++){const a=i/32*Math.PI*2;const r=direct(g,new T.DodecahedronGeometry(.10,0),[0xaaa99b,0x969b90,0xc4c1b2][i%3],Math.cos(a)*p.w/2,.035,Math.sin(a)*p.d/2);r.scale.set(1.55,.65,1);r.rotation.y=a}
       for(let i=0;i<6;i++){const a=i*2.399963;const r=direct(g,new T.TorusGeometry(.18+i*.022,.0025,4,32),0x88b7ab,Math.cos(a)*p.w*.19,.013,Math.sin(a)*p.d*.19);r.rotation.x=Math.PI/2;r.scale.set(1.35,.65,1)}
     }
     else{box(g,p.w,.05,.09,0xa4a396,0,.02,-p.d/2);box(g,p.w,.05,.09,0xa4a396,0,.02,p.d/2);box(g,.09,.05,p.d,0xa4a396,-p.w/2,.02,0);box(g,.09,.05,p.d,0xa4a396,p.w/2,.02,0)}
   }
 }
 for(const o of lot.objects){
   const g=new T.Group();g.position.set(o.x,.016,o.z);g.rotation.y=o.angle*Math.PI/180;g.scale.set(o.w,o.h,o.d);root.add(g)
   if(globalThis.DreamNativeLandscape?.build(T,g,o.kind)||globalThis.DreamNativeFantasy?.build(T,g,o.kind))continue
   if(o.kind==='bamboo'){
     for(let i=0;i<11;i++){
       const k=i*2.399963,x=(.10+.024*i)*Math.cos(k),z=(.10+.024*i)*Math.sin(k),h=.7+(i%4)*.095
       cyl(g,.012,.019,h,[0x496e3c,0x6c8946,0x87a05a][i%3],x,h/2,z,9)
       for(let j=1;j<=4;j++){
         cyl(g,.023,.023,.008,0x91a065,x,h*j/5,z,9)
         const angle=k+j*1.4
         for(let v=0;v<5;v++){const va=angle+v*.52;const leaf=oval(g,.20,.009,.05, [0x729755,0x4d793e,0x91ac68][v%3],x+(.085+.024*v)*Math.cos(va),h*j/5+.032+v*.018,z+(.085+.024*v)*Math.sin(va));leaf.rotation.y=-va;leaf.rotation.z=.18+(v%2)*.08}
       }
     }
   }else if(o.kind==='pine'){
     const trunk=cyl(g,.047,.075,.82,0x79543c,0,.41,0);trunk.rotation.z=.10
     for(let i=0;i<7;i++){
       const a=i*2.399963,h=.35+i*.083,r=.41-i*.032,x=Math.cos(a)*r*.68,z=Math.sin(a)*r*.68
       const vec=new T.Vector3(x,.12,z),branch=cyl(g,.018,.035,vec.length(),0x806048,x/2,h-.06,z/2,8);branch.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),vec.normalize())
       for(let k=0;k<7;k++){const b=k*2.399963,rad=.04+.018*k;oval(g,r*.86,.095,r*.67,[0x365e47,0x4e7655,0x628663][(i+k)%3],x+rad*Math.cos(b),h+.02+(k%3)*.022,z+rad*Math.sin(b))}
     }
   }else if(o.kind==='rock'){
     for(let i=0;i<4;i++){const m=direct(g,new T.DodecahedronGeometry(.28,0),[0x9d9e91,0x7e877f,0xb8b8a9][i%3],(i%2-.5)*.42,.19+i*.035,Math.sin(i*3)*.18);m.scale.set(1.2,1.0+i*.3,.8);m.rotation.set(i*.19,i*.7,i*.23)}
   }else if(o.kind==='stone-lantern'){
     box(g,.76,.12,.76,0xa5a294,0,.06,0);cyl(g,.15,.23,.43,0x969589,0,.33,0,8)
     box(g,.63,.095,.63,0xb5b2a2,0,.59,0);box(g,.36,.19,.36,0xf5d38c,0,.73,0)
     for(const x of [-.23,.23])for(const z of [-.23,.23])box(g,.075,.23,.075,0x868779,x,.74,z)
     const cap=cyl(g,.06,.49,.19,0x8e9387,0,.96,0,4);cap.rotation.y=Math.PI/4
   }else if(o.kind==='fence'){
     const count=Math.max(3,Math.ceil(o.w/1.1)+1)
     for(let i=0;i<count;i++){
       const x=-.47+i*.94/(count-1),pw=Math.min(.075,.13/o.w)
       box(g,pw,1,.48,0x75604a,x,.5,0);box(g,pw*1.28,.06,.65,0x9b815d,x,1.01,0)
       box(g,pw*1.12,.07,.59,0x5d513f,x,.08,0)
     }
     for(const y of [.27,.77]){box(g,1,.075,.19,0x947458,0,y,0);box(g,1,.025,.24,0xab8c64,0,y+.046,0)}
   }else if(o.kind==='bench'){
     for(const x of [-.36,.36])box(g,.12,.62,.74,0x8b8b81,x,.31,0)
     for(let i=0;i<4;i++)box(g,1,.12,.18,0x9c754e,0,.67,-.36+i*.24)
   }else if(o.kind==='lotus'){
     for(let i=0;i<3;i++){
       const a=i*2.4,x=.3*Math.cos(a),z=.3*Math.sin(a)
       oval(g,.42,.07,.35,0x66985f,x,.08,z)
       for(let j=0;j<7;j++){const b=j*Math.PI*2/7;const p=oval(g,.18,.14,.075,0xf2b5bf,x+.07*Math.cos(b),.24,z+.07*Math.sin(b));p.rotation.y=b;p.rotation.z=.4}
       oval(g,.075,.084,.075,0xf4cc6c,x,.27,z)
     }
   }
 }
 if(furniture)for(const row of lot.items)root.add(furniture(row))
 root.name='独立平面地皮'
 return root
}
return {build}
})()
if(typeof module!=='undefined')module.exports=DreamLotScene
