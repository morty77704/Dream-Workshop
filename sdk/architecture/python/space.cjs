'use strict'
// Reads a single JSON request on stdin. All hard boundaries use the SDK's own
// predicates, including diagonal edges, notches, stair landings and shared doors.
const fs=require('node:fs')
const {geometry:E,catalog:lib}=require('./inspect.cjs')
const round=x=>Math.round(x*1e7)/1e7
function context({plan,floor,room,skip}){
 const level=plan.levels[floor]
 const shell=level.rooms.map(r=>({...r,items:[]}))
 const spec=E.compile({format:'dream/1',levels:[{rooms:shell}]},lib).house.levels[0].room
 const ps=(spec.rooms||[spec])[room].points
 const margin=level.rooms.length>1?.101:.031
 const items=[],links=[]
 for(const [j,r] of level.rooms.entries())for(const [k,row] of (r.items||[]).entries()){
  if(j===room&&k===skip)continue
  const [ref,x,z,a=0,,s=1]=row
  const id=typeof ref==='number'?ref:Number(Object.keys(lib.furniture).find(i=>lib.furniture[i].name===ref))
  if([160,161,162].includes(id))continue
  const def=lib.furniture[id]
  if(!def)throw Error('未知家具 '+ref)
  const [w,,d]=def.size.map((v,k)=>v*(Array.isArray(s)?s[k]:s))
  items.push({box:footprint(x,z,w,d,a),label:'rooms['+j+'].items['+k+'] '+def.name})
 }
 for(const u of [floor,floor+1]){
  for(const [k,row] of (plan.levels[u]?.links||[]).entries()){
   if(!u)throw Error('楼梯和挑空写在上层')
   const label='levels['+u+'].links['+k+']'
   const link=E.parseLink(row,label)
   if(u!==floor&&link.type==='void')continue
   links.push({box:E.linkBounds(link,plan.levels[u-1].height??2.85,u===floor,true),label})
  }
 }
 return {ps,rect:E.bounds(ps),margin,height:level.height??2.85,doors:spec.doors||[],
  windows:spec.windows,items,links}
}
function footprint(x,z,w,d,a){
 const c=Math.abs(Math.cos(a*Math.PI/180)),s=Math.abs(Math.sin(a*Math.PI/180))
 return E.box(x,z,(w*c+d*s)/2,(w*s+d*c)/2)
}
function obstacles(ctx,q,x,z,angle,all){
 const [w,h,d]=q.size
 const box=footprint(x,z,w,d,angle)
 const grow=m=>box.map((n,j)=>n+(j<2?-m:m))
 const out=[]
 if(h>ctx.height+1e-6)out.push('超过层高')
 const frame=grow(ctx.margin)
 if(!E.fits(frame,ctx.ps))out.push('越界或离墙太近')
 if(out.length&&!all)return out
 const clearance=grow(q.gap)
 for(const e of ctx.links)if(E.hit(e.box,clearance))out.push(e.label)
 if(q.rug)return out
 for(const e of ctx.items)if(E.hit(e.box,clearance)){
  out.push(e.label)
  if(!all)return out
 }
 for(const door of ctx.doors)if(E.blocksDoor(door,box))out.push('门口 '+door.a.join(',')+' 至 '+door.b.join(','))
 if(q.avoidWindows)for(const win of ctx.windows)
  if(h>lib.fixtures.windows[win.kind].sill&&E.blocksDoor(win,box))out.push('高家具遮窗风险')
 return out
}
// Union of occupied rectangles, counting overlaps once. Invalid layouts
// must be fixed before computing an area, rather than subtracting outside land.
function free(ctx){
 const boxes=[]
 for(const e of [...ctx.items,...ctx.links]){
  if(E.fits(e.box,ctx.ps))boxes.push(e.box)
  else if(E.overlap(ctx.ps,[[e.box[0],e.box[1]],[e.box[2],e.box[1]],
    [e.box[2],e.box[3]],[e.box[0],e.box[3]]]))throw Error(e.label+' 跨越墙体，先修复后计算面积')
 }
 const xs=[...new Set(boxes.flatMap(b=>[b[0],b[2]]))].sort((a,b)=>a-b)
 let area=E.edges(ctx.ps).reduce((s,[a,b])=>s+(a[0]*b[1]-a[1]*b[0])/2,0)
 for(let k=1;k<xs.length;k++){
  const left=xs[k-1],right=xs[k]
  let end=-Infinity
  for(const [,z,,v] of boxes.filter(b=>b[0]<right&&b[2]>left).sort((a,b)=>a[1]-b[1])){
   area-=(right-left)*Math.max(0,v-Math.max(z,end))
   end=Math.max(v,end)
  }
 }
 return round(Math.max(0,area))
}
function find(ctx,q){
 const [l,t,r,b]=ctx.rect,[w,h,d]=q.size,[x,z]=q.near
 if(h>ctx.height+1e-6)return null
 // Include flush contacts and the original target alongside samples on a grid.
 function axis(k,min,max,delta){
  if(min>max+1e-8)return []
  const v=q.near[k],xs=new Set([min,max,(min+max)/2,Math.min(max,Math.max(min,v))])
  for(let p=min;p<max;p+=q.step)xs.add(p)
  for(const e of [...ctx.items,...ctx.links])for(const p of [e.box[k]-delta-q.gap,e.box[k+2]+delta+q.gap])
   if(p>=min&&p<=max)xs.add(p)
  return [...new Set([...xs].map(round))].sort((a,b)=>Math.abs(a-v)-Math.abs(b-v))
 }
 let best=null,score=Infinity
 for(const a of q.angles){
  if(!obstacles(ctx,q,x,z,a,false).length)return [x,z,a]
  if(score===0)break
  const [,,dx,dz]=footprint(0,0,w,d,a)
  const u=dx+ctx.margin,v=dz+ctx.margin
  const xs=axis(0,l+u,r-u,dx),zs=axis(1,t+v,b-v,dz)
  for(const X of xs){
   if((X-x)**2>=score)break
   for(const Z of zs){
    const dist=(X-x)**2+(Z-z)**2
    if(dist>=score)break
    if(!obstacles(ctx,q,X,Z,a,false).length){
     score=dist;best=[X,Z,a];break
    }
   }
  }
 }
 return best
}
function query(q){
 const ctx=context(q)
 if(q.op==='free')return free(ctx)
 if(q.op==='check')return obstacles(ctx,q,...q.near,q.angles[0],true)
 if(q.op==='find')return find(ctx,q)
 throw Error('未知操作')
}
try{process.stdout.write(JSON.stringify(query(JSON.parse(fs.readFileSync(0,'utf8')))))}
catch(e){console.error(e.message);process.exitCode=1}
