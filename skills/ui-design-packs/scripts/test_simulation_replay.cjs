const assert=require('node:assert/strict');
const test=require('node:test');
const fs=require('node:fs');
const path=require('node:path');
const assets=path.join(__dirname,'../assets/simulation-replay');
const api=require(path.join(assets,'replay.js'));
const load=()=>JSON.parse(fs.readFileSync(path.join(assets,'tabletop.json'),'utf8'));

test('own fixture keeps actual sample values and exact separately reported contact',()=>{
 const g=api.parse(load());
 assert.deepEqual([g.coarse.contact,g.fine.contact,g.count,g.samples.length],[.226,.226,21,21]);
 assert.equal(g.delta,.000981);
 const b=api.contactBracket(g.samples,g.coarse.contact);
 assert.equal(b.exact,false);
 assert.deepEqual([g.samples[b.before].time,g.samples[b.after].time],[.2,.3]);
 assert.deepEqual(api.contactBracket(g.samples,.2),{before:2,after:2,exact:true});
});
test('same producer summary keeps numbers but contains no playback data',()=>{
 const g=api.parse(load().report);
 assert.deepEqual(g.samples,[]);
 assert.equal(g.coarse.contact,.226);
});
test('invalid trace or altered numeric claim cannot pass as recorded evidence',()=>{
 const a=load();a.samples[0].coarse_height_m=.85;assert.throws(()=>api.parse(a),/do not agree/);
 const b=load();b.samples[2].time_s=b.samples[1].time_s;assert.throws(()=>api.parse(b),/unordered/);
 const c=load();c.report.fine.first_contact.time_s=.225;assert.throws(()=>api.parse(c),/timing/);
 const d=load();d.report.simulation_only=false;assert.throws(()=>api.parse(d),/Unsupported/);
 const e=load();e.samples.pop();assert.throws(()=>api.parse(e),/sample count/);
});
test('bundled offline HTML and standalone fixture contain exactly the same dataset',()=>{
 const content=fs.readFileSync(path.join(assets,'index.html'),'utf8');
 assert.deepEqual(JSON.parse(content.match(/id="bundled">([\s\S]*?)<\/script>/)[1]),load());
});
