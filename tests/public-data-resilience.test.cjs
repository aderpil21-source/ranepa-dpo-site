const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const code=fs.readFileSync('public-data-resilience.js','utf8');
function setup(fetch){const window={location:{href:'https://ranepa-dpo39.ru/index.html'}};vm.runInNewContext(code,{window,URL,Response,AbortController,fetch,setTimeout:(fn)=>setTimeout(fn,15),clearTimeout});return window.dpoPublicFetch;}
const legacy='https://ranepa-dpo-public-api.onrender.com';
test('local snapshot first, including authoritative empty list',async()=>{const calls=[];const f=setup(async u=>{calls.push(u);return Response.json({schedules:[]})});const r=await f(legacy+'/schedule');assert.deepEqual(await r.json(),{schedules:[]});assert.equal(calls.length,1);assert.match(calls[0],/^https:\/\/ranepa-dpo39.ru\/schedule-data.json/)});
test('invalid JSON, HTTP failure and hung connection use independent mirror',async()=>{for(const first of [()=>Response.json({}, {status:503}),()=>new Response('<html>'),()=>new Promise(()=>{})]){let n=0;const f=setup(async u=>{if(++n===1)return first();assert.match(u,/vercel.app/);return Response.json({schedules:[]})});assert.deepEqual(await (await f(legacy+'/schedule')).json(),{schedules:[]})}});
test('both providers failing terminates',async()=>{await assert.rejects(setup(()=>new Promise(()=>{}))(legacy+'/portal'),/timeout/)});
test('material lookup survives regional blocking of one host',async()=>{
  const calls=[];
  const f=setup(async u=>{calls.push(u);if(u.includes('vercel.app'))throw Error('blocked');return Response.json({ok:true,item:{title:'Lecture',isPublished:true,url:'https://example.org/file'}})});
  const result=await f(legacy+'/material?code='+encodeURIComponent('ЛК-1234'));
  assert.equal((await result.json()).item.title,'Lecture');assert.equal(calls.length,3);
});
test('render outage uses independent service, revoked codes are never read from snapshots',async()=>{
  const f=setup(async u=>{if(u.includes('vercel.app'))throw Error('offline');return Response.json({ok:false,error:'not_found'},{status:404})});
  assert.equal((await f(legacy+'/material?code='+encodeURIComponent('ЛК-1234'))).status,404);
});
test('materials terminate even if both connections hang',async()=>{
  await assert.rejects(setup(()=>new Promise(()=>{}))(legacy+'/material?code='+encodeURIComponent('ЛК-1234')),/Material services unavailable/);
});
test('invalid HTML response does not hide the working independent service',async()=>{
  const f=setup(async u=>u.includes('vercel.app')?new Response('<html>proxy error</html>'):Response.json({ok:true,item:{title:'Lecture',isPublished:true}}));
  assert.equal((await (await f(legacy+'/material?code='+encodeURIComponent('ЛК-1234'))).json()).ok,true);
});

test('writes are not retried or rerouted',async()=>{let n=0;const options={method:'POST',body:'private'};const f=setup(async(u,o)=>{n++;assert.equal(u,legacy+'/settings');assert.equal(o,options);return new Response('ok')});await f(legacy+'/settings',options);assert.equal(n,1)});

test('one provider rate limit cannot mask a successful lookup',async()=>{
  const f=setup(async u=>u.includes('vercel.app')
    ? Response.json({ok:false,error:'too_many_requests'},{status:429})
    : Response.json({ok:true,item:{title:'Lecture',isPublished:true}}));
  assert.equal((await f(legacy+'/material?code='+encodeURIComponent('ЛК-1234'))).status,200);
});
test('material form accepts Latin keyboard and typographic dash',async()=>{
  const f=setup(async u=>{assert.equal(new URL(u).searchParams.get('code'),'ЛК-1234');return Response.json({ok:true,item:{isPublished:true}})});
  assert.equal((await f(legacy+'/material?code='+encodeURIComponent(' lk — 1234 '))).status,200);
});
test('invalid syntax is rejected without a network request',async()=>{
  const f=setup(()=>{throw Error('must not fetch')});
  assert.equal((await f(legacy+'/material?code=AB12CD')).status,400);
});

test('live sanitized news wins over stale snapshots',async()=>{const calls=[];const f=setup(async u=>{calls.push(u);return Response.json({items:[{id:'fresh'}]})});assert.deepEqual(await(await f(legacy+'/news')).json(),{items:[{id:'fresh'}]});assert.equal(calls.length,1);assert.match(calls[0],/vercel\.app\/api\/news$/)});
test('blocked live news falls back to local snapshot',async()=>{const calls=[];const f=setup(async u=>{calls.push(u);if(u.includes('/api/news'))throw Error('offline');return Response.json({items:[{id:'cached'}]})});assert.deepEqual(await(await f(legacy+'/news')).json(),{items:[{id:'cached'}]});assert.equal(calls.length,2);assert.match(calls[1],/ranepa-dpo39\.ru\/news-data\.json/)});
