#!/usr/bin/env node
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
const [xml,exitArg,out]=process.argv.slice(2);if(!out)process.exit(2);
const exitCode=Number(exitArg),source=existsSync(xml)?readFileSync(xml,'utf8'):'';
// Unity Test Framework NUnit result root is <test-run ... total="" passed="" failed="">.
const root=source.match(/<test-run\b([^>]*)>/);const attrs={};
if(root)for(const [,k,v] of root[1].matchAll(/([\w-]+)="([^"]*)"/g))attrs[k]=v;
const total=Number(attrs.total),failed=Number(attrs.failed),passed=Number(attrs.passed);
const valid=!!root&&Number.isFinite(total)&&Number.isFinite(failed)&&Number.isFinite(passed)&&attrs.total!==undefined&&attrs.failed!==undefined&&attrs.passed!==undefined;
const status=valid&&exitCode===0&&failed===0&&passed===total?'PASS':valid?'FAIL':'BLOCKED';
writeFileSync(out,JSON.stringify({status,exitCode,total:valid?total:null,passed:valid?passed:null,failed:valid?failed:null,xml},null,2)+'\n');
console.log(JSON.stringify({status,exitCode,total:valid?total:null,failed:valid?failed:null}));process.exit(status==='PASS'?0:1);
