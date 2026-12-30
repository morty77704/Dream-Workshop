(()=>{
const $=s=>document.getElementById(s),T=Kit3D
const {objects,placements,title,subtitle}=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob($('payload').textContent),c=>c.charCodeAt(0))))
const canvas=$('canvas'),world=new T.Scene(),eye=new T.OrthographicCamera()
const gpu=new T.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true})
gpu.shadowMap.enabled=true; gpu.shadowMap.type=T.PCFShadowMap
const light=new T.DirectionalLight(0xfff3dc,2.36)
light.castShadow=true; light.shadow.mapSize.set(2048,2048); light.shadow.bias=-.00022;light.shadow.normalBias=.0016;light.shadow.radius=3
const fill=new T.DirectionalLight(0xfff6ed,1.02);fill.position.set(-3,4,-5)
world.add(light,light.target,fill,new T.HemisphereLight(0xfffaf0,0xe6d2bd,1.42))
const plane=new T.Mesh(new T.PlaneGeometry(400,400),new T.ShadowMaterial({opacity:.125,color:0x493327}))
plane.rotation.x=-Math.PI/2;plane.receiveShadow=true;world.add(plane)
let seed=7101
function random(){seed=(seed*16807)%2147483647;return seed/2147483647}
function texture(kind){
 const c=document.createElement('canvas'),g=c.getContext('2d')
 c.width=c.height=512;g.fillStyle='#fff';g.fillRect(0,0,512,512)
 if(kind==='wood'){
  for(let i=0;i<660;i++){
   let y=random()*512
   g.beginPath()
   for(let x=0;x<=512;x+=4)g.lineTo(x,y+Math.sin(x*Math.PI/256+y*.035)*4+Math.sin(x*Math.PI/128+y*.065)*1.5)
   g.strokeStyle='rgba(75,33,15,'+(random()*.19)+')';g.lineWidth=.18+random()*1.55;g.stroke()
  }
 }else if(kind==='cloth'){
  for(let i=0;i<512;i+=4){
   g.fillStyle='rgba(55,38,28,'+(.1+random()*.12)+')';g.fillRect(i,0,1.55,512);g.fillRect(0,i,512,1.55)
  }
  for(let i=0;i<46000;i++){g.fillStyle='rgba(50,32,23,'+(.18*random())+')';g.fillRect(random()*512,random()*512,2,2)}
 }else{
  for(let i=0;i<13000;i++){g.fillStyle='rgba(98,58,38,'+(.19*random())+')';g.fillRect(random()*512,random()*512,random()*2,random()*2)}
 }
 const map=new T.CanvasTexture(c);map.wrapS=map.wrapT=T.RepeatWrapping;map.anisotropy=4;map.colorSpace=T.SRGBColorSpace
 return map
}
const maps={wood:texture('wood'),cloth:texture('cloth'),stone:texture('stone')}
function material({color,finish:f}){
 const map=maps[f]||null
 return new T.MeshStandardMaterial({color,map,side:T.DoubleSide,
  roughness:({ceramic:.23,metal:.29,cloth:.94,wood:.56})[f]??.7,metalness:f==='metal'?.42:0,
  bumpMap:f==='cloth'?map:null,bumpScale:.00055})
}
const vec=p=>new T.Vector3(...p)
// Single vertices at the poles and shared edges give smooth, closed seams.
function loft({start,end,rings,sides}){
 const coords=[...start],faces=[],uv=[0,0]
 let last=start,distance=0
 for(const [center,w,n,cup] of rings){
  const lift=cup/Math.hypot(...n)
  distance+=vec(center).distanceTo(vec(last));last=center
  for(let j=0;j<sides;j++){
   const angle=2*Math.PI*j/sides, u=Math.cos(angle),v=Math.sin(angle)+lift*u*u
   // Fold the textile on the two piping lines and follow the length of the spine.
   uv.push(distance*3.1,Math.asin(u)*Math.hypot(...w)*3.1)
   for(let k=0;k<3;k++)coords.push(center[k]+w[k]*u+n[k]*v)
  }
 }
 const tip=coords.length/3
 coords.push(...end)
 uv.push((distance+vec(end).distanceTo(vec(last)))*3.1,0)
 for(let j=0;j<sides;j++){
  let a=j+1,b=(j+1)%sides+1
  faces.push(0,b,a)
  for(let i=1;i<rings.length;i++){
   faces.push(a,b,a+sides,b,b+sides,a+sides)
   a+=sides;b+=sides
  }
  faces.push(a,b,tip)
 }
 const geo=new T.PlaneGeometry()
 geo.setAttribute('position',new T.BufferAttribute(new Float32Array(coords),3))
 geo.setAttribute('uv',new T.BufferAttribute(new Float32Array(uv),2))
 geo.deleteAttribute('normal')
 geo.setIndex(faces)
 geo.computeVertexNormals()
 return geo
}
function build(p,mat){
 let geo, pos=new T.Vector3(),axis
 if(p.shape==='loft')geo=loft(p)
 if(p.shape==='box')geo=p.radius?new T.RoundedBoxGeometry(...p.size,2,p.radius):new T.BoxGeometry(...p.size)
 if(p.shape==='ellipsoid')geo=new T.SphereGeometry(.5,32,16).scale(...p.size)
 if(p.shape==='lathe')geo=new T.LatheGeometry(p.profile.map(v=>new T.Vector2(...v)),40)
 if(p.shape==='rod'){
  const a=vec(p.start),b=vec(p.end)
  geo=new T.CylinderGeometry(p.tip,p.radius,a.distanceTo(b),24)
  pos.lerpVectors(a,b,.5);axis=b.sub(a).normalize()
 }
 if(p.shape==='tube')geo=new T.TubeGeometry(new T.CatmullRomCurve3(p.points.map(vec),p.closed),
      p.points.length*5,p.radius,12,p.closed)
 if(p.shape==='extrude'){
  const shape=new T.Shape(p.profile.map(a=>new T.Vector2(...a)))
  geo=new T.ExtrudeGeometry(shape,{depth:p.depth-2*p.bevel,bevelEnabled:p.bevel>0,
   bevelThickness:p.bevel,bevelSize:p.bevel,bevelOffset:-p.bevel,bevelSegments:3})
  geo.translate(0,0,-p.depth/2+p.bevel)
 }
 if(mat.map&&p.shape!=="loft"){
  const {position:v,normal:n,uv}=geo.attributes
  geo.computeBoundingBox()
  const extent=geo.boundingBox.getSize(new T.Vector3())
  const freq=mat.map===maps.cloth?3.1:1.5
  for(let i=0;i<v.count;i++){
   let x=v.getX(i),y=v.getY(i),z=v.getZ(i),a=Math.abs(n.getX(i)),b=Math.abs(n.getY(i)),c=Math.abs(n.getZ(i))
   let u=a>b&&a>c?z:x, w=b>a&&b>c?z:y
   if(extent.y>extent.x&&extent.y>extent.z)[u,w]=[w,u]
   uv.setXY(i,u*freq+.53,w*freq+.47)
  }
 }
 const mesh=new T.Mesh(geo,mat);mesh.position.copy(pos)
 if(axis)mesh.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),axis)
 mesh.castShadow=mesh.receiveShadow=true
 const part=new T.Group();part.add(mesh)
 part.rotation.set(...p.rotate.map(n=>n*Math.PI/180))
 part.position.copy(vec(p.center));part.scale.set(p.mirror.includes('x')?-1:1,1,p.mirror.includes('z')?-1:1)
 return part
}
const c=document.createElement('canvas');c.width=c.height=128
const ctx=c.getContext('2d'),gr=ctx.createRadialGradient(64,64,0,64,64,64)
gr.addColorStop(0,'#fff');gr.addColorStop(.55,'#ffffff6a');gr.addColorStop(1,'#ffffff00');ctx.fillStyle=gr;ctx.fillRect(0,0,128,128)
const soft=new T.CanvasTexture(c)
function shade(parent,x,y,z,w,d,opacity){
 let m=new T.Mesh(new T.PlaneGeometry(w,d),new T.MeshBasicMaterial({map:soft,color:0x492d21,opacity,transparent:true,depthWrite:false}))
 m.rotation.x=-Math.PI/2;m.position.set(x,y,z);parent.add(m)
}
const models=objects.map(data=>{
 const group=new T.Group(), mats=new Map(Object.entries(data.materials).map(([k,m])=>[k,material(m)]))
 const contents=new T.Group()
 for(const p of data.parts)contents.add(build(p,mats.get(p.material)))
 group.add(contents)
 const bounds=new T.Box3().setFromObject(contents,true),center=bounds.getCenter(new T.Vector3()),size=bounds.getSize(new T.Vector3())
 const floor=Math.min(0,bounds.min.y)
 contents.position.set(-center.x,-floor,-center.z)
 group.updateMatrixWorld(true)
 if(bounds.min.y<.02){
  shade(group,0,.00005,0,size.x*1.52,size.z*1.52,.17)
  for(const part of contents.children){
   const box=new T.Box3().setFromObject(part,true),v=box.getSize(new T.Vector3()),q=box.getCenter(new T.Vector3())
   if(box.min.y<.008) shade(group,q.x,.0001,q.z,Math.min(.25,v.x+.08),Math.min(.25,v.z+.08),.32)
  }
 }
 world.add(group)
 return {group,contents,mats,data,size}
})
let selected=-2,scheme='',yaw=28,tilt=21,zoom=1,box
const deg=Math.PI/180
function place(index,palette){
 if(index===selected&&scheme===palette)return
 selected=index;scheme=palette
 const full=index===-1
 box=new T.Box3()
 for(const [i,m] of models.entries()){
  const {group,contents,mats,data}=m
  group.visible=full||i===index
  if(!group.visible)continue
  const [x,z,turn]=full?placements?.[i]??[i*1.5,0,0]:[0,0,0]
  group.position.set(x,0,z);group.rotation.y=turn*deg
  group.updateMatrixWorld(true)
  for(const [key,mat] of mats){
   const row=Object.hasOwn(data.palettes,palette)?data.palettes[palette]:{}
   mat.color.set(Object.hasOwn(row,key)?row[key]:data.materials[key].color)
  }
  box.union(new T.Box3().setFromObject(contents,true))
 }
 let ctr=box.getCenter(new T.Vector3()),r=box.getSize(new T.Vector3()).length()*.8
 light.position.copy(ctr).add(new T.Vector3(-.85,2.4,1.05).multiplyScalar(2*r))
 light.target.position.copy(ctr)
 Object.assign(light.shadow.camera,{top:r,bottom:-r,left:-r,right:r,near:.001,far:r*10})
 light.shadow.camera.updateProjectionMatrix();gpu.shadowMap.needsUpdate=true
}
function draw(w,h,shared=0){
 if(w<1||h<1)return
 const center=box.getCenter(new T.Vector3()),rad=box.getSize(new T.Vector3()).length()
 eye.rotation.set(-tilt*deg,yaw*deg,0,'YXZ')
 eye.position.set(0,0,rad*2.5).applyQuaternion(eye.quaternion).add(center)
 eye.updateMatrixWorld()
 const frame=new T.Box3()
 for(const {contents,group} of models){
  if(!group.visible)continue
  contents.traverse(o=>{
   if(!o.isMesh)return
   if(!o.geometry.boundingBox)o.geometry.computeBoundingBox()
   frame.union(o.geometry.boundingBox.clone().applyMatrix4(eye.matrixWorldInverse.clone().multiply(o.matrixWorld)))
  })
 }
 let size=frame.getSize(new T.Vector3()),mid=frame.getCenter(new T.Vector3())
 const k=Math.max(shared,Math.max(size.x/w,size.y/h)*1.16/zoom)
 if(shared<0)return k
 Object.assign(eye,{left:mid.x-k*w/2,right:mid.x+k*w/2,top:mid.y+k*h/2,bottom:mid.y-k*h/2,near:.0001,far:rad*6})
 eye.updateProjectionMatrix()
 if(canvas.width!==w||canvas.height!==h)gpu.setSize(w,h,false)
 gpu.render(world,eye)
 gpu.shadowMap.autoUpdate=false
}
window.takeShot=([idx,a,e,pal,w,h,shared=0])=>{
 place(idx,pal);yaw=a;tilt=e;zoom=1;world.background=new T.Color(0xf6f2ea);if(shared<0)return draw(w,h,-1)
 draw(w,h,shared)
 const png=canvas.toDataURL().split(',')[1]
 world.background=null
 return png
}

if(document.getElementById("review")){
 // Ignore gallery centring, ground correction and the shadow planes.
 window.reviewMeshes=()=>models.at(-1).contents.children.map(part=>{
   const mesh=part.children[0]
   return {geometry:mesh.geometry,matrixWorld:part.matrix.clone().multiply(mesh.matrix)}
 })
 return
}
function button(container,text,click,active){
 const b=document.createElement('button')
 b.type='button';b.textContent=text
 if(active)b.className='on'
 b.setAttribute('aria-pressed',active?'true':'false')
 b.onclick=click;container.appendChild(b)
 return b
}
let pending=0
function redraw(){
 $('scale').textContent=Math.round(zoom*100)+'%'
 if(pending)return
 pending=requestAnimationFrame(()=>{
  pending=0;const r=Math.min(devicePixelRatio,2,2200/Math.max(1,canvas.clientWidth))
  draw(Math.round(canvas.clientWidth*r),Math.round(canvas.clientHeight*r))
 })
}
function reset(){
 yaw=selected===-1?23:32+(objects[selected].front||0);tilt=selected===-1?20:21;zoom=1;redraw()
}
function choose(index,pal='原色',keep=false){
 const full=index===-1,d=objects[full?0:index]
 if(!Object.hasOwn(d.palettes,pal))pal='原色'
 place(index,pal)
 $('nav').replaceChildren()
 if(objects.length>1)button($('nav'),'合影',()=>choose(-1,scheme),full)
 objects.forEach((o,i)=>button($('nav'),o.name,()=>choose(i,scheme),index===i))
 $('num').textContent=full?'COLLECTION   /   '+String(objects.length).padStart(2,'0'):'OBJECT   /   '+String(index+1).padStart(2,'0')
 $('title').textContent=full?title:d.name
 $('sub').textContent=full?subtitle:d.category+'  ·  '+d.parts.length+' 个部件'
 $('stats').replaceChildren()
 if(full)$('stats').textContent='选择上方作品，查看单件与细节。'
 else {
  const size=models[index].size
  for(const [k,v] of Object.entries({'宽':size.x,'高':size.y,'深':size.z})){
   const cell=document.createElement('div'),num=document.createElement('span')
   num.textContent=(v*100).toFixed(1)
   cell.append(num,document.createElement('br'),k+' / cm')
   $('stats').append(cell)
  }
 }
 $('palette').replaceChildren()
 for(const name of ['原色',...Object.keys(d.palettes)]){
  // Sample several finishes actually used by the selected pieces.
  const used=new Map()
  for(const m of (full?objects:[d])){
   const variant=Object.hasOwn(m.palettes,name)?m.palettes[name]:{}
   for(const p of m.parts){
    const k=p.material, mat=m.materials[k]
    if(!used.has(k))used.set(k,{kind:mat.finish,color:Object.hasOwn(variant,k)?variant[k]:mat.color,count:0})
    // Weight large upholstery and frame surfaces above seams and small ornaments.
    const d=p.size||[]
    let area=.001
    if(d.length)area=d[0]*d[1]+d[1]*d[2]+d[2]*d[0]
    else if(p.shape==='loft'){
      let last=p.start
      for(const [c,w] of p.rings){area+=2*Math.hypot(...w)*vec(c).distanceTo(vec(last));last=c}
    }else if(p.shape==='extrude'){
      area=Math.abs(p.profile.reduce((v,[x,y],i,pts)=>{
        const [a,b]=pts[(i+1)%pts.length];return v+x*b-y*a
      },0))/2
    }else if(p.shape==='lathe')area=Math.PI*Math.max(...p.profile.map(q=>q[0]))**2
    else if(p.shape==='rod')area=p.radius*Math.hypot(...p.start.map((x,i)=>p.end[i]-x))*3
    else if(p.shape==='tube')area=p.radius*.3
    used.get(k).count+=area
   }
  }
  const order=[...used.values()].sort((a,b)=>b.count-a.count)
  const chips=[]
  for(const kind of ['wood','cloth','stone','ceramic','metal','matte']){
    const c=order.find(o=>o.kind===kind)
    if(c&&!chips.includes(c.color))chips.push(c.color)
  }
  for(const c of order)if(!chips.includes(c.color))chips.push(c.color)
  while(chips.length<3)chips.push(chips[0])
  const b=button($('palette'),name,()=>choose(index,name,true),scheme===name)
  const chip=document.createElement('i')
  chip.style.background='linear-gradient(115deg,'+chips[0]+' 34%,'+chips[1]+' 34% 68%,'+chips[2]+' 68%)'
  b.prepend(chip)
 }
 if(!keep)reset()
 redraw()
}
for(const [label,a,e] of [['正面',0,0],['侧面',90,0],['背面',180,0],['俯视',0,90]]){
 button($('views'),label,()=>{yaw=a+(objects[selected]?.front||0);tilt=e;zoom=1;redraw()})
}
let drag=null
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,yaw,tilt]}
canvas.onpointermove=e=>{if(drag){yaw=drag[2]-(e.clientX-drag[0])*.43;tilt=Math.min(90,Math.max(-15,drag[3]+(e.clientY-drag[1])*.35));redraw()}}
canvas.onlostpointercapture=()=>drag=null
const scale=f=>{zoom=Math.max(.5,Math.min(3.5,zoom*f));redraw()}
canvas.addEventListener('wheel',e=>{e.preventDefault();scale(e.deltaY<0?1.1:1/1.1)},{passive:false})
$('scale').onclick=()=>{zoom=1;redraw()}
$('in').onclick=()=>scale(1.12);$('out').onclick=()=>scale(1/1.12)
$('l').onclick=()=>{yaw-=30;redraw()};$('r').onclick=()=>{yaw+=30;redraw()};$('home').onclick=reset
$('save').onclick=()=>{
 const w=canvas.width,h=canvas.height
 const a=document.createElement('a')
 a.download='dream-'+(selected+1)+'-'+Math.round(yaw)+'.png'
 world.background=new T.Color(0xf6f2ea)
 draw(w,h);a.href=canvas.toDataURL('image/png');a.click();world.background=null;redraw()
}
choose(objects.length>1?-1:0)
$('fail').hidden=true
new ResizeObserver(redraw).observe($('area'))
})()