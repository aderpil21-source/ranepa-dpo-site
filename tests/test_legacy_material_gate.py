"""Defensive legacy material gate regression using synthetic fixture and local Node."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARNESS = r"""
import fs from 'node:fs';
import assert from 'node:assert/strict';
const source = fs.readFileSync(process.argv[1], 'utf8');
const start = source.indexOf("app.get('/material',");
const end = source.indexOf("\napp.get('/news'", start);
assert.ok(start >= 0 && end > start);
let handler;
const app = {get:(path, fn)=>{assert.equal(path,'/material');handler=fn}};
const raw = {owlFiles:[
  {code:'ЛК-FFFF0001',title:'synthetic published',url:'https://example.invalid/test',isPublished:true},
  {code:'ЛК-FFFF0002',title:'synthetic unpublished',url:'https://example.invalid/test',isPublished:false}
]};
new Function('app','safeString','portalRaw',source.slice(start,end))(
  app,(v,m)=>String(v??'').slice(0,m),async()=>raw);
for (const [code,expected] of [['ЛК-FFFF0001',200],['ЛК-FFFF0002',404],['ЛК-FFFF0003',404]]) {
  let status=200, body;
  const res={status:n=>{status=n;return res},json:data=>{body=data;return res}};
  await handler({query:{code}},res);
  assert.equal(status,expected);
  assert.equal(body.ok,expected===200);
  if(expected===200) { assert.equal(body.item.isPublished,true);assert.equal(body.item.title,'synthetic published'); }
  else {assert.equal(body.error,'not_found');assert.equal(body.item,undefined);}
}
"""


class LegacyMaterialGateTest(unittest.TestCase):
    def test_publication_gate(self):
        subprocess.run(['node', '--input-type=module', '-e', HARNESS,
                        str(ROOT / 'public-api-proxy/server.js')], check=True)


if __name__ == '__main__':
    unittest.main()
