#!/usr/bin/env node
// Legacy entry point now uses the stronger milestone gate to prevent false PASS.
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
const script=join(dirname(fileURLToPath(import.meta.url)),'milestone-gate.mjs');
const r=spawnSync(process.execPath,[script,...process.argv.slice(2)],{stdio:'inherit'});
process.exit(r.status??2);
