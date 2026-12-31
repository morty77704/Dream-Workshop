'use strict'
const assert=require('node:assert/strict')
const {build,catalog}=require('./dream.cjs')
const base={format:'dream/1',levels:[{rooms:[{rect:[0,0,7,6],doors:[[3.5,6,'oak',false]]}]}]}
assert.equal(build(base).house.version,20)
const native=[
 p=>p.levels[0].rooms[0].doors=[[3.5,6,'euro-panel',true]],
 p=>p.levels[0].rooms[0].windows=[[3.5,0,'euro-arch',false]],
 p=>p.levels[0].rooms[0].rails=[[3,'euro-colonnade']],
 p=>p.levels[0].rooms[0].rails=[[3,'euro-balustrade']],
 p=>p.levels[0].rooms[0].floor='euro-marble:2',
 p=>p.levels[0].rooms[0].wall='euro-boiserie:1',
 p=>p.levels[0].facade='euro-limestone:2',
]
const expected=['euro-panel','euro-arch','euro-colonnade','euro-balustrade','euro-marble','euro-boiserie','euro-limestone']
for(const [i,mutate] of native.entries()){
 const p=structuredClone(base);mutate(p);const h=build(p).house
 assert.equal(h.version,22,expected[i]);assert.ok(JSON.stringify(h).includes(expected[i]),expected[i])
 assert.equal(h.lot,undefined)
}
const all=catalog().components.items,eu=all.filter(x=>x.styleTags.includes('european'))
assert.equal(eu.length,7);assert.equal(all.length,23)
assert.equal(new Set(all.map(x=>x.id)).size,23)
console.log('PASS: seven European components independently promote V20 to V22 without lot')
