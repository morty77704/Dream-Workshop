#!/usr/bin/env node
'use strict'
// The original compiler is authoritative. The second pass collects independent
// issues and measurements without accepting a partial build or editing the plan.
const fs=require('node:fs')
const E=require('./engine.cjs')
const lib=require('./dream.cjs').catalog()
const guide=()=>fs.readFileSync(require('node:path').resolve(__dirname,'../../AI_BUILD_GUIDE.md'),'utf8')
const round=x=>Math.round(x*10000)/10000
const show=b=>b.map(round).join(', ')
const span=b=>round(b[2]-b[0])+' × '+round(b[3]-b[1])+' 米'
const up=x=>Math.ceil((x-1e-9)*1000)/1000
const down=x=>Math.floor((x+1e-9)*1000)/1000
const list=x=>Array.isArray(x)?x:[]
const text=x=>typeof x==='string'?x.slice(0,70):''
const reason=e=>e.message.split(' · ').slice(-1)[0]
const arr=(x,n)=>Array.isArray(x)&&x.length===n&&x.every(Number.isFinite)
const pathFor=i=>'levels['+i+']'
function inspect(plan){
 const issues=[],seen=new Set()
 let errors=0,warnings=0,compiled=false,compilerError='',truncated=false,partial=false
 const levels=list(plan?.levels)
 let notices=[]
 const stats={levels:levels.length,rooms:0,items:0,...(plan?.lot?{outdoorItems:list(plan.lot.items).length,landscapeObjects:list(plan.lot.objects).length}:{})}
 function add(severity,code,path,message,hint,extra={}){
  if(issues.length>=300){truncated=true;return}
  const key=[severity,code,path,message,extra.related].join('|')
  if(seen.has(key))return
  seen.add(key)
  const m=/^levels\[(\d+)\](?:\.rooms\[(\d+)\])?/.exec(path)
  const where=m?((+m[1]+1)+'F '+text(levels[m[1]]?.rooms?.[m[2]]?.name)).trim():''
  issues.push({severity,code,path,where,message,hint,...extra})
  if(severity==='error')errors++
  else warnings++
 }
 const fail=(...a)=>add('error',...a),warn=(...a)=>add('warning',...a)
 try{
  notices=E.compile(plan,lib).warnings
  compiled=true
 }catch(e){compilerError=e.message}
 function finish(){
  if(compiled&&notices.length&&!warnings){
   for(const w of notices)warn('COMPILER_WARNING','$',w,'请复核原编译器给出的提醒。')
  }
  if(!compiled&&compilerError.startsWith('lot'))fail('LOT','lot',compilerError,'校正地皮边界、物件占地或室外家具引用。')
  else if(!compiled&&!errors)fail('SCHEMA','$',compilerError,'按开发包语法修正该字段，再次验房。')
  if(truncated)partial=true
  issues.sort((a,b)=>Number(a.severity==='warning')-Number(b.severity==='warning'))
  return {version:'0.25',ready:compiled&&!errors&&!warnings&&!partial,compiled,
   stats,errors,warnings,partial,truncated,compilerError,issues}
 }
 if(plan?.format!=='dream/1'||!levels.length||levels.length>32){
  fail('FORMAT','$',compilerError,'请提供 dream/1 的 plan.json，包含 1–32 层。已生成的 house.json 请直接用编辑器打开。')
  return finish()
 }
 function material(kind,value,p){
  if(value===undefined)return
  const [key,v='0',...other]=typeof value==='string'?value.split(':'):[null]
  const def=lib[kind].find(q=>q.id===key||q.name===key)
  if(!def||other.length||!/^\d+$/.test(v)||!def.variants[+v]){
   const choices=def?def.variants.map((q,k)=>def.id+':'+k+' '+q.name):lib[kind].map(q=>q.id)
   fail('MATERIAL',p,'未知材质或配色 '+text(value),'可选 '+choices.join(' / '),{choices})
  }
 }
 function furniture(row,path,ps,margin,env){
  if(!Array.isArray(row)||row.length<3||row.length>6){
   fail('ITEM',path,'家具行格式无效','使用 [编号, X, Z, 角度, 款式键, 缩放]，末三项可省略。');return
  }
  const [ref,x,z,a=0,key='original',scale=1]=row
  const id=Number.isInteger(ref)?ref:Number(Object.keys(lib.furniture).find(k=>lib.furniture[k].name===ref))
  const def=lib.furniture[id]
  if(!def){fail('UNKNOWN_ITEM',path+'[0]','找不到家具 '+JSON.stringify(ref).slice(0,60),'从 --guide 选择已有数字编号或完整名称。');return}
  const name=def.name,choices=def.variants.map(v=>v.key)
  if(!def.variants.some(v=>v.key===key||v.name===key))
   fail('VARIANT',path+'[4]',name+' 不支持款式 '+JSON.stringify(key).slice(0,60),'可选 '+choices.join(' / '),{choices})
  const sizes=Array.isArray(scale)?scale:[scale,scale,scale]
  if(!arr(sizes,3)||!sizes.every(s=>s>=.25&&s<=3)){
   fail('SCALE',path+'[5]',name+' 缩放无效','填写 0.25–3 的数值或 [宽, 高, 深] 三个缩放系数。');return
  }
  if(![x,z,a].every(Number.isFinite)||Math.max(Math.abs(x),Math.abs(z))>1000||Math.abs(a)>9999999){
   fail('POSITION',path,name+' 坐标或角度无效','X、Z 须为 ±1000 以内的数字，角度用度数。');return
  }
  const [w,h,d]=def.size.map((n,k)=>n*sizes[k])
  if(h>env.height+1e-6)fail('HEIGHT',path,name+' 高 '+round(h)+' 米，层高 '+env.height+' 米','换用较矮款式，或重新安排楼层。')
  if(!ps)return
  const c=Math.abs(Math.cos(a*Math.PI/180)),s=Math.abs(Math.sin(a*Math.PI/180))
  const dx=(w*c+d*s)/2,dz=(w*s+d*c)/2
  const area=E.box(x,z,dx,dz),u=dx+margin,v=dz+margin
  if(!E.fits(E.box(x,z,u,v),ps)){
   const [l,t,r,b]=E.bounds(ps)
   const range=[up(l+u),up(t+v),down(r-u),down(b-v)]
   const [x0,z0,x1,z1]=range
   const rectangle=ps.length===4&&ps.every(([x,z])=>(x===l||x===r)&&(z===t||z===b))
   const hint=x0>x1||z0>z1?'当前朝向放不下。尝试旋转 90°、调整房间或改选家具。':
    (rectangle?'中心可用范围':'外框限制，仍要避开斜墙或缺口')+' X ['+x0+', '+x1+']，Z ['+z0+', '+z1+']。移动后复查碰撞。'
   fail('BOUNDS',path,name+' 中心 ('+x+', '+z+') 越界或贴墙过近，占地 '+span(area),hint,
    {center:[x,z],angle:a,footprint:area.map(round),centerBounds:range,margin})
  }
  env.items.push({path,name,area,rug:[160,161,162].includes(id)})
 }

 // On an otherwise sound shell, retry after excluding only the opening
 // rejected in the last pass. Preserve original indices in the report.
 function openings(env,rooms){
  const shell=rooms.map(r=>r.rect?{rect:r.rect}:{points:r.points})
  const index=shell.map(()=>({}))
  for(const [j,r] of rooms.entries())for(const k of ['doors','windows','rails']){
   if(r[k]===undefined)continue
   if(!Array.isArray(r[k])||r[k].length>(k==='rails'?64:96)){
    fail('FIXTURE_LIST',env.path+'.rooms['+j+'].'+k,'门窗或栏杆列表无效','检查数组格式和数量上限。');continue
   }
   shell[j][k]=r[k].slice()
   index[j][k]=r[k].map((_,n)=>n)
  }
  for(let tries=0;tries<32;tries++){
   try{
    const result=E.compile({format:'dream/1',levels:[{rooms:shell}]},lib)
    env.doors=result.house.levels[0].room.doors||[]
    return
   }catch(e){
    const re=/1F\.rooms\[(\d+)\]\s*\.(doors|windows)\[(\d+)\]/g
    const m=[...e.message.matchAll(re)][0]
    const location=(s,j,k,n)=>env.path+'.rooms['+j+'].'+k+'['+index[j][k][n]+']'
    if(!m){
     fail('SHELL',env.path,e.message.replace(/^1F/,env.floor+'F'),'请先修正墙体、栏杆或门窗，再检查通行。')
     partial=true;return
    }
    const [,j,k,n]=m
    const path=location(...m)
    const row=shell[j][k][n]
    const win=k==='windows',kind=row?.[2]??(win?'classic':'oak')
    const def=lib.fixtures[k][kind]
    const hint=Number.isFinite(def?.width)?
     '中心必须落在本房墙上，离两端至少 '+round(def.width/2+(win&&row?.[3]===true ? .4 : .2))+' 米。避开已有开口和交叉墙。':
     '选择有效类型 '+Object.keys(lib.fixtures[k]).join(' / ')
    fail(win?'WINDOW':'DOOR',path,reason(e).replace(re,location),hint)
    shell[j][k].splice(n,1);index[j][k].splice(n,1)
   }
  }
  partial=true
 }
 function checkFloor(l,i){
  const path=pathFor(i),rooms=list(l?.rooms),height=l?.height===undefined?2.85:l.height
  const env={path,floor:i+1,items:[],doors:[],polygons:[],reserved:[],height}
  if(!rooms.length||rooms.length>8){
   fail('ROOMS',path+'.rooms','房间数量或格式无效','每层放置 1–8 间。');partial=true;return env
  }
  if(!Number.isFinite(height)||(!i?height!==2.85:height<2.5||height>4.5||Math.abs(height*20-Math.round(height*20))>=1e-7)){
   fail('LEVEL_HEIGHT',path+'.height','净高无效','首层固定 2.85 米，其余层 2.5–4.5 米，步进 0.05 米。')
   env.height=2.85;partial=true
  }
  material('facades',l.facade,path+'.facade')
  const margin=rooms.length>1?.101:.031
  let shell=true
  stats.rooms+=rooms.length
  for(const [j,r] of rooms.entries()){
   const p=path+'.rooms['+j+']'
   let ps
   try{ps=E.outline(r,p).points}
   catch(e){fail('OUTLINE',p,reason(e),'检查字段、墙长、顶点顺序和角度。此房间的占地需修正后复验。');shell=false;partial=true}
   if(ps){
    for(const prev of env.polygons)if(E.overlap(ps,prev.ps)){
     fail('ROOM_OVERLAP',p,'与 '+prev.path+' 重叠','移动房间或调整外轮廓，墙可以共边。',{related:prev.path})
     shell=false;partial=true
    }
    env.polygons.push({ps,path:p})
   }
   if(!r||typeof r!=='object')continue
   if(!ps||ps.some((_,k)=>!Object.hasOwn(r.accents||{},k)))material('walls',r.wall,p+'.wall')
   material('floors',r.floor,p+'.floor')
   for(const [k,v] of Object.entries(r.accents||{}))material('walls',v,p+'.accents['+k+']')
   for(const [k,patch] of list(r.patches).slice(0,63).entries()){
    const a=p+'.patches['+k+']'
    material('floors',patch?.[4],a+'[4]')
    if(!ps||!Array.isArray(patch))continue
    const [x,z,w,d]=patch
    if(![x,z,w,d].every(Number.isFinite)||w<=0||d<=0||!E.fits([x,z,x+w,z+d],ps))
     fail('PATCH',a,'地板分区无效或越界','用左上角、宽和深描述矩形，四边都应在室内。')
   }
   if(r.items!==undefined&&!Array.isArray(r.items))fail('ITEMS',p+'.items','格式无效','家具列表须为数组。')
   const rows=list(r.items)
   stats.items+=rows.length
   for(const [k,row] of rows.slice(0,160).entries())furniture(row,p+'.items['+k+']',ps,margin,env)
  }
  if(rooms.reduce((n,r)=>n+list(r?.items).length,0)>160){
   fail('CAPACITY',path,'家具总数超过上限','每层最多 160 件。');partial=true
  }
  if(shell)openings(env,rooms)
  if(!rooms.some(r=>list(r?.doors).length))warn('NO_DOOR',path,'本层没有门','检查入口或确认本层用途。')
  if(i&&!list(l.links).some(s=>s?.type==='stair'))warn('NO_STAIR',path+'.links','本层没有从下层进入的楼梯','在接收楼梯的上层声明 stair。')
  return env
 }

 const floors=levels.map(checkFloor)
 for(const [i,l] of levels.entries()){
  if(l?.links===undefined)continue
  const path=pathFor(i)+'.links'
  if(!Array.isArray(l.links)||l.links.length>64||(!i&&l.links.length)){
   fail('LINKS',path,'楼层连接列表无效','楼梯和挑空写在接收它的上层，每层不超过 64 处。');continue
  }
  for(const [k,row] of l.links.entries()){
   const p=path+'['+k+']'
   let link
   try{link=E.parseLink(row,p)}catch(e){
    fail('LINK',p,reason(e),'检查 type、中心坐标、款式、尺寸或 turn（0–3）。');continue
   }
   const stair=link.type==='stair',name=stair?'楼梯':'挑空'
   const h=floors[i-1].height
   const both=[false,true].map(upper=>E.linkBounds(link,h,upper,true))
   const union=both[0].map((x,j)=>j<2?Math.min(x,both[1][j]):Math.max(x,both[1][j]))
   for(const j of stair?[i-1,i]:[i]){
    const env=floors[j],b=both[Number(j===i)]
    const label=(j+1)+'F '+name
    if(env.polygons.length&&!env.polygons.some(q=>E.fits(b,q.ps))){
     const room=env.polygons.find(q=>E.inside([link.x,link.z],q.ps))
     const size=room?'所在房间外框 '+span(E.bounds(room.ps))+'。':''
     fail('LINK_BOUNDS',p,label+' 预留范围 ['+show(b)+'] 未落在单间内',
      size+'本层预留 '+span(b)+'。'+(stair?'两层合并预留 '+span(union)+'，可尝试转向、挪位或扩大楼梯间。':'移动中心或调整挑空尺寸。'),
      {floor:j+1,required:b.map(round),combined:union.map(round),related:room?.path})
    }
    for(const f of env.items)if(E.hit(f.area,b))
     fail('LINK_ITEM',p,label+' 与 '+f.name+' 冲突','将 '+f.path+' 移出预留范围 ['+show(b)+']。',{related:f.path})
    for(const other of env.reserved)if(E.hit(other.area,b))
     fail('LINK_OVERLAP',p,label+' 与 '+other.path+' 重叠','错开两处楼层连接及平台。',{related:other.path})
    env.reserved.push({path:p,area:b})
   }
  }
 }
 for(const env of floors){
  const parts=env.items.filter(f=>!f.rug).slice(0,160)
  for(const [i,f] of parts.entries()){
   if(truncated)break
   for(const other of parts.slice(0,i))if(E.hit(f.area,other.area)){
    const [a,b]=[f.area,other.area]
    const shift=[0,1].map(k=>{
     const left=a[k+2]-b[k],right=b[k+2]-a[k]
     return left<=right?-up(left):up(right)
    })
    warn('OVERLAP',f.path,f.name+' 与 '+other.name+' 占地框重叠',
     '另一件 '+other.path+'。仅移动当前件时，X 改变 '+shift[0]+' 米或 Z 改变 '+shift[1]+' 米能分开这对家具。须复查墙和邻近物品。',{related:other.path,deltaX:shift[0],deltaZ:shift[1]})
   }
   for(const door of env.doors)if(E.blocksDoor(door,f.area))
    warn('DOOR_SPACE',f.path,f.name+' 靠近门口 ['+show(door.a)+'] → ['+show(door.b)+']','移出门宽投影或与门线保持至少 0.55 米。')
  }
 }
 return finish()
}

function format(report){
 const {stats,errors,warnings,ready,compiled,issues}=report
 const lines=[(ready?'通过':compiled?'可编译，仍需检查':'未通过')+' · '+errors+' 项错误 · '+warnings+' 项提醒',
  stats.levels+' 层 · '+stats.rooms+' 间 · '+stats.items+' 件家具']
 for(const d of issues){
  lines.push('\n'+(d.severity==='error'?'错误':'提醒')+' ['+d.code+'] '+d.where+' '+d.path,
   '  '+d.message,'  建议  '+d.hint)
 }
 if(report.compilerError)lines.push('\n原编译器首错  '+report.compilerError)
 if(report.partial)lines.push(report.truncated?'已达 300 项，先处理上述问题再复验。':'部分检查依赖有效的上游数据，请修正后复验。')
 lines.push(ready?'\n可交付 plan.json，实际动线与观感请在编辑器复核。':'\n请自行修改副本并复验。工具没有改写原稿。')
 return lines.join('\n')
}
module.exports={inspect,format}
if(require.main===module){
 const args=process.argv.slice(2)
 const json=args.includes('--json'),rest=args.filter(x=>x!=='--json')
 const help='筑梦工坊 V0.25 · 自主验房\nnode inspect.cjs plan.json [--json]\nnode inspect.cjs --guide\n退出码 0 通过，1 有错误或提醒，2 输入或运行异常。'
 try{
  if(rest.length===1&&rest[0]==='--guide')console.log(guide())
  else if(rest.length===1&&rest[0]==='--help')console.log(help)
  else{
   if(rest.length!==1||rest[0].startsWith('--'))throw Error(help)
   const raw=fs.readFileSync(rest[0]==='-'?0:rest[0],'utf8').replace(/^\uFEFF/,'')
   let plan
   try{plan=JSON.parse(raw)}catch(e){throw Error('JSON 解析失败，请检查引号、逗号和括号，去掉 Markdown 围栏。'+e.message)}
   const report=inspect(plan)
   console.log(json?JSON.stringify(report,null,2):format(report))
   process.exitCode=report.ready?0:1
  }
 }catch(e){
  if(json)console.log(JSON.stringify({version:'0.25',ready:false,compiled:false,error:e.message}))
  else console.error(e.message)
  process.exitCode=2
 }
}
