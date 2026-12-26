// Load only the pure matching functions. No browser, network or package install.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const { performance } = require('node:perf_hooks')
const { prepare, find } = require('./docs/search.js')
const page = fs.readFileSync('docs/index.html','utf8')
const head = JSON.parse(page.match(/id="catalogue">(.*?)<\/script>/)[1])
const data = fs.readFileSync('docs/lookup.js', 'utf8')
const records = JSON.parse(data.slice('ftqcLookup('.length,-1))
const index = prepare([...head, ...records])
const tests = {
  'From Codes to Circuits and Back':'connections',
  'Teleportation, three ways':'teleportation',
  'Surface codes at scale':'scale',
  'decoder windows':'scale',
  'Knill EC':'quant-ph/0410199', 'Shor':'quant-ph/9605011',
  'Steane':'quant-ph/9601029','Eastin–Knill':'0811.4262',
  'cat state':'2603.05391', 'SpiderCat':'2603.05391', 'SpiderCSS':'2610.03714',
  'Poór':'2610.03714', 'Poor':'2610.03714','ZX calculus':'1903.10477',
  'dynamic codes':'dynamical','space-time':'spacetime',
  'TorIC':'quant-ph/9707021','code switching':'1403.2734',
  'MWPM':'2303.15933','BP+OSD':'1904.02703','FBQC':'2101.09310',
  'exRec':'quant-ph/0504218', 'lattice surgery':'1111.4022',
  'state preparation':'prepare','logical gates':'transform','Floquet':'2107.02194',
  'single shot':'1404.5504','QEC':'preserve', 'threshold':'quant-ph/9611025',
  'arXiv:2408.13687v1':'2408.13687',
  'https://arxiv.org/abs/2603.05391v1':'2603.05391',
  'https://arxiv.org/pdf/quant-ph/9604034v1.pdf':'quant-ph/9604034',
  'https://doi.org/10.1103/PhysRevA.55.900':'quant-ph/9604034'
}
for (const [q, id] of Object.entries(tests)) {
  const hits = find(index,q)
  assert.equal(hits[0]?.id,id,q+' → '+hits[0]?.label)
  assert.equal(hits.length,new Set(hits.map(hit => hit.id)).size)
}
assert.equal(find(index,'d7 memory')[0].label,'Distance-seven surface memory')
assert.equal(find(index,'distance 5 latency')[0].label,'Streaming decoder latency')
assert.deepEqual(find(index,'color code'),find(index,'colour code'))
assert.deepEqual(find(index,''),[])
assert.deepEqual(find(index,'unmatched-phrase-001'),[])
const ids = new Set(records.map(r=>r[4]))
for (const id of ids) assert.equal(find(index,id)[0]?.id,id)
for (const {title, arxiv} of require('./content/results.json'))
  assert.equal(find(index, title)[0]?.id, arxiv, title)
const samples = []
for(let i=0;i<60;i++) for(const q of Object.keys(tests)){
  const start = performance.now()
  find(index,q)
  samples.push(performance.now()-start)
}
samples.sort((a,b)=>a-b)
console.log(ids.size, 'source IDs,',Object.keys(tests).length,'ranked queries and five edge checks passed')
console.log('Warm in-memory matching, p95 (ms)',samples[Math.floor(samples.length*.95)].toFixed(3))
