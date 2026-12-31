'use strict'
// Emit a self-contained CommonJS program and nothing from the private editor.
const fs=require('node:fs')
const path=require('node:path')
const {catalog}=require('./dream.cjs')
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8')
const guide=read('../../AI_BUILD_GUIDE.md')
const lib=catalog()
const engine=read('engine.cjs').replace("const DreamLot = require('./lot.cjs')","const DreamLot=(()=>{const module={exports:{}};\n"+read('lot.cjs')+"\nreturn module.exports})()")
let script=read('inspect.cjs')
function inject(prefix,source){
 const lines=script.split('\n')
 const at=lines.findIndex(l=>l.startsWith(prefix))
 if(at<0)throw Error('Missing build input '+prefix)
 lines[at]=source
 script=lines.join('\n')
}
inject('const guide=()=>','const guide=()=>'+JSON.stringify(guide))
inject('const lib=require','const lib='+JSON.stringify(lib))
inject('const E=require',"const E=(()=>{\nconst module={exports:{}}\n"+engine+"\nreturn module.exports\n})()")
const out=path.resolve(process.argv[2]||path.join(__dirname,'../../dist/inspection'))
fs.mkdirSync(path.join(out,'examples'),{recursive:true})
function write(file,body){
 fs.writeFileSync(path.join(out,file),body,{flag:'wx'})
}
write('inspect.cjs',script)
write('START_HERE.md',read('inspection.md'))
write('AI_BUILD_GUIDE.md',guide)
write('LOT_GUIDE.md',read('LOT_GUIDE.md'))
for(const file of ['examples/tea.json','examples/tide.json','examples/courtyard.json'])write(file,read(file))
console.log(out)
