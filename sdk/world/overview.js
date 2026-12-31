// Public architectural shells on a metric site plan. No private editor runtime.
async ({ground,sites,plants,bounds,width,height})=>{
 const {shell,cover,Tfull:T}=DreamGraphics
 const gpu=new T.WebGLRenderer({canvas:document.querySelector('canvas'),preserveDrawingBuffer:true,antialias:true})
 gpu.setSize(width,height)
 gpu.shadowMap.enabled=true
 gpu.shadowMap.type=T.PCFShadowMap
 const scene=new T.Scene()
 scene.background=new T.Color(0xf5f1e6)
 const {left:l,right:r,top:t,bottom:b}=bounds
 const w=r-l,d=b-t,X=(l+r)/2,Z=(t+b)/2,R=Math.max(w,d)
 const light=new T.DirectionalLight(0xfff4dc,2.3)
 light.position.set(X+.56*R,1.4*R,Z+.48*R)
 light.target.position.set(X,0,Z)
 light.castShadow=true
 light.shadow.mapSize.set(2048,2048)
 Object.assign(light.shadow.camera,{left:-R,right:R,bottom:-R,top:R,near:1,far:3*R})
 light.shadow.camera.updateProjectionMatrix()
 light.shadow.bias=-.00025
 light.shadow.normalBias=.03
 scene.add(light,light.target,new T.HemisphereLight(0xfff9ed,0xe8dbc4,1.85))
 const img=new Image()
 img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(ground)
 await img.decode()
 const tex=new T.Texture(img)
 tex.colorSpace=T.SRGBColorSpace
 tex.needsUpdate=true
 const land=new T.Mesh(new T.PlaneGeometry(w,d),new T.MeshStandardMaterial({map:tex,color:0xbebec6}))
 land.rotation.x=-Math.PI/2
 land.position.set(X,-.18,Z)
 land.receiveShadow=true
 scene.add(land)
 for(const {x,z,angle,size,cx,cz,levels,lot,roof} of sites){
   const root=new T.Group(),local=new T.Group()
   root.rotation.y=angle*Math.PI/180
   root.position.set(x,0,z)
   local.position.set(-cx,0,-cz)
   root.add(local)
   scene.add(root)
   if(lot) local.add(DreamLotScene.build(T,{...lot,items:[]},()=>{}))
   else{
     const base=new T.Mesh(new T.BoxGeometry(size,.15,size),new T.MeshStandardMaterial({color:0xbacc8f}))
     base.position.y=-.12
     base.receiveShadow=true
     root.add(base)
   }
   let y=0
   for(const [i,level] of levels.entries()){
     const group=new T.Group()
     group.position.y=y
     local.add(group)
     const walls=shell(group,level,i,levels,{})
     if(roof)group.add(cover(level,walls,roof,levels[i+1]))
     y+=(level.height||2.85)+.187
   }
 }
 const shapes=[new T.CylinderGeometry(.1,.14,1,6),new T.IcosahedronGeometry(1,1),new T.ConeGeometry(1,1,9)]
 const batches=shapes.map(()=>[])
 for (let {x,z,kind:k,scale:s} of plants){
   const radius=[1.48,1.05,1.5,.94,.72,.46][k]*s
   const tint=[0x54824a,0x386644,0xeaa5a0,0x97ad43,0x759d40,0xffdf94][k]
   if(k<4)batches[0].push([x,s-.18,z,s,2*s,s,0x754635])
   if(k===1){
     for(let i=0;i<3;i++)batches[2].push([x,(1.9+i*.91)*s,z,radius*(1-i*.17),2.45*s,radius*(1-i*.17),tint])
   }else{
     const ry=k===3?1.85*s:k<4?1.33*s:radius*.82
     batches[1].push([x,ry+(k<4?1.22*s:0)-.15,z,radius,ry,radius,tint])
   }
 }
 for(const [idx,rows] of batches.entries()){
   if(!rows.length)continue
   const mesh=new T.InstancedMesh(shapes[idx],new T.MeshStandardMaterial({flatShading:true}),rows.length)
   mesh.castShadow=mesh.receiveShadow=true
   rows.forEach(([x,y,z,sx,sy,sz,c],i)=>{
     mesh.setMatrixAt(i,new T.Matrix4().makeScale(sx,sy,sz).setPosition(x,y,z))
     mesh.setColorAt(i,new T.Color(c))
   })
   scene.add(mesh)
 }
 window.drawTown=top=>{
   const aspect=width/height
   const span=top?Math.max(w/aspect,d)*.54:Math.max((w*.91+d*.42)/aspect,(d*.91+w*.42)*.64+10)*.54
   const camera=new T.OrthographicCamera(-span*aspect,span*aspect,span,-span,.1,10*R)
   if(top)camera.up.set(0,0,-1)
   camera.position.set(X+(top?0:.9*R),top?2*R:1.82*R,Z+(top?0:2*R))
   camera.lookAt(X,0,Z)
   gpu.render(scene,camera)
 }
 window.drawTown(false)
}