// Dream Workshop architecture SDK 0.22. No network, dynamic evaluation or editor code.
'use strict'
const DreamLot = require('./lot.cjs')
const DreamHouse = (() => {
  const eps = 1e-7
  function need(ok, path, reason) {
    if (!ok) throw Error(path + ' · ' + reason)
  }
  function fields(obj, keys, p) {
    need(obj && typeof obj === 'object' && !Array.isArray(obj), p, '应为对象')
    for (const k of Object.keys(obj)) need(keys.split(' ').includes(k), p+'.'+k, '未知字段')
  }
  function list(v, p, lo=0, hi=512) {
    need(Array.isArray(v) && v.length>=lo && v.length<=hi, p, '需要 '+lo+' 至 '+hi+' 项的数组')
    return v
  }
  function num(x,p,a=-1000,b=1000) {
    need(Number.isFinite(x) && x>=a && x<=b, p, '应为 '+a+' 到 '+b+' 的数字')
    return x
  }
  function one(x, values,p) {
    need(values.includes(x),p,'可用值 '+values.join(' / '))
    return x
  }
  const round=x=>Math.round(x*1e8)/1e8
  const pt=(a,p)=>list(a,p,2,2).map(n=>round(num(n,p)))
  const edges=ps=>ps.map((a,i)=>[a,ps[(i+1)%ps.length]])
  const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]]
  const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]
  const cross=(a,b)=>a[0]*b[1]-a[1]*b[0]
  const len=(a,b)=>Math.hypot(...sub(a,b))
  const side=(a,b,c)=>cross(sub(b,a),sub(c,a))
  function dist(q,a,b) {
    const v=sub(b,a), w=sub(q,a)
    const t=Math.min(1,Math.max(0,dot(v,w)/(dot(v,v)||1)))
    return Math.hypot(w[0]-t*v[0],w[1]-t*v[1])
  }
  const on=(q,e)=>dist(q,...e)<eps
  function cut([a,b],[c,d]) {
    return side(a,b,c)*side(a,b,d)<-1e-12 && side(c,d,a)*side(c,d,b)<-1e-12
  }
  function gap(e,f) {
    return cut(e,f)?0:Math.min(...e.map(a=>dist(a,...f)),...f.map(a=>dist(a,...e)))
  }
  function inside(q,ps) {
    let yes=false
    for(const [a,b] of edges(ps)) {
      if(on(q,[a,b]))return true
      if((a[1]>q[1])!==(b[1]>q[1]) && q[0] < a[0]+(q[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])) yes=!yes
    }
    return yes
  }
  function bounds(ps) {
    const x=ps.map(a=>a[0]),z=ps.map(a=>a[1])
    return [Math.min(...x),Math.min(...z),Math.max(...x),Math.max(...z)]
  }
  function dimensions(ps,max,p) {
    const [a,b,c,d]=bounds(ps)
    const width=round(c-a),depth=round(d-b)
    need(width<=max && depth<=max,p,'宽深上限 '+max+' 米')
    return {width,depth}
  }
  const box=(x,z,w,d)=>[x-w,z-d,x+w,z+d]
  const corners=([a,b,c,d])=>[[a,b],[c,b],[c,d],[a,d]]
  const hit=([a,b,c,d],[x,y,u,v])=>a<u-eps && c>x+eps && b<v-eps && d>y+eps
  // Clip a segment against the open interior. This also catches notches between corners.
  function through([a,b],r) {
    let l=0,h=1
    for(const k of [0,1]) {
      const v=b[k]-a[k]
      if(Math.abs(v)<eps) {
        if(a[k]<=r[k]+eps || a[k]>=r[k+2]-eps)return false
      } else {
        const s=(r[k]-a[k])/v,t=(r[k+2]-a[k])/v
        l=Math.max(l,Math.min(s,t)); h=Math.min(h,Math.max(s,t))
      }
    }
    return h>l+eps
  }
  const fits=(r,ps)=>inside([(r[0]+r[2])/2,(r[1]+r[3])/2],ps) && !edges(ps).some(e=>through(e,r))
  // Compare open horizontal slices. Shared boundaries have zero overlap.
  function overlap(a,b) {
    if(!hit(bounds(a),bounds(b)))return false
    const ea=edges(a), eb=edges(b)
    if(ea.some(e=>eb.some(f=>cut(e,f))))return true
    const ys=[...new Set([...a,...b].map(q=>q[1]))].sort((u,v)=>u-v)
    for(let i=1;i<ys.length;i++) {
      const z=(ys[i-1]+ys[i])/2
      const spans=es=>es.filter(([p,q])=>(p[1]>z)!==(q[1]>z)).map(([p,q])=>
        p[0]+(q[0]-p[0])*(z-p[1])/(q[1]-p[1])).sort((u,v)=>u-v)
      const u=spans(ea),v=spans(eb)
      for(let j=0;j<u.length;j+=2)for(let k=0;k<v.length;k+=2)
        if(Math.max(u[j],v[k])<Math.min(u[j+1],v[k+1])-eps)return true
    }
    return false
  }
  function rect(row,p) {
    const [x,z,w,d]=list(row,p,4,4).map(n=>num(n,p))
    need(w>0 && d>0,p,'宽深必须大于零')
    return [x,z,round(num(x+w,p)),round(num(z+d,p))]
  }
  function outline(r,p) {
    fields(r,'name rect points wall floor angle patches accents doors windows rails items',p)
    need(('points' in r)!==('rect' in r),p,'rect 和 points 选一项')
    const ps=r.rect?corners(rect(r.rect,p)):list(r.points,p,3,64).map(a=>pt(a,p))
    const size=dimensions(ps,16,p), lines=edges(ps)
    for(const [i,[a,b]] of lines.entries()) {
      const [x,z]=sub(b,a)
      need(len(a,b)>=.5 && (!x || !z || Math.abs(Math.abs(x)-Math.abs(z))<eps),p+' 边 '+i,'墙长至少 0.5 米，限水平、垂直或 45°')
      const c=lines[(i+1)%lines.length][1]
      need(Math.abs(side(a,b,c))>eps || dot(sub(b,a),sub(c,b))>0,p,'墙体折回')
      for(let j=i+2;j<lines.length;j++) {
        if(!i && j===lines.length-1)continue
        need(gap(lines[i],lines[j])>=.5-eps,p,'轮廓自交或间隔小于 0.5 米')
      }
    }
    need(lines.reduce((n,[a,b])=>n+cross(a,b),0)>eps,p,'请按俯视顺时针排列顶点，例如左上、右上、右下、左下')
    const [x,z,u,v]=bounds(ps)
    // Require a usable one-metre square. Also try each vertex offset for thin rooms.
    const xs=new Set(ps.flatMap(q=>[q[0]+.5,q[0]-.5])),zs=new Set(ps.flatMap(q=>[q[1]+.5,q[1]-.5]))
    for(let i=x+.5;i<=u-.5;i+=.25)xs.add(i)
    for(let i=z+.5;i<=v-.5;i+=.25)zs.add(i)
    need([...xs].some(i=>[...zs].some(j=>fits(box(i,j,.5,.5),ps))),p,'室内需留出 1 × 1 米的区域')
    return {...size,points:ps,anchors:[]}
  }

  function compile(plan,lib) {
    fields(plan,'format name roof levels lot','设计稿')
    need(plan.format==='dream/1','format','应为 dream/1，请输入设计稿，已有 house.json 可直接交给编辑器')
    const warnings=[], info=[]
    const {kind='hip',pitch=26,color='slate',axis='auto'}=plan.roof===undefined?{}:plan.roof||{}
    if('roof' in plan)fields(plan.roof,'kind pitch color axis','roof')
    one(kind,['hip','flat','gable','xianxia'],'roof.kind')
    one(color,['slate','moss','coffee','clay','sand'],'roof.color')
    one(axis,['auto','x','z'],'roof.axis')
    need(Number.isInteger(num(pitch,'roof.pitch',10,45)),'roof.pitch','请输入整数角度')
    function finish(type,code,p) {
      need(typeof code==='string',p,'材质写作 编号:配色序号')
      const [key,n='0',...rest]=code.split(':')
      const def=lib[type].find(q=>q.id===key || q.name===key)
      need(def && !rest.length && /^\d+$/.test(n) && def.variants[+n],p,'未收录的材质或配色 '+code)
      return {id:def.id,v:+n}
    }
    function paving(code,angle,p) {
      need(num(angle,p)%45===0,p,'铺设角度需为 45 的倍数')
      return {...finish('floors',code,p),angle,scale:1}
    }
    const levels=list(plan.levels,'levels',1,32).map((l,index)=>{
      const path=(index+1)+'F'
      fields(l,'rooms height facade links',path)
      const {height=2.85,facade='lime',links=[]}=l
      need(!index?height===2.85:Math.abs(num(height,path,2.5,4.5)*20-Math.round(height*20))<eps,path,'首层固定 2.85 米，其余层 2.5–4.5 米，步进 0.05')
      const label=i=>path+'.rooms['+i+'] '+(typeof l.rooms[i]?.name==='string'?l.rooms[i].name:'')
      const rooms=list(l.rooms,path+'.rooms',1,8).map((r,i)=>outline(r,label(i)))
      const room=rooms.length===1?{...rooms[0]}:{...dimensions(rooms.flatMap(r=>r.points),32,path),rooms}
      const lines=rooms.flatMap(r=>edges(r.points)), doors=[],windows=[],rails=[],openings=[],items=[],boxes=[]
      const finishes={floors:[],walls:[],facade:{base:finish('facades',facade,path+'.facade'),faces:[]}}
      info.push({boxes,reserved:[]})
      for(const [i,r] of l.rooms.entries()) {
        const p=label(i), ps=rooms[i].points,es=edges(ps)
        for(let j=0;j<i;j++)need(!overlap(ps,rooms[j].points),p,'与 '+label(j)+' 重叠')
        const accents=r.accents===undefined?{}:r.accents
        fields(accents,es.map((_,k)=>String(k)).join(' '),p+'.accents')
        const {wall='paint',floor='oak',angle=0,patches=[],doors:ds=[],windows:ws=[],items:rows=[],rails:rs=[]}=r
        for(const [k,[a,b]] of es.entries()) {
          const code=Object.hasOwn(accents,k)?accents[k]:wall
          finishes.walls.push({a,b,style:finish('walls',code,p+' 墙 '+k)})
        }
        finishes.floors.push({room:i,rect:null,style:paving(floor,angle,p+'.floor')})
        for(const patch of list(patches,p+'.patches',0,63)) {
          const [x,z,w,d,code,turn=0]=list(patch,p,5,6)
          const area=rect([x,z,w,d],p)
          need(fits(area,ps),p,'地板分区越界')
          finishes.floors.push({room:i,rect:area,style:paving(code,turn,p+'.patches')})
        }
        for(const row of list(rs,p+'.rails',0,64)) {
          const [k,style='oak']=list(row,p,1,2)
          need(Number.isInteger(k) && es[k],p,'栏杆墙序号无效')
          one(style,Object.keys(lib.fixtures.railings),p)
          const e=es[k]
          need(!rails.some(([a,b])=>[a,b].every(q=>on(q,e)) || e.every(q=>on(q,[a,b]))),p,'重复栏杆')
          rails.push([...e,style])
        }
        function opening(row,isWin,k) {
          const at=p+(isWin?'.windows[':'.doors[')+k+']'
          const [x,z,key=isWin?'classic':'oak',flag=false]=list(row,at,2,4)
          const defs=isWin?lib.fixtures.windows:lib.fixtures.doors
          one(key,Object.keys(defs),at)
          need(typeof flag==='boolean' && !(key==='passage'&&flag),at,'开关值应为布尔值，门洞不能设为打开')
          const center=pt([x,z],at),e=es.find(edge=>on(center,edge))
          need(e,at,'中心点必须在本房间墙上')
          const trim=isWin?(flag?.32:.12):.1
          const half=defs[key].width/2
          need(e.every(q=>len(q,center)>=half+(isWin?trim+.08:.2)-eps),at,'离墙端太近，中心至少留 '+round(half+(isWin?trim+.08:.2))+' 米')
          const v=sub(e[1],e[0])
          const end=sign=>center.map((n,j)=>round(n+sign*half*v[j]/len(...e)))
          const a=end(-1), b=end(1),segment=[a,b]
          for(const other of lines)if(Math.abs(cross(v,sub(other[1],other[0])))>eps)
            need(gap(segment,other)>=(isWin?trim+.07:.19)-eps,at,'请避开交叉墙或拐角')
          for(const o of openings)
            need(gap(segment,o.segment)>=trim+o.trim+(isWin&&o.isWin?.04:0)-eps,at,'与 '+o.at+' 冲突')
          openings.push({segment,trim,isWin,at})
          if(isWin)windows.push({a,b,kind:key,curtains:flag})
          else doors.push({a,b,kind:key,open:flag})
        }
        list(ds,p+'.doors',0,96).forEach((r,k)=>opening(r,false,k))
        list(ws,p+'.windows',0,96).forEach((r,k)=>opening(r,true,k))
        for(const [k,row] of list(rows,p+'.items',0,160).entries()) {
          const at=p+'.items['+k+']'
          const [ref,x,z,a=0,variant='original',scale=1]=list(row,at,3,6)
          const id=Number.isInteger(ref)?ref:Number(Object.keys(lib.furniture).find(key=>lib.furniture[key].name===ref))
          const item=lib.furniture[id]
          need(item,at,'找不到家具 '+JSON.stringify(ref))
          const name=at+' '+item.name
          num(x,name);num(z,name);num(a,name,-9999999,9999999)
          const choice=item.variants.find(v=>v.key===variant || v.name===variant)
          need(choice,name,'可选款式 '+item.variants.map(v=>v.key).join(', '))
          const sizes=Array.isArray(scale)?list(scale,name,3,3):[scale,scale,scale]
          const [w,h,d]=item.size.map((v,j)=>v*num(sizes[j],name,.25,3))
          need(h<=height+1e-6,name,'高度 '+round(h)+' 米超过层高')
          const c=Math.abs(Math.cos(a*Math.PI/180)),s=Math.abs(Math.sin(a*Math.PI/180))
          const dx=(w*c+d*s)/2,dz=(w*s+d*c)/2
          const margin=rooms.length>1?.101:.031
          const area=box(x,z,dx,dz)
          need(fits(box(x,z,dx+margin,dz+margin),ps),name,'越界或过近墙体，中心需留出 X '+Math.ceil((dx+margin)*100)/100+' 米、Z '+Math.ceil((dz+margin)*100)/100+' 米')
          const rug=[160,161,162].includes(id)
          if(!rug)for(const other of boxes)
            if(!other.rug && hit(area,other.area))warnings.push(name+' 与 '+other.name+' 的占地框重叠，请看实景确认')
          boxes.push({name,area,rug})
          const out=[id,x,z,a,...sizes]
          if(choice.key!=='original')out.push(choice.key)
          items.push(out)
        }
      }
      need(items.length<=160 && doors.length<=96 && windows.length<=96,path,'每层最多 160 件家具、96 扇门和 96 扇窗')
      for(const o of openings)for(const [a,b] of rails)
        need(gap(o.segment,[a,b])>=o.trim+.02-eps,o.at,'与栏杆冲突')
      for(const d of doors)for(const f of boxes) {
        if(!f.rug && blocksDoor(d,f.area))warnings.push(f.name+' 距门口不足 0.55 米，请检查通行')
      }
      if(doors.length)room.doors=doors
      room.windows=windows
      if(rails.length)room.railings=rails
      const floor={version:15,height,following:false,room,items,rug:false,finishes}
      if(list(links,path+'.links',0,64).length) {
        need(index>0,path,'楼梯和挑空写在接收它的上层')
        floor.links=links.map((o,k)=>parseLink(o,path+'.links['+k+']'))
      }
      if(index && !links.some(o=>o.type==='stair'))warnings.push(path+' 没有从下层进入的楼梯')
      if(!doors.length)warnings.push(path+' 未放置门，请确认入口')
      return floor
    })
    for(const [upper,floor] of levels.entries())for(const [k,link] of (floor.links||[]).entries()) {
      const stair=link.type==='stair',label=(upper+1)+'F.links['+k+']'
      for(const i of stair?[upper-1,upper]:[upper]) {
        const r=linkBounds(link,levels[upper-1].height,i===upper,true)
        const spec=levels[i].room
        need((spec.rooms||[spec]).some(room=>fits(r,room.points)),label,'在 '+(i+1)+'F 超出单个房间，需预留 '+r.map(round).join(', '))
        const {boxes,reserved}=info[i]
        for(const f of boxes)need(!hit(f.area,r),label,'占用 '+f.name+' 的位置')
        for(const f of reserved)need(!hit(f.area,r),label,'与 '+f.name+' 冲突')
        reserved.push({area:r,name:label})
      }
    }
    const house={version:20,active:0,roof:{kind,pitch,axis,color},levels}
    if(plan.lot!==undefined){
      const lot=plan.lot
      const normalized=lot&&Array.isArray(lot.items)?{...lot,items:lot.items.map(row=>{
        if(!Array.isArray(row)||![7,8].includes(row.length))return row
        const ref=row[0],id=Number.isSafeInteger(ref)?ref:Number(Object.keys(lib.furniture).find(k=>lib.furniture[k].name===ref))
        const def=lib.furniture[id],choice=def?.variants.find(v=>v.key===(row[7]??'original')||v.name===(row[7]??'original'))
        return choice?[id,...row.slice(1,7),...(row.length===8?[choice.key]:[])]:row
      })}:lot
      const lookup=(id,key)=>{const def=lib.furniture[id];return def?.variants.some(v=>v.key===key)?def:null}
      house.version=21
      house.lot=DreamLot.validate(normalized,levels,lookup)
      warnings.push(...DreamLot.access(house.lot,levels,lookup))
    }
    if(kind==="xianxia"||levels.some(l=>l.room.doors?.some(d=>["lattice","euro-panel"].includes(d.kind))||l.room.windows?.some(d=>["lattice","euro-arch"].includes(d.kind))||l.room.railings?.some(r=>["colonnade","jade-railing","red-lattice-railing","euro-colonnade","euro-balustrade"].includes(r[2]))||l.finishes?.walls?.some(r=>["chinese-panel","ink-plaster","euro-boiserie"].includes(r.style.id))||l.finishes?.floors?.some(r=>["bluestone","rosewood","euro-marble"].includes(r.style.id))||["courtyard-plaster","euro-limestone"].includes(l.finishes?.facade?.base?.id)||l.finishes?.facade?.faces?.some(r=>["courtyard-plaster","euro-limestone"].includes(r.style.id)))||house.lot?.objects.some(o=>["plum","rockery","courtyard-wall","spirit-crystal","formation"].includes(o.kind)))house.version=22
    return {house,warnings}
  }
  function parseLink(o,at) {
    const stair=o?.type==='stair'
    fields(o,stair?'type x z turn style':'type x z w d style',at)
    const {type,x,z,turn=0,style='oak',w,d}=o
    one(type,['stair','void'],at);num(x,at);num(z,at)
    if(stair) {
      one(turn,[0,1,2,3],at);one(style,['oak','iron','walnut'],at)
      return {type,x,z,turn,style}
    }
    num(w,at,.6,30);num(d,at,.6,30);one(style,['oak','iron','none'],at)
    return {type,x,z,w,d,style}
  }
  function blocksDoor({a,b},r) {
    const [dx,dz]=sub(b,a), width=len(a,b)
    const offsets=corners(r).map(q=>dot(sub(q,a),[dx,dz])/width)
    if(Math.max(...offsets)<=0 || Math.min(...offsets)>=width)return false
    return through([a,b],r)||edges(corners(r)).some(e=>gap([a,b],e)<.55)
  }
  function linkBounds(link,height,upper=true,pad=false) {
    const {x,z,type,turn}=link
    if(type==='void') {
      const m=pad?(link.style==='none'?.04:.13):0
      return box(x,z,link.w/2+m,link.d/2+m)
    }
    const half=Math.max(3.6,Math.round(height*12)/10)/2
    const m=pad?.11:0
    const b=box(x,z,(turn%2?half:.65)+m,(turn%2?.65:half)+m)
    const edge=(turn+(upper?1:3))%4
    if(pad)b[edge]+=edge<2?-.48:.48
    return b
  }
  return {compile,linkBounds,bounds,edges,parseLink,outline,box,fits,hit,inside,overlap,blocksDoor,corners}
})()
if(typeof module!=='undefined')module.exports=DreamHouse
