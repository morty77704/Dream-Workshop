// Use the public courtyard validator shipped with the architecture kit.
const fs=require('node:fs')
const bundled=fs.existsSync(__dirname+'/lot.cjs')
const yard=bundled?require('./lot.cjs'):require('../architecture/lot.cjs')
const definitions=bundled?require('./sizes.json'):require('../architecture/dream.cjs').catalog().furniture
const results={errors:[],warnings:[]}
for(const {name,home} of JSON.parse(fs.readFileSync(0,'utf8'))){
  try{
    if((home.lot.items||[]).some(([id])=>!definitions[id]) && home.customFurniture?.length){
      results.warnings.push(name+' 含定制庭院家具，请用编辑器验证地皮')
      continue
    }
    yard.validate(home.lot,home.levels,id=>definitions[id])
  }catch(e){results.errors.push(name+' · '+e.message)}
}
process.stdout.write(JSON.stringify(results))
