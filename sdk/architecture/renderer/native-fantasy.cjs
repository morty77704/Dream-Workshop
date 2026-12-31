// Original native fantasy-scene ornament geometry. Callers place the group in
// their own terrain coordinates and scale it by the chosen width/height/depth.
// All dimensions below are normalized; the emissive finishes are visual only,
// not local illumination or animated magic.
const DreamNativeFantasy = (() => {
  const TAU = Math.PI * 2;
  function material(T, options) {
    return new T.MeshStandardMaterial({ roughness: .62, ...options });
  }
  function mesh(T, group, geometry, mat, shadow = true) {
    const object = new T.Mesh(geometry, mat);
    object.castShadow = shadow;
    object.receiveShadow = true;
    group.add(object);
    return object;
  }

  // A faceted mineral body has a tapered base, individually shaded elongated
  // faces and a sharp terminal apex. Offsets lean each prism without clipping
  // its neighbouring base or relying on transparent-mesh sorting.
  function mineral(T, group, spec, mat) {
    const { x, z, bottom, height, radius, leanX, leanZ, rotation, sides = 6, tint = 0 } = spec;
    const positions=[], colors=[];
    const palette = tint === 1
      ? [0x458f86,0x77cac0,0x276f77,0xace0ce,0x58a7b5,0x84d2db]
      : [0x397e82,0x60b7b0,0x91d9cf,0x3e9bad,0x33767d,0xb2e7d4];
    const dark=new T.Color(0x24515b), highlight=new T.Color(0xd2f1de);
    function ring(t, r) {
      return Array.from({length:sides}, (_,j) => {
        const angle=rotation+TAU*j/sides;
        return [x+leanX*t+Math.cos(angle)*r,bottom+t*height,z+leanZ*t+Math.sin(angle)*r];
      });
    }
    const rings=[ring(0,radius*.71),ring(.12,radius),ring(.72,radius*.94),ring(.79,radius*.86)];
    const tip=[x+leanX,bottom+height,z+leanZ];
    const base=[x,bottom,z];
    function shade(j, p) {
      const t=(p[1]-bottom)/height;
      const c=new T.Color(palette[j%palette.length]);
      if(t<.24)c.lerp(dark,(.24-t)*1.65);
      else if(t>.68)c.lerp(highlight,(t-.68)*.92);
      return c;
    }
    function tri(a,b,c,j) {
      for(const p of [a,b,c]) {
        positions.push(...p);
        const k=shade(j,p);colors.push(k.r,k.g,k.b);
      }
    }
    for(let i=0;i<sides;i++) {
      const j=(i+1)%sides;
      tri(base,rings[0][i],rings[0][j],i);
      for(let k=0;k<rings.length-1;k++) {
        const a=rings[k][i], b=rings[k+1][i], c=rings[k+1][j], d=rings[k][j];
        tri(a,b,c,i);tri(a,c,d,i);
      }
      tri(rings.at(-1)[i],tip,rings.at(-1)[j],i);
    }
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
    geo.computeVertexNormals();
    return mesh(T,group,geo,mat);
  }

  function crystal(T, group) {
    const shale=[0x52615c,0x66736b,0x354b4c,0x7a8474].map(color=>material(T,{color,roughness:.93}));
    function rock(x,y,z,w,h,d,angle,index) {
      const geo=new T.DodecahedronGeometry(1,0);
      geo.scale(w,h,d);
      const obj=mesh(T,group,geo,shale[index]);
      obj.position.set(x,y,z);obj.rotation.y=angle;
      return obj;
    }
    // A dark rock cradle with overlapping feet; the six prisms are embedded
    // below the top of the stone, never suspended over their pedestal.
    rock(0,.105,0,.31,.105,.285,.21,1);
    rock(-.214,.088,-.095,.19,.088,.185,.56,0);
    rock(.216,.091,-.07,.18,.091,.185,-.62,0);
    rock(-.105,.07,.223,.17,.07,.15,1.1,2);
    rock(.181,.071,.175,.145,.071,.155,.19,3);
    rock(-.12,.062,-.241,.135,.062,.145,-.19,3);
    rock(.13,.058,-.25,.135,.058,.14,.97,2);
    // A few small mineral-bearing fragments tie the larger facets into the
    // crag; all are low, intentionally matte, and non-luminous.
    rock(-.327,.061,.055,.075,.061,.082,.91,3);
    rock(.331,.047,.075,.069,.047,.087,-.43,1);
    const crystalMat=material(T,{color:0xffffff,vertexColors:true,roughness:.25,metalness:.18,
      emissive:0x266e67,emissiveIntensity:.18});
    const minerals=[
      {x:-.035,z:-.025,bottom:.10,height:.89,radius:.151,leanX:-.025,leanZ:-.04,rotation:.18},
      {x:.125,z:-.025,bottom:.10,height:.69,radius:.114,leanX:.12,leanZ:-.015,rotation:.44,tint:1},
      {x:-.171,z:.005,bottom:.075,height:.58,radius:.103,leanX:-.118,leanZ:.025,rotation:.11},
      {x:.06,z:.122,bottom:.08,height:.51,radius:.105,leanX:.04,leanZ:.11,rotation:.9,tint:1},
      {x:-.084,z:-.159,bottom:.085,height:.49,radius:.087,leanX:-.03,leanZ:-.12,rotation:.5,tint:1},
      {x:.137,z:-.155,bottom:.083,height:.38,radius:.067,leanX:.07,leanZ:-.10,rotation:.26},
      {x:-.172,z:.15,bottom:.075,height:.31,radius:.064,leanX:-.062,leanZ:.071,rotation:.6,tint:1}
    ];
    for(const spec of minerals)mineral(T,group,spec,crystalMat);
    // Little embedded chips at the rock perimeter, sized independently from
    // the hero cluster. They add detail without a separate light source.
    const chipMat=material(T,{color:0xffffff,vertexColors:true,roughness:.39,metalness:.12,
      emissive:0x1e615a,emissiveIntensity:.10});
    mineral(T,group,{x:.285,z:.11,bottom:.035,height:.21,radius:.047,leanX:.026,leanZ:.035,rotation:.32,tint:1},chipMat);
    mineral(T,group,{x:-.25,z:-.19,bottom:.031,height:.185,radius:.043,leanX:-.025,leanZ:-.031,rotation:.55},chipMat);
  }

  // Inlaid ground linework in small batches. A polyline is expanded into a
  // strip of uniform width, even after the group is compressed to a shallow
  // height. Slightly different upper-face heights keep crossings stable.
  function formation(T, group) {
    const gold=material(T,{color:0xc39c59,roughness:.47,metalness:.38});
    const jade=material(T,{color:0x9cc9be,roughness:.42,metalness:.14,
      emissive:0x63a99b,emissiveIntensity:.34});
    const dark=material(T,{color:0x415c51,roughness:.84,metalness:.08});
    const batches=new Map([[gold,[]],[jade,[]],[dark,[]]]);
    function strip(mat, points, width, y, closed=false) {
      const dest=batches.get(mat), n=points.length;
      if(n<2)return;
      const pairs=[];
      for(let i=0;i<n;i++) {
        const p=points[i], a=points[i===0?(closed?n-1:0):i-1], b=points[i===n-1?(closed?0:n-1):i+1];
        const before=[p[0]-a[0],p[1]-a[1]],after=[b[0]-p[0],b[1]-p[1]];
        const norm=([u,v])=>{const l=Math.hypot(u,v);return l>1e-9?[-v/l,u/l]:null;};
        const u=norm(before)||norm(after),v=norm(after)||u;
        const m=[u[0]+v[0],u[1]+v[1]],l=Math.hypot(...m);
        let unit=l>1e-5?m.map(s=>s/l):v;
        const gain=Math.max(.48,Math.abs(unit[0]*v[0]+unit[1]*v[1]));
        const h=width/2/gain;
        pairs.push([[p[0]+unit[0]*h,y,p[1]+unit[1]*h],[p[0]-unit[0]*h,y,p[1]-unit[1]*h]]);
      }
      for(let i=0;i<(closed?n:n-1);i++) {
        const [a,b]=pairs[i],[c,d]=pairs[(i+1)%n];
        // Top face: positive Y winding.
        dest.push(...a,...c,...b,...b,...c,...d);
      }
    }
    const polar=(r,a)=>[r*Math.cos(a),r*Math.sin(a)];
    function polygon(n,r,offset=0){return Array.from({length:n},(_,i)=>polar(r,offset+TAU*i/n));}
    // The array intentionally leaves the underlying ground visible.
    strip(dark,polygon(96,.455),.035,.30,true);
    strip(gold,polygon(96,.465),.012,.56,true);
    strip(gold,polygon(96,.443),.010,.56,true);
    strip(jade,polygon(96,.407),.011,.70,true);
    strip(gold,polygon(96,.365),.008,.58,true);
    // Outer tickwork in repeating groups of five; no copied writing systems.
    for(let i=0;i<40;i++){
      const a=TAU*i/40,length=i%5===0?.026:i%2===0?.015:.010;
      strip(i%5===0?jade:gold,[polar(.432,a),polar(.432-length,a)],i%5===0?.009:.006,.82);
    }
    // Eight raised jade rhombi align the outer circle and inner lattice.
    for(let i=0;i<8;i++){
      const a=TAU*i/8;
      strip(jade,[polar(.356,a),polar(.330,a+.054),polar(.304,a),polar(.330,a-.054)],.012,.83,true);
    }
    strip(gold,polygon(8,.298,Math.PI/8),.010,.53,true);
    strip(jade,polygon(8,.251,0),.012,.74,true);
    // Original crossing geometry: two offset four-sided polygons, fine
    // connectors, and an open central ring instead of a solid raised disk.
    strip(gold,polygon(4,.235,0),.009,.58,true);
    strip(gold,polygon(4,.235,Math.PI/4),.009,.64,true);
    for(let i=0;i<8;i++){
      const a=TAU*i/8;
      strip(gold,[polar(.253,a),polar(.298,a)],.006,.79);
    }
    strip(dark,polygon(64,.128),.025,.42,true);
    strip(jade,polygon(64,.129),.011,.83,true);
    strip(gold,polygon(6,.088,Math.PI/6),.009,.72,true);
    strip(jade,polygon(6,.059,Math.PI/6),.011,.92,true);
    for(const [mat,positions] of batches) {
      const g=new T.BufferGeometry();
      g.setAttribute('position',new T.Float32BufferAttribute(positions,3));
      g.computeVertexNormals();
      mesh(T,group,g,mat,false);
    }
  }

  function build(T, group, kind) {
    if(kind==='spirit-crystal')crystal(T,group);
    else if(kind==='formation')formation(T,group);
    else return false;
    return true;
  }
  return {build};
})();
if(typeof module!=='undefined'&&module.exports) module.exports=DreamNativeFantasy;
if(typeof globalThis!=='undefined') globalThis.DreamNativeFantasy=DreamNativeFantasy;
