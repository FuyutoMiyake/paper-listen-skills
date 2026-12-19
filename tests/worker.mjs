// Use the local Wrangler dry-run bundle, never a live URL.
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const {default:worker}=await import(pathToFileURL(process.argv[2]));
let called=false;
const env={ASSETS:{fetch(){called=true;throw Error('Unexpected read')}}};
for(const path of ['/','/sample.html','/test.bin']){
  const req=new Request('https://example.invalid'+path);
  assert.equal((await worker.fetch(req,env)).status,403);
}
assert.equal(called,false);
console.log('No data served when Access is unconfigured.');
