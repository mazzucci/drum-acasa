const fs = require('fs')
const validator = require('./renders/validator/node_modules/gltf-validator')
async function run() {
 let ret = {}
 for(let f of fs.readdirSync('.').filter(n => n.endsWith('.glb'))) {
    const r=await validator.validateBytes(new Uint8Array(fs.readFileSync(f)),{uri:f,maxIssues:1000})
    const {numErrors, numWarnings, numInfos, messages} = r.issues
    const counts = {}
    for (const m of messages) counts[m.code]=(counts[m.code]||0)+1
    ret[f]={numErrors,numWarnings,numInfos,counts}
    console.log(f,ret[f],messages.filter(m=>m.severity<=1).slice(0,1))
    if (numErrors)process.exitCode=1
 }
 fs.writeFileSync('validation.json', JSON.stringify(ret,null,2))
}
run()
