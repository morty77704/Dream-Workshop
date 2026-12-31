// Native landscape geometry, normalized to a 1 x 1 x 1 lot object.
// No external art, DOM, clock, network, or scene state is required.
// The caller owns the group and its scale; the renderer owns generated materials.
const DreamNativeLandscape = (() => {
  'use strict';
  const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
  function random(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}}
  // Merge transformed primitive buffers by material. The original shapes remain
  // individually designed but only one mesh is emitted per palette entry.
  function batch(T, group, palette) {
    const sets = new Map();
    function add(g, color, center=[0,0,0], scale=[1,1,1], rotation=null, quaternion=null) {
      if(!palette[color])throw Error('unknown landscape material '+color);
      const q=quaternion||new T.Quaternion().setFromEuler(new T.Euler(...(rotation||[0,0,0])));
      g.applyMatrix4(new T.Matrix4().compose(new T.Vector3(...center),q,new T.Vector3(...scale)));
      const p=g.attributes.position,n=g.attributes.normal;
      if(!n)g.computeVertexNormals();
      let dst=sets.get(color);
      if(!dst){dst={p:[],n:[],i:[]};sets.set(color,dst)}
      const offset=dst.p.length/3, normal=g.attributes.normal;
      for(let j=0;j<p.count;j++){
        dst.p.push(p.getX(j),p.getY(j),p.getZ(j));
        dst.n.push(normal.getX(j),normal.getY(j),normal.getZ(j));
      }
      if(g.index)for(const i of g.index.array)dst.i.push(i+offset);
      else for(let j=0;j<p.count;j++)dst.i.push(j+offset);
      g.dispose();
    }
    function box(x,y,z,w,h,d,m,rot=null){add(new T.BoxGeometry(w,h,d),m,[x,y,z],[1,1,1],rot)}
    function ell(x,y,z,w,h,d,m,rot=null){add(new T.SphereGeometry(.5,10,7),m,[x,y,z],[w,h,d],rot)}
    function rod(a,b,r0,r1,m,sides=9){
      const p=new T.Vector3(...a),q=new T.Vector3(...b),v=q.clone().sub(p),len=v.length();
      if(len<.00001)return;
      add(new T.CylinderGeometry(r1,r0,len,sides,1,false),m,
          p.add(q).multiplyScalar(.5).toArray(),[1,1,1],null,
          new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),v.normalize()));
    }
    function tapered(points,radii,m,sides=10){
      // Continuous variable-radius spline; smooth ring normals with separate
      // cap triangles. Less angular than stacking open cylinders.
      const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)));
      const count=Math.max(8,(points.length-1)*5), pos=[], index=[];
      for(let i=0;i<=count;i++){
        const t=i/count, c=curve.getPoint(t), dir=curve.getTangent(t).normalize();
        const ref=Math.abs(dir.z)>.92?new T.Vector3(1,0,0):new T.Vector3(0,0,1);
        const u=new T.Vector3().crossVectors(dir,ref).normalize(), v=new T.Vector3().crossVectors(dir,u).normalize();
        const k=t*(radii.length-1),lo=Math.min(radii.length-2,Math.floor(k)), r=radii[lo]+(radii[lo+1]-radii[lo])*(k-lo);
        for(let j=0;j<sides;j++){
          const a=j*Math.PI*2/sides;
          const pt=c.clone().addScaledVector(u,r*Math.cos(a)).addScaledVector(v,r*Math.sin(a));
          pos.push(pt.x,Math.max(.001,pt.y),pt.z)
        }
      }
      for(let i=0;i<count;i++)for(let j=0;j<sides;j++){
        const a=i*sides+j,b=i*sides+(j+1)%sides,c=(i+1)*sides+(j+1)%sides,d=(i+1)*sides+j;
        index.push(a,b,d,b,c,d)
      }
      for(let j=1;j<sides-1;j++)index.push(0,j+1,j,count*sides,count*sides+j,count*sides+j+1);
      const g=new T.BufferGeometry();
      g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(index);g.computeVertexNormals();
      add(g,m)
    }
    function finish(){
      // Correct the few millimetres of protrusion due to irregular stone facets
      // or round tile end caps while retaining ground and the declared center.
      const extent=[0,0,0,0];
      let lowY=Infinity,highY=-Infinity;
      for(const data of sets.values())for(let i=0;i<data.p.length;i+=3){
        extent[0]=Math.max(extent[0],Math.abs(data.p[i]));
        extent[1]=Math.max(extent[1],Math.abs(data.p[i+2]));
        lowY=Math.min(lowY,data.p[i+1]);highY=Math.max(highY,data.p[i+1]);
      }
      const dy=Math.max(0,-lowY),sx=Math.min(1,.499999/extent[0]),sz=Math.min(1,.499999/extent[1]);
      const sy=Math.min(1,.999999/(highY+dy));
      for(const [color,data] of sets){
        const g=new T.BufferGeometry();
        g.setAttribute('position',new T.Float32BufferAttribute(data.p,3));
        g.setAttribute('normal',new T.Float32BufferAttribute(data.n,3));
        g.setIndex(data.i);
        if(dy)g.translate(0,dy,0);
        if(sx!==1||sy!==1||sz!==1)g.scale(sx,sy,sz);
        g.computeBoundingBox();g.computeBoundingSphere();
        const mat=new T.MeshStandardMaterial({roughness:.92,metalness:0,...palette[color]});
        const mesh=new T.Mesh(g,mat);
        mesh.name=color;mesh.castShadow=mesh.receiveShadow=true;group.add(mesh)
      }
    }
    return {add,box,ell,rod,tapered,finish};
  }
  function plum(T,g) {
    const rng=random(71937);
    const b=batch(T,g,{
      bark:{color:0x685044},grain:{color:0x91735e},twig:{color:0x805e50},
      stone:{color:0xaba28d,flatShading:true},moss:{color:0x71865b},
      rose:{color:0xd98591},blush:{color:0xf0b6b3},cream:{color:0xffeade},anther:{color:0xedbd78},
      leaf:{color:0x687952}
    });
    // Base stones and fine exposed roots support the slightly reclining trunk.
    b.add(new T.DodecahedronGeometry(.5,0),'stone',[.018,.038,.006],[.265,.074,.228]);
    b.add(new T.DodecahedronGeometry(.5,0),'moss',[-.026,.064,.018],[.17,.026,.14]);
    for(const [x,z] of [[-.12,.09],[.15,.10],[-.075,-.12],[.12,-.10]]){
      b.tapered([[.026,.049,.002],[x*.45,.036,z*.45],[x,.009,z]],[.030,.019,.004],'bark',8)
    }
    b.tapered([[.026,.015,.002],[-.009,.13,.01],[-.058,.29,-.012],[-.03,.42,-.036],[.045,.56,-.014],[.015,.68,.002],[.065,.80,-.018]],[.054,.051,.045,.037,.029,.019,.006],'bark',13);
    b.tapered([[.042,.022,.034],[.017,.13,.048],[-.04,.28,.027],[-.015,.42,-.004],[.052,.54,.008]],[.009,.008,.007,.004,.002],'grain',7);
    const limbs=[
      {p:[[-.039,.28,-.012],[-.15,.40,-.035],[-.24,.51,-.057],[-.34,.60,-.092]],r:[.036,.025,.016,.006]},
      {p:[[-.031,.39,-.035],[.075,.48,-.065],[.23,.58,-.11],[.34,.68,-.128]],r:[.032,.023,.014,.005]},
      {p:[[.018,.53,-.015],[-.082,.65,.075],[-.21,.76,.11],[-.30,.84,.14]],r:[.023,.019,.009,.004]},
      {p:[[.027,.54,-.016],[.119,.63,.065],[.23,.72,.137],[.34,.80,.165]],r:[.025,.017,.010,.004]},
      {p:[[.032,.63,-.005],[.082,.73,-.095],[.12,.82,-.23],[.21,.88,-.33]],r:[.019,.013,.008,.003]},
      {p:[[-.015,.42,-.03],[-.10,.49,.08],[-.19,.58,.23],[-.25,.65,.34]],r:[.025,.018,.011,.004]},
      {p:[[.015,.68,.002],[.009,.80,.046],[-.036,.90,.067],[-.055,.94,.08]],r:[.015,.010,.006,.0025]}
    ];
    // Each branch has deliberately spaced secondary tips, leaving air between
    // blossom clusters so the irregular plum silhouette stays visible.
    function flower(pos,scale,variant) {
      const [x,y,z]=pos;
      const rot=new T.Quaternion().setFromEuler(new T.Euler((rng()-.5)*1.1+rng()*.4, rng()*Math.PI*2, rng()*Math.PI*2));
      const m=variant<.28?'rose':variant<.70?'blush':'cream';
      const delta=(u,v,w)=>new T.Vector3(u,v,w).applyQuaternion(rot);
      for(let k=0;k<5;k++){
        const a=k*Math.PI*2/5, p=delta(Math.cos(a)*.012*scale,Math.sin(a)*.012*scale,.0017*scale);
        const pq=rot.clone().multiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),a));
        b.add(new T.SphereGeometry(.5,7,5),m,[x+p.x,y+p.y,z+p.z],
           [.024*scale,.017*scale,.009*scale],null,pq)
      }
      const p=delta(0,0,.008*scale);
      b.ell(x+p.x,y+p.y,z+p.z,.010*scale,.010*scale,.009*scale,'anther')
    }
    limbs.forEach(({p,r},li)=>{
      b.tapered(p,r,'bark',10);
      for(let j=1;j<p.length;j++){
        const a=p[j],prev=p[j-1],start=a.map((v,i)=>prev[i]*.48+v*.52);
        // Three short flowering twigs per limb segment, away from the trunk.
        for(let k=0;k<2;k++){
          const side=(k+li+j)%2?1:-1;
          const end=[
            clamp(start[0]+side*(.035+rng()*.058),-.438,.438),
            clamp(start[1]+.060+rng()*.070,.09,.944),
            clamp(start[2]+side*(.045+rng()*.072),-.438,.438)
          ];
          const mid=start.map((v,i)=>(v+end[i])*.50);mid[1]+=.012;
          b.tapered([start,mid,end],[.0065,.004,.002],'twig',7);
          let p0=end.slice();
          flower(p0,.8+rng()*.32,rng());
          for(let m=0;m<2;m++){
            const c=[
              clamp(mid[0]+(rng()-.5)*.062,-.445,.445),
              clamp(mid[1]+.014+rng()*.039,.07,.950),
              clamp(mid[2]+(rng()-.5)*.060,-.445,.445)];
            b.rod(mid,c,.0023,.0018,'twig',6);flower(c,.64+rng()*.42,rng())
          }
          if(rng()>.55){
            const q=end.slice();q[0]+=side*.010;q[1]-=.018;
            b.ell(...q,.018,.008,.032,'leaf',[.20,side*.6,.6])
          }
        }
      }
      flower(p.at(-1),1.05,rng())
    });
    b.finish();
  }

  // The main porous slab is closed on its front, rear, outer and inner surfaces;
  // no transparency trick is used for the erosion hole. Irregular rings create
  // a recognizably Taihu-like rock profile and genuine empty center.
  function rockery(T,g){
    const rng=random(99017);
    const b=batch(T,g,{
      rock:{color:0x888b83,flatShading:true},
      face:{color:0xb1b2a3,flatShading:true},
      deep:{color:0x666e67,flatShading:true},
      lichen:{color:0x84926d,flatShading:true},
      moss:{color:0x637c4b,flatShading:true},
      grass:{color:0x889c60}
    });
    function boulder(x,y,z,w,h,d,m,ang){
      const geo=new T.IcosahedronGeometry(.5,1);
      const a=geo.attributes.position; // Non-indexed: perturb shared positions identically.
      for(let n=0;n<a.count;n++){
        const q=[a.getX(n),a.getY(n),a.getZ(n)];
        const f=1+.09*Math.sin(q[0]*17+q[1]*9+q[2]*13)+.055*Math.cos(q[0]*12-q[2]*19);
        a.setXYZ(n,q[0]*f,q[1]*f,q[2]*f)
      }
      geo.computeVertexNormals();
      b.add(geo,m,[x,y,z],[w,h,d],ang);
    }
    boulder(0,.077,0,.90,.134,.83,'deep',[.02,-.11,.03]);
    boulder(-.295,.19,.047,.27,.37,.31,'rock',[.11,.30,-.2]);
    boulder(-.21,.355,-.015,.28,.64,.36,'face',[.06,.18,-.11]);
    boulder(.255,.186,.08,.36,.35,.43,'rock',[-.08,-.13,.04]);
    boulder(.306,.37,-.104,.26,.66,.28,'face',[0,.24,.13]);
    boulder(.04,.19,.245,.43,.36,.26,'deep',[0,.23,.09]);
    const N=18, outer=[],inner=[];
    for(let j=0;j<N;j++){
      const a=j*Math.PI*2/N;
      const f=1+.12*Math.sin(5*a+.4)+.06*Math.cos(3*a-1.4);
      outer.push([-.026+Math.cos(a)*.28*f+.04*Math.sin(a),.47+Math.sin(a)*.405*f]);
      const t=1+.145*Math.sin(3*a+.2)+.09*Math.cos(4*a);
      inner.push([.025+Math.cos(a)*.078*t,.574+Math.sin(a)*.126*t+.009*Math.cos(a)])
    }
    const rings=[
      outer.map(([x,y],j)=>[x,y,-.16+.019*Math.sin(j*2.1)]),
      outer.map(([x,y],j)=>[x*.944,.47+(y-.47)*.947,.15+.023*Math.cos(j*1.62)]),
      inner.map(([x,y],j)=>[x,y,-.12+.014*Math.cos(j*2.2)]),
      inner.map(([x,y],j)=>[x*.98,.574+(y-.574)*.96,.106+.023*Math.sin(j*2.3)])
    ];
    const pos=rings.flat(2),idx=[];
    function quads(a,c,flip){for(let j=0;j<N;j++){const k=(j+1)%N,i=a*N+j,h=a*N+k,l=c*N+j,m=c*N+k;idx.push(...(flip?[i,l,h,h,l,m]:[i,h,l,h,m,l]))}}
    quads(0,1,false);quads(2,3,true);quads(0,2,true);quads(1,3,false);
    const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setIndex(idx);geo.computeVertexNormals();
    b.add(geo,'rock',[-.025,.022,-.062],[1,1,1],[.02,-.17,-.04]);
    boulder(-.09,.825,-.10,.14,.23,.18,'face',[.03,.1,-.1]);
    // Lichen caps hug shoulders of distinct base stones and do not conceal porosity.
    b.ell(-.265,.321,.18,.18,.045,.13,'lichen',[0,-.4,.14]);
    b.ell(.279,.328,.162,.22,.052,.15,'moss',[.18,-.14,.13]);
    b.ell(.06,.365,.235,.188,.044,.15,'lichen',[0,.1,-.16]);
    for(let i=0;i<17;i++){
      const a=rng()*Math.PI*2,r=.25+rng()*.13,x=Math.cos(a)*r,z=Math.sin(a)*r*.88;
      b.ell(x,.091+rng()*.015,z,.09+rng()*.032,.04,.075,'moss',[0,a,0]);
      if(i%2===0)for(let k=0;k<3;k++){
        const theta=a+k*1.7; b.rod([x,.10,z],[x+Math.cos(theta)*.024,.145+rng()*.025,z+Math.sin(theta)*.027],.005,.001,'grass',5)
      }
    }
    b.finish();
  }

  function courtyardWall(T,g){
    const b=batch(T,g,{
      plaster:{color:0xdfdccc},
      trim:{color:0xc5beb0},
      stone:{color:0x96978b},
      pale:{color:0xb0b0a2},seam:{color:0x787d76},
      tile:{color:0x35464c},
      tileLight:{color:0x516167}, tileDark:{color:0x25353c}
    });
    // Masonry, render panel, two recessed corner piers; all dimensions are
    // kept inside the parcel footprint for conservative collision checks.
    b.box(0,.030,0,.992,.060,.84,'stone');
    b.box(0,.104,0,.962,.088,.69,'seam');
    for(let row=0;row<2;row++){
      const n=9, y=.075+row*.050;
      for(let i=0;i<n;i++){
        const x=-.464+(i+.5)*.928/n;
        // alternating masonry joints and warm/cool limestone
        const w=.928/n-.006; b.box(x,y,0,w,.044,.706,i%3===row?'pale':'stone')
      }
    }
    b.box(0,.163,0,.960,.028,.748,'trim');
    b.box(0,.486,0,.958,.633,.604,'plaster');
    for(const x of [-.449,.449]){
      b.box(x,.486,0,.094,.634,.672,'trim');
      b.box(x,.473,0,.069,.593,.688,'plaster');
      b.box(x,.785,0,.105,.035,.71,'stone')
    }
    b.box(0,.803,0,.985,.034,.776,'trim');
    // A dark ceramic cap has two sloping faces and a cylindrical ridge.
    // Geometry is built from actual tiles (batched); it is not a texture decal.
    function prism(width,poly) {
      const p=poly.map(([y,z])=>[-width/2,y,z]).concat(poly.map(([y,z])=>[width/2,y,z]));
      const n=poly.length, inds=[];
      for(let i=1;i<n-1;i++)inds.push(0,i+1,i,n,n+i,n+i+1);
      for(let i=0;i<n;i++){const j=(i+1)%n;inds.push(i,j,n+j,i,n+j,n+i)}
      const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(p.flat(),3));geo.setIndex(inds);geo.computeVertexNormals();return geo;
    }
    b.add(prism(.994,[[.812,-.425],[.811,.425],[.887,.448],[.979,0],[.887,-.448]]),'tileDark');
    // Repeated convex channels follow the cap slopes; lower eave edge has
    // rounded tile ends, distinct from a modern sheet roof.
    for(let i=0;i<22;i++){
      const x=-.48+(i+.5)*.96/22;
      for(const sign of [-1,1]){
        b.tapered([[x,.899,sign*.447],[x,.93,sign*.237],[x,.979,sign*.025]],[.012,.012,.013],i%3===0?'tileLight':'tile',7);
        b.ell(x,.894,sign*.444,.038,.025,.045,i%3===0?'tileLight':'tile')
      }
    }
    b.rod([-.493,.977,0],[.493,.977,0],.022,.022,'tile',12);
    for(const x of [-.482,.482])b.box(x,.955,0,.033,.087,.145,'tileDark');
    b.finish();
  }

  function build(T,group,kind){
    if(kind==='plum')plum(T,group);
    else if(kind==='rockery')rockery(T,group);
    else if(kind==='courtyard-wall')courtyardWall(T,group);
    else return false;
    return true;
  }
  return {build};
})();
if(typeof module!=='undefined')module.exports=DreamNativeLandscape;
if(typeof globalThis!=='undefined')globalThis.DreamNativeLandscape=DreamNativeLandscape;
