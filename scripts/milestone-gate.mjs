#!/usr/bin/env node
// Fail closed: Unity-generated structural QA + Unity Test Runner behavioral evidence.
import {readFileSync, statSync, existsSync} from 'node:fs';
import {join,resolve} from 'node:path';
const root=resolve(process.argv[2]||'.'), qa=join(root,'.artifacts/qa');
const assembly=join(qa,'assembly-report.json'), contract=join(qa,'behavior-contract.json');
const xml=join(qa,'playmode-results.xml'), spec=join(root,'.artifacts/assembly/active.json');
const failures=[];let a,c;
function readJson(p){try{return JSON.parse(readFileSync(p,'utf8'));}catch{failures.push('MISSING_OR_INVALID:'+p);return null;}}
a=readJson(assembly);c=readJson(contract);
if(a && !(a.status==='PASS'&&['gameobjects','references','compilation'].every(k=>a[k]==='PASS')&&Array.isArray(a.issues)&&a.issues.length===0)) failures.push('STRUCTURAL_QA_NOT_PASS');
if(!existsSync(spec)) failures.push('ASSEMBLY_SPEC_MISSING');
if(c){
 if(typeof c.milestone!=='string'||!c.milestone.trim())failures.push('MILESTONE_ID_MISSING');
 if(!Array.isArray(c.requiredTests)||c.requiredTests.length<2||c.requiredTests.some(x=>typeof x!=='string'||!x.trim()))failures.push('REQUIRED_BEHAVIOR_TESTS_MISSING');
 if(c.requireUpInputZero!==true)failures.push('UP_INPUT_ZERO_CONTRACT_MISSING');
}
if(!existsSync(xml)||!statSync(xml).size)failures.push('UNITY_PLAYMODE_XML_MISSING');
else {
 const content=readFileSync(xml,'utf8');
 if(!/<test-run\b/.test(content)) failures.push('NOT_NUNIT_XML');
 const cases=[...content.matchAll(/<test-case\b([^>]*?)\/?\s*>/g)].map(m=>{let attrs={};for(const p of m[1].matchAll(/([\w-]+)="([^"]*)"/g))attrs[p[1]]=p[2];return attrs;});
 for(const test of c?.requiredTests||[]){
  const hits=cases.filter(x=>x.fullname===test||x.name===test||x.fullname?.endsWith('.'+test));
  if(hits.length!==1||hits[0].result!=='Passed') failures.push('TEST_NOT_PASSED:'+test);
 }
 if(!cases.length) failures.push('NO_TEST_CASES');
 if(existsSync(spec)&&statSync(xml).mtimeMs < statSync(spec).mtimeMs)failures.push('STALE_TEST_RESULTS_VS_ASSEMBLY_SPEC');
 if(existsSync(assembly)&&statSync(xml).mtimeMs < statSync(assembly).mtimeMs)failures.push('STALE_TEST_RESULTS_VS_ASSEMBLY_QA');
}
const out={status:failures.length?'NOT_READY':'READY_FOR_APPROVAL',milestone:c?.milestone??null,failures};
console.log(JSON.stringify(out));process.exit(failures.length?1:0);
