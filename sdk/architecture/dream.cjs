#!/usr/bin/env node
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {compile}=require('./engine.cjs')
const base=path.resolve(__dirname,'../../catalog')
const read=file=>JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''))
function catalog() {
  const idx=read(path.join(base,'index.json'))
  const get=f=>read(path.join(base,f))
  const lib={furniture:{}}
  for(const [category,{file}] of Object.entries(idx.furniture)) {
    for(const [id,item] of Object.entries(get(file)))lib.furniture[id]={...item,category}
  }
  for(const k of ['floors','walls','facades','fixtures','components'])lib[k]=get(idx[k])
  return lib
}
function build(plan) {return compile(plan,catalog())}
module.exports={build,catalog}
if(require.main===module)try {
  const [cmd,input,out,option]=process.argv.slice(2)
  if(cmd==='find') {
    const lib=catalog()
    const needle=(input||'').toLowerCase()
    for(const [id,item] of Object.entries(lib.furniture)) {
      if((id+' '+JSON.stringify(item)).toLowerCase().includes(needle))
        console.log(id,item.name,item.size.join('×'),item.variants.map(v=>v.key+'='+v.name).join(' '))
    }
  } else if(cmd==='build'||cmd==='check') {
    if(!input || cmd==='build'&&!out)throw Error('请指定设计稿，build 还需指定输出路径')
    if(out && path.resolve(input)===path.resolve(out))throw Error('输出路径不能与设计稿相同')
    const {house,warnings}=build(read(input))
    const summary=house.levels.length+' 层 · '+house.levels.reduce((n,l)=>n+l.items.length,0)+' 组室内家具'+(house.lot?' · '+house.lot.items.length+' 组室外家具 · '+house.lot.objects.length+' 个景观':'')
    warnings.forEach(w=>console.error('提醒 · '+w))
    if(cmd==='build') {
      fs.writeFileSync(out,JSON.stringify(house,null,2)+'\n',{flag:option==='--force'?'w':'wx'})
      console.log('已生成',out,summary)
    }else console.log('结构检查通过',summary)
  }else {
    console.log('node sdk/architecture/dream.cjs  find 关键词 | check plan.json | build plan.json house.json [--force]')
    if(cmd && cmd!=='--help')process.exitCode=2
  }
}catch(e) {
  console.error(e.code==='EEXIST'?'输出文件已存在，换个文件名或追加 --force':e.message)
  process.exitCode=1
}
