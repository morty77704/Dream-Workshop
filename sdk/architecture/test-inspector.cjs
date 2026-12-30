'use strict'
const assert=require('node:assert/strict')
const path=require('node:path')
const fs=require('node:fs')
const os=require('node:os')
const {spawnSync}=require('node:child_process')
const {inspect}=require('./inspect.cjs')
const {build}=require('./dream.cjs')
const tea=require('./examples/tea.json')
const tide=require('./examples/tide.json')
const home=(room={})=>({format:'dream/1',levels:[{rooms:[{rect:[0,0,5,4],doors:[[4,4]],...room}]}]})
let checks=0
function check(p,...codes){
 const before=JSON.stringify(p),report=inspect(p)
 assert.equal(JSON.stringify(p),before)
 const found=report.issues.map(q=>q.code)
 for(const c of codes)assert.ok(found.includes(c),JSON.stringify(report))
 assert.equal(report.ready,!codes.length,JSON.stringify(report))
 let built
 try{built=build(p)}catch{}
 assert.equal(report.compiled,!!built)
 if(built)assert.equal(report.ready,built.warnings.length===0)
 checks++
 return report
}
check(tea);check(tide)
const broken=home({wall:'paint:999',items:[[25,.25,1,90,'missing'],[9999,1,1],[10,2,2],[10,2,2]]})
const bad=check(broken,'MATERIAL','BOUNDS','VARIANT','UNKNOWN_ITEM','OVERLAP')
assert.deepEqual(bad.issues.find(q=>q.code==='VARIANT').path,'levels[0].rooms[0].items[0][4]')
const placement=bad.issues.find(q=>q.code==='BOUNDS')
const [x,z]=placement.centerBounds
check(home({items:[[25,x,z,90]]}))
check(home({items:[[10,2,2],[10,2,2]]}),'OVERLAP')
check(home({items:[[160,2,2],[10,2,2]]}))
check(home({items:[[10,4,3.45]]}),'DOOR_SPACE')
check(home({items:[[2,2,2,0,'original',2]]}),'HEIGHT')
check(home({items:[[10,2,2,0,'original',[1,0,1]]]}),'SCALE')
check(home({doors:[]}), 'NO_DOOR')
const openings=check(home({windows:[[2,1],[2,0],[2,0],[.25,0]],doors:[[4,4],[4,4]]}),'WINDOW','DOOR')
assert.equal(openings.errors,4)
assert.equal(openings.issues.at(-1).path,'levels[0].rooms[0].windows[3]')
const multi=home()
multi.levels[0].rooms.push({rect:[1,1,2,2]})
check(multi,'ROOM_OVERLAP')
check(home({patches:[[4,2,2,2,'oak']]}),'PATCH')
const stair=home()
stair.levels.push({rooms:[{rect:[0,0,5,4],doors:[[4,4]]}],links:[{type:'stair',x:2.5,z:2,turn:0}]})
const st=check(stair,'LINK_BOUNDS')
assert.deepEqual(st.issues.map(q=>q.floor),[1,2])
stair.levels[1].links[0].turn=1
check(stair)
stair.levels[0].rooms[0].items=[[10,2,2]]
check(stair,'LINK_ITEM')
stair.levels[1].links.push({type:'void',x:2.5,z:2,w:1,d:1})
check(stair,'LINK_OVERLAP')
check({format:'dream/1',levels:[{rooms:[null]}]},'OUTLINE')
check(null,'FORMAT')
check({version:20,levels:[]},'FORMAT')
check(home({items:[null,[1,1,'x']]}),'ITEM','POSITION')
const loose=home({items:[[10,3.5,3]]})
const room=loose.levels[0].rooms[0]
delete room.rect
Object.assign(room,{points:[[0,0],[5,0],[5,2],[2,2],[2,4],[0,4]],doors:[[1,4]]})
check(loose,'BOUNDS')
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'dream-inspect-'))
try{
 const pack=spawnSync(process.execPath,[path.join(__dirname,'pack-inspector.cjs'),dir],{encoding:'utf8'})
 assert.equal(pack.status,0,pack.stderr)
 function run(input,argv=['-','--json'],status=0){
  const r=spawnSync(process.execPath,['inspect.cjs',...argv],{cwd:dir,input,encoding:'utf8'})
  assert.equal(r.status,status,r.stderr+'\n'+r.stdout.slice(0,300))
  checks++
  return r.stdout
 }
 assert.deepEqual(JSON.parse(run(JSON.stringify(broken),undefined,1)),bad)
 assert.ok(JSON.parse(run('\uFEFF'+JSON.stringify(tea))).ready)
 assert.ok(JSON.parse(run('bad json',undefined,2)).error)
 assert.ok(JSON.parse(run('', ['not-found.json','--json'],2)).error)
 assert.ok(run('', ['examples/tide.json']).includes('通过'))
 assert.equal(run('', ['--guide']).trim(),fs.readFileSync(path.join(dir,'AI_BUILD_GUIDE.md'),'utf8').trim())
}finally{fs.rmSync(dir,{recursive:true,force:true})}
console.log('OK:',checks,'inspection tests')
