const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');

function load(relative, fetchImpl = global.fetch, consoleImpl = {warn(){}}) {
  const source = fs.readFileSync(path.join(__dirname, '../src', relative), 'utf8');
  const code = ts.transpileModule(source, {compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
  const exports = {};
  new Function('exports', 'fetch', 'console', code)(exports, fetchImpl, consoleImpl);
  return exports;
}
const png = new Uint8Array([137,80,78,71,13,10,26,10,0,0,0,0]);
const request = () => new Request('https://example.test/api/map-tiles/12/3251/1803', {headers:{Referer:'https://example.test/stores?private=1'}});
const coords = {z:'12',x:'3251',y:'1803'};

test('tiles: real HTTP transport does not send cache bypass headers upstream', async () => {
  const http=require('node:http');
  let received;
  const server=http.createServer((req,res)=>{ received=req.headers;res.setHeader('Content-Type','image/png');res.end(png); });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  try {
    const {mapTileResponse}=load('lib/map-tiles.ts',(url,options)=>fetch(`http://127.0.0.1:${server.address().port}`,options));
    assert.equal((await mapTileResponse(request(),coords)).status,200);
    assert.equal(received['cache-control'],undefined);
    assert.equal(received.pragma,undefined);
    assert.match(received['user-agent'],/^P148-HuyHieuMaps/);
    assert.equal(received.referer,'https://example.test/stores');
  } finally { server.closeAllConnections(); await new Promise(resolve=>server.close(resolve)); }
});

test('tiles: fixed upstream, valid identity/referrer, PNG, cache and coalescing', async () => {
  let calls = 0;
  const {mapTileResponse} = load('lib/map-tiles.ts', async (url, options) => {
    calls++;
    assert.equal(url,'https://tile.openstreetmap.de/12/3251/1803.png');
    assert.match(options.headers['User-Agent'],/^P148-HuyHieuMaps\/1.0/);
    assert.equal(options.headers.Referer,'https://example.test/stores');
    assert.equal(options.headers['Cache-Control'],undefined);
    await new Promise(resolve=>setTimeout(resolve,5));
    return new Response(png,{headers:{'Content-Type':'image/png','Cache-Control':'max-age=600',Age:'20',ETag:'"tile-v1"'}});
  });
  const results = await Promise.all([mapTileResponse(request(),coords),mapTileResponse(request(),coords)]);
  for(const response of results) {
    assert.equal(response.status,200);
    assert.deepEqual(new Uint8Array(await response.arrayBuffer()),png);
    const ttl=Number(response.headers.get('Cache-Control').match(/max-age=(\d+)/)[1]);
    assert.ok(ttl>=578 && ttl<=580,'upstream max-age minus Age is respected');
    assert.equal(response.headers.get('ETag'),'"tile-v1"');
  }
  await mapTileResponse(request(),coords);
  assert.equal(calls,1,'same tile is not downloaded again while cached');
});

test('tiles: limits distinct upstream downloads to avoid a connection burst',async()=>{
  let active=0,maxActive=0;
  const {mapTileResponse}=load('lib/map-tiles.ts',async()=>{
    active++;maxActive=Math.max(maxActive,active);
    await new Promise(resolve=>setTimeout(resolve,10));
    active--;
    return new Response(png,{headers:{'Content-Type':'image/png','Cache-Control':'max-age=60'}});
  });
  await Promise.all([0,1,2,3,4].map(x=>mapTileResponse(request(),{z:'12',x:String(3250+x),y:'1803'})));
  assert.equal(maxActive,2);
});

test('tiles: expired cache uses validators and accepts 304', async () => {
  let calls=0;
  const {mapTileResponse} = load('lib/map-tiles.ts',async (url,options)=>{
    if(++calls===1) return new Response(png,{headers:{'Content-Type':'image/png','Cache-Control':'max-age=0',ETag:'"tile-v1"'}});
    assert.equal(options.headers['If-None-Match'],'"tile-v1"');
    return new Response(null,{status:304,headers:{'Cache-Control':'max-age=100'}});
  });
  await mapTileResponse(request(),coords);
  const refreshed=await mapTileResponse(request(),coords);
  assert.deepEqual(new Uint8Array(await refreshed.arrayBuffer()),png);
  await mapTileResponse(request(),coords);
  assert.equal(calls,2);
});

test('tiles: reject invalid coordinates/referrer before upstream',async()=>{
  const {mapTileResponse}=load('lib/map-tiles.ts',async()=>{throw Error('must not fetch');});
  for(const invalid of [{z:'20',x:'1',y:'1'},{z:'1',x:'2',y:'1'},{z:'-1',x:'0',y:'0'},{z:'1',x:'https://bad.test',y:'0'}]) {
    assert.equal((await mapTileResponse(request(),invalid)).status,400);
  }
  const missing=await mapTileResponse(new Request('https://example.test/api/map-tiles/12/3251/1803'),coords);
  assert.equal((await missing.json()).error,'tile_missing_referer');
});

test('tiles: surface upstream errors, timeout, network and invalid images; never cache failures',async()=>{
  for(const [factory,status,code] of [
    [()=>new Response('blocked',{status:403}),403,'tile_upstream_403'],
    [()=>new Response('rate limited',{status:429}),429,'tile_upstream_429'],
    [()=>new Response('failed',{status:500}),500,'tile_upstream_500'],
    [()=>{throw new DOMException('timeout','TimeoutError');},504,'tile_timeout'],
    [()=>{throw new TypeError('network');},502,'tile_network'],
    [()=>new Response('HTML',{headers:{'Content-Type':'text/html'}}),502,'tile_invalid_image'],
    [()=>new Response('not PNG',{headers:{'Content-Type':'image/png'}}),502,'tile_invalid_image'],
  ]) {
    let calls=0;
    const {mapTileResponse}=load('lib/map-tiles.ts',async()=>{calls++;return factory();});
    const response=await mapTileResponse(request(),coords);
    assert.equal(response.status,status);assert.equal((await response.json()).error,code);
    assert.equal(response.headers.get('Cache-Control'),'no-store');
    await mapTileResponse(request(),coords);assert.equal(calls,2);
  }
});

test('tiles: server log preserves the original fetch error and nested cause',async()=>{
  const logs=[];
  const networkCause=Object.assign(new Error('connect ECONNREFUSED 127.0.0.1:443'),{code:'ECONNREFUSED',errno:-4078,syscall:'connect',address:'127.0.0.1',port:443});
  const fetchError=new TypeError('fetch failed',{cause:networkCause});
  const {mapTileResponse}=load('lib/map-tiles.ts',async()=>{throw fetchError;},{warn(...args){logs.push(args);}});
  const response=await mapTileResponse(request(),coords);
  assert.equal(response.status,502);
  assert.equal((await response.json()).error,'tile_network');
  assert.equal(logs.length,1);
  assert.equal(logs[0][0],'[store-map] tile request failed');
  assert.deepEqual(logs[0][1].error,{name:'TypeError',message:'fetch failed',cause:{name:'Error',message:'connect ECONNREFUSED 127.0.0.1:443',code:'ECONNREFUSED',errno:-4078,syscall:'connect',address:'127.0.0.1',port:443}});
});

test('location: granted is not blamed for denial; distinct denied/unknown/unavailable/timeout',()=>{
  const {locationFailure}=load('features/stores/browser-location.ts');
  assert.match(locationFailure(1,'granted'),/Trang đã được cấp quyền/);
  assert.match(locationFailure(1,'denied'),/Quyền vị trí của trang đang bị chặn/);
  for(const state of ['prompt',undefined]) assert.match(locationFailure(1,state),/Trình duyệt không cho phép/);
  for(const state of ['granted','denied','prompt',undefined]) assert.doesNotMatch(locationFailure(1,state),/Bạn chưa cấp quyền/);
  assert.match(locationFailure(2),/chưa xác định được/);
  assert.match(locationFailure(3),/quá thời gian chờ/);
});

test('location: permission query optional; Permissions Policy checked separately',async()=>{
  const {locationPermission,locationPolicyAllows}=load('features/stores/browser-location.ts');
  assert.equal(await locationPermission({}),null);
  assert.equal(await locationPermission({permissions:{query:async()=>{throw Error('unsupported');}}}),null);
  const permission={state:'granted'};
  assert.equal(await locationPermission({permissions:{query:async()=>permission}}),permission);
  assert.equal(locationPolicyAllows({permissionsPolicy:{allowsFeature:()=>false}}),false);
  assert.equal(locationPolicyAllows({featurePolicy:{allowsFeature:()=>false}}),false);
  assert.equal(locationPolicyAllows({}),true);
});

test('stores: Google Maps station searches need no API key and use the selected origin',()=>{
  const {nearbyStationUrl}=load('features/stores/store-utils.ts');
  const charging=new URL(nearbyStationUrl('charging',null));
  assert.equal(charging.origin,'https://www.google.com');
  assert.equal(charging.searchParams.get('api'),'1');
  assert.match(charging.searchParams.get('query'),/trạm sạc xe máy điện VinFast gần tôi/);
  assert.equal(charging.searchParams.has('key'),false);
  const swap=new URL(nearbyStationUrl('battery-swap',{latitude:21.03,longitude:105.85}));
  assert.match(swap.searchParams.get('query'),/trạm đổi pin xe máy điện VinFast gần 21.03,105.85/);
});
