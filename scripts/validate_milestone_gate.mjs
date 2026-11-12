#!/usr/bin/env node
// Fail-closed report consistency validator; does NOT run Unity or certify evidence authenticity.
import fs from 'node:fs';
import path from 'node:path';
const gates=['compilation','sceneIntegrity','editModeTests','playModeTests','playerBuild','requirements'];
const arg=(key)=>{const i=process.argv.indexOf(key);return i<0?undefined:process.argv[i+1]};
const project=arg('--project-root'), mid=arg('--milestone-id');
if(!project||!mid){console.error('Usage: node validate_milestone_gate.mjs --project-root DIR --milestone-id ID');process.exit(2)}
const root=fs.realpathSync(project), issues=[];
const inside=(p)=>p===root||p.startsWith(root+path.sep);
const evidence=(p)=>{if(typeof p!=='string'||!p.trim())return false;const dest=path.resolve(root,p);if(!inside(dest)||!fs.existsSync(dest))return false;const real=fs.realpathSync(dest);if(!inside(real))return false;const st=fs.statSync(real);return st.isFile()?st.size>0:st.isDirectory()&&fs.readdirSync(real).length>0};
const report=path.join(root,'.artifacts','qa',`milestone-${mid}-validation.json`);
let data;
try { data=JSON.parse(fs.readFileSync(report,'utf8')) } catch(e) { console.error(`BLOCKED: missing/invalid report: ${e.message}`);process.exit(1) }
if(data.milestoneId!==mid)issues.push('milestone ID mismatch');
if(data.schemaVersion!=='1.0')issues.push('schemaVersion mismatch');
if(!data.projectRevision||data.projectRevision!==data.validatedRevision)issues.push('revision mismatch or missing');
if(!data.validatedAt)issues.push('missing validatedAt');
if(data.overallStatus!=='PASS')issues.push('overallStatus not PASS');
for(const name of gates){
 const gate=data.gates?.[name];
 if(!gate||typeof gate!=='object'){issues.push(`${name}: missing gate`);continue}
 if(gate.status!=='PASS')issues.push(`${name}: not PASS`);
 if(!Array.isArray(gate.evidence)||!gate.evidence.length)issues.push(`${name}: missing evidence`);
 else for(const p of gate.evidence)if(!evidence(p))issues.push(`${name}: missing/empty/outside evidence ${p}`);
}
const build=data.gates?.playerBuild||{};
if(!Number.isInteger(build.exitCode)||build.exitCode!==0)issues.push('playerBuild: nonzero/missing exitCode');
if(!['success','succeeded'].includes(String(build.buildVerdict||'').toLowerCase()))issues.push('playerBuild: missing success verdict');
if(!build.command||!build.target||!build.outputPath)issues.push('playerBuild: missing command/target/outputPath');
if(!evidence(build.artifactPath))issues.push('playerBuild: missing/empty build artifact');
const req=data.gates?.requirements?.criteria;
if(!Array.isArray(req)||!req.length)issues.push('requirements: missing criteria');
else for(const c of req)if(!c||!c.id||c.status!=='PASS'||!c.evidence||(Array.isArray(c.evidence)&&!c.evidence.length))issues.push('requirements: missing/nonpassing criterion');
if(issues.length){console.error('BLOCKED: QA report consistency gate failed');for(const issue of issues)console.error(' - '+issue);process.exit(1)}
console.log('PASS: report consistency only; QA must verify actual build, evidence and current revision.');
