#!/usr/bin/env node
import {readFileSync,existsSync} from 'node:fs';
import {resolve,join} from 'node:path';
const root=resolve(process.argv[2]||'.');const file=join(root,'.artifacts/qa/assembly-report.json');
if(!existsSync(file)){console.error('BLOCKED: missing QA report');process.exit(2);}
let report;try{report=JSON.parse(readFileSync(file,'utf8'));}catch{console.error('BLOCKED: invalid QA JSON');process.exit(2);}
const checks=['gameobjects','references','compilation'];const ok=report.status==='PASS'&&checks.every(k=>report[k]==='PASS')&&Array.isArray(report.issues)&&report.issues.length===0;
console.log(JSON.stringify({status:ok?'PASS':'NOT_READY',scene:report.scene,checks:Object.fromEntries(checks.map(k=>[k,report[k]])),issues:report.issues?.length??null}));process.exit(ok?0:1);
