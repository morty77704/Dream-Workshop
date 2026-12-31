'use strict'
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
const {build,catalog}=require('./dream.cjs'),Lot=require('./lot.cjs')
const example=JSON.parse(fs.readFileSync(path.join(__dirname,'examples/courtyard.json')))
const house=build(example).house
assert.equal(build(example).warnings.length,0)
assert.equal(house.version,21)
assert.equal(house.lot.items.length,2)
assert.equal(house.lot.objects.length,16)
assert.equal(house.levels[0].room.rooms.length,3)
const plain=structuredClone(example);delete plain.lot
const legacy=build(plain).house
assert.equal(legacy.version,20)
assert.equal(legacy.lot,undefined)
assert.deepEqual(legacy.levels,house.levels)
const q=Lot.defaultLot(legacy.levels);assert.equal(q.size,18)
const fits=Lot.validate(q,legacy.levels);assert.deepEqual(fits,q)
const bad=(fn,re)=>{const p=structuredClone(example);fn(p);assert.throws(()=>build(p),re)}
bad(p=>p.lot.size=5,/建筑超出地皮/)
bad(p=>p.lot.objects[0].x=-15,/超出地皮/)
bad(p=>p.lot.objects[2].x=0,p=>/建筑重叠/.test(p.message)||/重叠/.test(p.message))
bad(p=>p.lot.objects[3]={...p.lot.objects[2]},/重叠/)
bad(p=>p.lot.objects[0].z=4,/荷花应位于水面/)
bad(p=>p.lot.items[0][0]=99999,/家具或配色不存在/)
bad(p=>p.lot.items[0].push('extra'),/需要/)
bad(p=>p.lot.items[0][7]='bad',/家具或配色不存在/)
bad(p=>{p.lot.items[0][1]=0;p.lot.items[0][2]=0},/重叠/)
bad(p=>p.lot.objects.push({kind:'rock',x:0,z:-2.6,w:1,d:.5,h:1}),/出入口/)
bad(p=>p.lot.secret='private',/未知字段/)
const turn=structuredClone(example)
turn.lot.patches[1].angle=45
turn.lot.patches[7].angle=90
const turned=build(turn).house
assert.equal(turned.lot.patches[1].angle,45)
assert.equal(turned.lot.patches[7].angle,90)
bad(p=>p.lot.patches[1].angle=361,/范围/)
bad(p=>p.lot.patches[0].angle='45',/范围/)
bad(p=>p.lot.patches.push({x:0,z:8.6,w:2,d:.2,material:'stone',angle:90}),/超出地皮/)
const named=structuredClone(example);named.lot.items[0][0]=catalog().furniture[10].name
assert.equal(build(named).house.lot.items[0][0],10)
console.log('OK: independent flat-lot contract, legacy compatibility, strict validation, names')
