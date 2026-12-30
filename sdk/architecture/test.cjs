'use strict'
const assert=require('node:assert/strict')
const {build,catalog}=require('./dream.cjs')
const tea=require('./examples/tea.json')
const tide=require('./examples/tide.json')
let checks=0
function test(name,fn) {
  try{fn();checks++}catch(e){console.error(name);throw e}
}
function reject(reason,change,source=tea) {
  test(reason,()=>{
    const draft=structuredClone(source)
    change(draft.levels[0].rooms[0],draft)
    assert.throws(()=>build(draft),reason)
  })
}
test('small home',()=>{
  const {house,warnings}=build(tea)
  assert.deepEqual(warnings,[])
  assert.equal(house.version,20)
  assert.equal(house.levels[0].room.points.length,4)
  assert.deepEqual(house.levels[0].items[0],[0,.8,2,0,1,1,1,'fern'])
  assert.equal(house.levels[0].room.windows[0].curtains,true)
})
test('two floors',()=>{
  const {house,warnings}=build(tide)
  assert.deepEqual(warnings,[])
  assert.equal(house.levels[1].links.length,2)
  assert.equal(house.levels[0].room.rooms.length,3)
  assert.equal(house.levels[1].room.railings.length,3)
  assert.equal(house.levels[0].finishes.floors.length,4)
  assert.equal(house.levels.flatMap(l=>l.items).length,43)
  assert.deepEqual(house,build(tide).house)
})
test('catalog',()=>{
  const lib=catalog()
  assert.equal(Object.keys(lib.furniture).length,87)
  for(const [id,v] of Object.entries(lib.furniture))for(const t of v.variants) {
    const room={rect:[-4,-4,8,8],items:[[v.name,0,0,45,t.key]]}
    const row=build({format:'dream/1',levels:[{rooms:[room]}]}).house.levels[0].items[0]
    assert.equal(row[0],+id)
    assert.equal(row[7]||'original',t.key)
  }
})
test('concave, touching, shared walls, no doors',()=>{
  const rooms=[{points:[[0,0],[6,0],[6,2],[3,2],[3,5],[0,5]]},{rect:[3,2,3,3]}]
  const {house}=build({format:'dream/1',levels:[{rooms}]})
  assert.equal(house.levels[0].room.width,6)
  assert.equal(house.levels[0].room.doors,undefined)
})
test('diagonal',()=>{
  const rooms=[{points:[[0,0],[6,0],[6,2],[2,6],[0,6]],windows:[[4,4,'small']]}]
  const [w]=build({format:'dream/1',levels:[{rooms}]}).house.levels[0].room.windows
  assert.ok(Math.abs(Math.hypot(w.a[0]-w.b[0],w.a[1]-w.b[1])-1.4)<1e-6)
})
test('nonfatal warnings',()=>{
  const p=structuredClone(tea)
  p.levels[0].rooms[0].items.push([2,.8,2])
  assert.ok(build(p).warnings.some(w=>w.includes('重叠')))
})
reject(/未知字段/,r=>r.door=[])
reject(/未知字段/,(_,p)=>p.roof={colour:'moss'})
reject(/format/,(_,p)=>p.format='obsolete')
reject(/楼梯和挑空/,(_,p)=>p.levels[0].links=[{}])
reject(/出口|占用/,(_,p)=>p.levels[1].rooms[2].items.push([2,8.45,3]),tide)
reject(/在 1F 超出/,(_,p)=>p.levels[1].links[0].x=9.5,tide)
reject(/层高|2.85/,(_,p)=>p.levels[0].height=3)
reject(/0.05/,(_,p)=>p.levels[1].height=3.11,tide)
reject(/重叠/,(_,p)=>p.levels[0].rooms.push({rect:[.5,.5,2,2]}))
reject(/款式/,r=>r.items[0][4]='purple')
reject(/找不到家具/,r=>r.items=[[999,1,2]])
reject(/越界/,r=>r.items=[[0,.3,2]])
reject(/超过层高/,r=>r.items=[[2,1,2,0,'original',2]])
reject(/0.25/,r=>r.items=[[0,1,2,0,'original',.18]])
reject(/配色/,r=>r.wall='paint:66')
reject(/角度/,r=>r.angle=23)
reject(/分区越界/,r=>r.patches=[[0,1,7,1,'oak']])
reject(/顺时针/,r=>{delete r.rect;r.points=[[0,0],[0,4],[5,4],[5,0]]})
reject(/45°/,r=>{delete r.rect;r.points=[[0,0],[5,0],[4,4],[0,4]]})
reject(/中心点/,r=>r.windows=[[1,1]])
reject(/墙端/,r=>r.windows=[[.95,0,'small',true]])
reject(/冲突/,r=>r.doors=[[2.5,0]])
reject(/栏杆冲突/,r=>r.rails=[[0,'iron']])
reject(/重复栏杆/,r=>r.rails=[[1],[1]])
reject(/交叉墙/,(_,p)=>p.levels[0].rooms.push({rect:[2,-3,3,3]}))
reject(/不能设为打开/,r=>r.doors=[[2,4,'passage',true]])
console.log('OK:',checks,'architecture tests')
