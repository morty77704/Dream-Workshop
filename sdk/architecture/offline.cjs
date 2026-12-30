// Assemble the offline page from this checkout only.
const fs=require('node:fs'),path=require('node:path')
const {build,catalog}=require('./dream.cjs')
const read=file=>fs.readFileSync(path.join(__dirname,file),'utf8')
const literal=obj=>JSON.stringify(obj).replaceAll('<','\\u003c')
const examples={}
for(const name of ['tea','tide']) {
  examples[name]=JSON.parse(read('examples/'+name+'.json'))
  build(examples[name])
}
const dir=path.resolve(process.argv[2]||path.join(__dirname,'../../dist'))
fs.mkdirSync(dir,{recursive:true})
const guide=read('guide.md')
const lib=catalog()
const lines=[guide,'## 家具速查','每行依次是编号、全名、宽×高×深（米）和可用款式。']
for(const [id,item] of Object.entries(lib.furniture))lines.push('- '+id+' '+item.name+' '+item.size.map(v=>Math.ceil(v*100)/100).join('×')+' '+item.variants.map(v=>v.key+'='+v.name).join(' / '))
for(const [key,title] of [['walls','内墙'],['floors','地板'],['facades','外墙']]) {
  lines.push('','## '+title+'速查','配色按顺序从 0 开始。')
  for(const v of lib[key])lines.push('- '+v.id+' '+v.name+'　'+v.variants.map((t,i)=>i+'='+t.name).join(' / '))
}
const card=lines.join('\n')+'\n'
fs.writeFileSync(path.join(dir,'给其他AI的建房说明.md'),card)
const page=read('ui.html').replace('/*ENGINE*/',()=>read('engine.cjs'))
  .replace('/*CARD*/',()=>literal(card)).replace('/*LIB*/',()=>literal(lib)).replace('/*SAMPLES*/',()=>literal(examples))
fs.writeFileSync(path.join(dir,'筑梦工坊-V0.22-AI房屋建造.html'),page)
