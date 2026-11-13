#!/usr/bin/env node
// Deterministic, byte-limited chunks; manifest contains paths and SHA256, never full content.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, relative, dirname, join, sep } from 'node:path';
import { createHash } from 'node:crypto';
const [rootArg,inputArg,outArg,maxArg='12000']=process.argv.slice(2);
if(!rootArg||!inputArg||!outArg) {console.error('usage: node chunk-context.mjs <project-root> <input-file> <output-dir> [max-bytes=12000]');process.exit(2);}
const root=resolve(rootArg),input=resolve(root,inputArg),out=resolve(root,outArg);
const within=p=>p.startsWith(root+sep);if(!within(input)||!within(out))throw Error('Paths must be within project root');
const max=Number(maxArg);if(!Number.isInteger(max)||max<512||max>32768)throw Error('max-bytes 512..32768');
const bytes=readFileSync(input);const text=bytes.toString('utf8');if(!Buffer.from(text).equals(bytes))throw Error('Only UTF-8 text supported');
const chunks=[];let current='';
for(const line of text.match(/[^\n]*\n|[^\n]+$/g)||[]){
 if(Buffer.byteLength(line)>max){if(current){chunks.push(current);current='';}let piece='';for(const char of line){if(Buffer.byteLength(piece+char)>max){chunks.push(piece);piece='';}piece+=char;}if(piece)current=piece;continue;}
 if(current&&Buffer.byteLength(current+line)>max){chunks.push(current);current='';}current+=line;
}
if(current)chunks.push(current);
mkdirSync(out,{recursive:true});const manifest={source:relative(root,input),sha256:createHash('sha256').update(bytes).digest('hex'),chunkBytes:max,chunks:[]};
for(let i=0;i<chunks.length;i++){const name=`chunk-${String(i+1).padStart(4,'0')}.txt`,data=chunks[i];writeFileSync(join(out,name),data);manifest.chunks.push({file:name,bytes:Buffer.byteLength(data),sha256:createHash('sha256').update(data).digest('hex')});}
writeFileSync(join(out,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');console.log(JSON.stringify({chunks:chunks.length,manifest:join(out,'manifest.json')}));
