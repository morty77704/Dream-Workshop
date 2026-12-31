// Public, data-only terrain contract. No app, network, or user content.
'use strict'
const DreamLot=(()=>{
const materials=['grass','gravel','stone','sand','water','wood']
const kinds=['bamboo','pine','rock','stone-lantern','fence','bench','lotus','plum','rockery','courtyard-wall','spirit-crystal','formation']
const EPS=1e-6
function req(ok,p,msg){if(!ok)throw Error(p+' · '+msg)}
function fields(o,keys,p){req(o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).every(k=>keys.includes(k)),p,'未知字段或非对象')}
function n(v,p,min,max){req(Number.isFinite(v)&&v>=min&&v<=max,p,'范围 '+min+' 至 '+max);return v}
function list(v,p,max){req(Array.isArray(v)&&v.length<=max,p,'数组上限 '+max);return v}
function pts(room){
 if(room.rooms)return room.rooms.flatMap(pts)
 if(room.points)return [room.points]
 const x=room.width/2,z=room.depth/2,c=room.cutout
 return [c?[[-x,-z],[x,-z],[x,z-c.depth],[x-c.width,z-c.depth],[x-c.width,z],[-x,z]]:[[-x,-z],[x,-z],[x,z],[-x,z]]]
}
function extent(levels){
 const all=levels.flatMap(l=>pts(l.room).flat().concat(l.room.wallLines?.flat()??[]))
 return [Math.min(...all.map(p=>p[0])),Math.min(...all.map(p=>p[1])),Math.max(...all.map(p=>p[0])),Math.max(...all.map(p=>p[1]))]
}
function defaultLot(levels){
 const [l,t,r,b]=extent(levels),size=Math.ceil(Math.max(r-l,b-t)+4)
 return {x:(l+r-size)/2,z:(t+b-size)/2,size,ground:'grass',patches:[],objects:[],items:[]}
}
function rect(x,z,w,d,a=0){
 const c=Math.abs(Math.cos(a*Math.PI/180)),s=Math.abs(Math.sin(a*Math.PI/180))
 const dx=(w*c+d*s)/2,dz=(w*s+d*c)/2
 return [x-dx,z-dz,x+dx,z+dz]
}
// Test rotated paving in its own frame. A rotated ellipse has a smaller
// bounding box than its enclosing rectangle, especially near doorways.
function patchFrame(v){
 const {x,z,w,d,shape,angle=0}=v,r=angle*Math.PI/180,c=Math.cos(r),s=Math.sin(r),a=w/2,b=d/2
 const local=([u,t])=>[(c*(u-x)-s*(t-z))/a,(s*(u-x)+c*(t-z))/b]
 const ellipse=shape==='ellipse', span=(p,q)=>ellipse?Math.hypot(p,q):Math.abs(p)+Math.abs(q)
 const dx=span(a*c,b*s),dz=span(a*s,b*c)
 const contains=([u,t])=>ellipse?u*u+t*t<=1+EPS:Math.max(Math.abs(u),Math.abs(t))<=1+EPS
 function edge(p,q){
   if(!ellipse)return segmentHits(p,q,[-1,-1,1,1])
   const u=q[0]-p[0],t=q[1]-p[1],k=Math.max(0,Math.min(1,-(p[0]*u+p[1]*t)/(u*u+t*t||1)))
   return (p[0]+k*u)**2+(p[1]+k*t)**2<1-EPS
 }
 function hits(ps){
   const poly=ps.map(local)
   return inside([0,0],poly)||poly.some((p,i)=>edge(p,poly[(i+1)%poly.length]))
 }
 const corners=([l,t,r,b])=>[[l,t],[r,t],[r,b],[l,b]]
 return {box:[x-dx,z-dz,x+dx,z+dz],hits,overlaps:r=>hits(corners(r)),
   holds:r=>corners(r).every(p=>contains(local(p)))}
}
function overlap(a,b){return a[0]<b[2]-EPS&&a[2]>b[0]+EPS&&a[1]<b[3]-EPS&&a[3]>b[1]+EPS}
function contained(a,b){return a[0]>=b[0]-EPS&&a[1]>=b[1]-EPS&&a[2]<=b[2]+EPS&&a[3]<=b[3]+EPS}
function inside(p,ps){let yes=false;for(let i=0,j=ps.length-1;i<ps.length;j=i++){const [a,b]=ps[i],[c,d]=ps[j];if((b>p[1])!==(d>p[1])&&p[0]<(c-a)*(p[1]-b)/(d-b)+a)yes=!yes}return yes}
function segmentHits(a,b,r){let l=0,h=1;for(let k=0;k<2;k++){const d=b[k]-a[k];if(Math.abs(d)<EPS){if(a[k]<=r[k]+EPS||a[k]>=r[k+2]-EPS)return false}else{const u=(r[k]-a[k])/d,v=(r[k+2]-a[k])/d;l=Math.max(l,Math.min(u,v));h=Math.min(h,Math.max(u,v))}}return h>l+EPS}
function buildingHits(r,poly){return inside([(r[0]+r[2])/2,(r[1]+r[3])/2],poly)||poly.some((p,i)=>segmentHits(p,poly[(i+1)%poly.length],r))}
function validate(raw,levels,lookup=()=>null){
 fields(raw,['x','z','size','ground','patches','objects','items'],'lot')
 const x=n(raw.x,'lot.x',-1000,1000),z=n(raw.z,'lot.z',-1000,1000),size=n(raw.size,'lot.size',4,64),bounds=[x,z,x+size,z+size],ground=raw.ground??'grass'
 req(materials.includes(ground)&&ground!=='water','lot.ground','未知地皮材质')
 req(contained(extent(levels),bounds),'lot','建筑超出地皮边界')
 const polys=pts(levels[0].room),used=[]
 const freeWalls=levels[0].room.wallLines??[]
 const doors=(levels[0].room.doors??[]).map(({a,b})=>[Math.min(a[0],b[0])-.55,Math.min(a[1],b[1])-.55,Math.max(a[0],b[0])+.55,Math.max(a[1],b[1])+.55])
 function place(b,p,solid=true,frame=null){
   req(contained(b,bounds),p,'超出地皮')
   req(!polys.some(ps=>frame?frame.hits(ps):buildingHits(b,ps))&&!freeWalls.some(([a,c])=>segmentHits(a,c,b.map((v,k)=>v+(k<2?-.12:.12)))),p,'与首层建筑或自由墙重叠')
   if(solid){
     const hits=r=>overlap(r,b)&&(!frame||frame.overlaps(r))
     req(!doors.some(hits),p,'占用建筑出入口 0.55 米净空')
     const other=used.find(v=>hits(v.b)&&(!v.frame||v.frame.overlaps(b)))
     req(!other,p,'与 '+other?.p+' 重叠')
     used.push({b,p,frame})
   }
 }
 const patches=list(raw.patches??[],'lot.patches',256).map((o,i)=>{
   const p='lot.patches['+i+']';fields(o,['x','z','w','d','shape','material','angle'],p)
   const {shape='rect',material}=o
   req(['rect','ellipse'].includes(shape)&&materials.includes(material),p,'未知形状或材质')
   const v={x:n(o.x,p,-1000,1000),z:n(o.z,p,-1000,1000),w:n(o.w,p,.1,64),d:n(o.d,p,.1,64),shape,material}
   if(o.angle!==undefined)v.angle=n(o.angle,p,-360,360)
   const frame=patchFrame(v)
   place(frame.box,p,material==='water',frame)
   return v
 })
 const objects=list(raw.objects??[],'lot.objects',256).map((o,i)=>{
   const p='lot.objects['+i+']';fields(o,['kind','x','z','w','d','h','angle'],p)
   req(kinds.includes(o.kind),p,'未知景观物件')
   const v={kind:o.kind,x:n(o.x,p,-1000,1000),z:n(o.z,p,-1000,1000),w:n(o.w??1,p,.1,12),d:n(o.d??1,p,.1,12),h:n(o.h??(o.kind==='formation'?.04:1),p,o.kind==='formation'?.015:.1,o.kind==='formation'?.15:10),angle:n(o.angle??0,p,-360,360)}
   // Lotus is decorative on top of water, never a solid obstruction.
   place(rect(v.x,v.z,v.w,v.d,v.angle),p,v.kind!=='lotus'&&v.kind!=='formation')
   if(v.kind==='formation')req(!patches.some(q=>q.material==='water'&&patchFrame(q).overlaps(rect(v.x,v.z,v.w,v.d,v.angle))),p,'阵纹不能放入水池')
   if(v.kind==='lotus')req(patches.some(q=>q.material==='water'&&(q.angle?patchFrame(q).holds(rect(v.x,v.z,v.w,v.d)):contained(rect(v.x,v.z,v.w,v.d),rect(q.x,q.z,q.w,q.d)))),p,'荷花应位于水面内')
   return v
 })
 const items=list(raw.items??[],'lot.items',160).map((row,i)=>{
   const p='lot.items['+i+']'
   req(Array.isArray(row)&&[7,8].includes(row.length)&&Number.isSafeInteger(row[0]),p,'需要 [id,x,z,angle,sx,sy,sz,variant?]')
   const [id,x,z,a,sx,sy,sz,key='original']=row,def=lookup(id,key)
   req(def&&Array.isArray(def.size)&&def.size.length===3,p,'家具或配色不存在')
   n(x,p,-1000,1000);n(z,p,-1000,1000);n(a,p,-9999999,9999999)
   for(const s of [sx,sy,sz])n(s,p,.25,3)
   req(def.size[1]*sy<=10,p,'家具高度超过 10 米')
   place(rect(x,z,def.size[0]*sx,def.size[2]*sz,a),p)
   return row.slice()
 })
 return {x,z,size,ground,patches,objects,items}
}

// Conservative 25 cm grid, 23 cm agent radius. Grass/paving are walkable;
// water, buildings and solid models are obstacles. This is an advisory,
// not a physics/navigation-mesh promise.
function access(lot,levels,lookup){
 const ps=pts(levels[0].room), step=.25,N=Math.ceil(lot.size/step), blocked=new Uint8Array(N*N),seen=new Uint8Array(N*N),q=[]
 const solids=[
   ...lot.patches.filter(p=>p.material==='water').map(p=>patchFrame(p).box),
   ...lot.objects.filter(o=>o.kind!=='lotus'&&o.kind!=='formation').map(o=>rect(o.x,o.z,o.w,o.d,o.angle)),
   ...lot.items.map(r=>{const [id,x,z,a,sx,,sz,key='original']=r,{size}=lookup(id,key);return rect(x,z,size[0]*sx,size[2]*sz,a)})
 ]
 const world=(i,j)=>[lot.x+(i+.5)*step,lot.z+(j+.5)*step]
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){
   const [x,z]=world(i,j),k=j*N+i,b=[x-.23,z-.23,x+.23,z+.23]
   if(x>lot.x+lot.size||z>lot.z+lot.size||ps.some(p=>buildingHits(b,p))||solids.some(r=>overlap(r,b)))blocked[k]=1
 }
 function push(i,j){if(i<0||j<0||i>=N||j>=N)return;const k=j*N+i;if(!blocked[k]&&!seen[k]){seen[k]=1;q.push(k)}}
 for(let i=0;i<N;i++){push(i,0);push(i,N-1);push(0,i);push(N-1,i)}
 for(let k=0;k<q.length;k++){const v=q[k],i=v%N,j=Math.floor(v/N);push(i-1,j);push(i+1,j);push(i,j-1);push(i,j+1)}
 const warnings=[]
 for(const [k,door] of (levels[0].room.doors??[]).entries()){
   const {a,b}=door,x=(a[0]+b[0])/2,z=(a[1]+b[1])/2,d=Math.hypot(b[0]-a[0],b[1]-a[1])
   if(!d)continue
   const nx=-(b[1]-a[1])/d,nz=(b[0]-a[0])/d
   const sides=[1,-1].map(s=>[x+s*.65*nx,z+s*.65*nz]).filter(p=>!ps.some(poly=>inside(p,poly)))
   if(!sides.length)continue
   const reachable=sides.some(([u,v])=>{
     const i=Math.floor((u-lot.x)/step),j=Math.floor((v-lot.z)/step)
     return [-1,0,1].some(di=>[-1,0,1].some(dj=>{const I=i+di,J=j+dj;return I>=0&&J>=0&&I<N&&J<N&&seen[J*N+I]}))
   })
   if(!reachable)warnings.push('lot 门口 '+k+' ('+x+', '+z+') 未找到通往地皮边缘的约 0.5 米路径，请检查围栏或景观')
 }
 return warnings
}
return {materials,kinds,defaultLot,extent,pts,validate,rect,contained,access}
})()
if(typeof module!=='undefined')module.exports=DreamLot
