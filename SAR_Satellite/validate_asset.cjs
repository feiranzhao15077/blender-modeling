const fs=require('node:fs');
const path=require('node:path');
const validator=require('gltf-validator');
const file=path.join(__dirname,'SAR_Satellite_Web.glb');
validator.validateBytes(new Uint8Array(fs.readFileSync(file)),{uri:'SAR_Satellite_Web.glb',maxIssues:80}).then(report=>{
  fs.writeFileSync(path.join(__dirname,'GLB_Validation.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify({errors:report.issues.numErrors,warnings:report.issues.numWarnings,information:report.issues.numInfos}));
  process.exitCode=report.issues.numErrors?1:0;
});
