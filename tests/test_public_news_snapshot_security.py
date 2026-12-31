"""Public news serialization regressions with synthetic private block metadata."""
import importlib.util
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('sanitize_public_news',
                                              ROOT / 'scripts/sanitize_public_news.py')
serializer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(serializer)

FIXTURE = {'id': 'synthetic', 'status': 'published', 'title': 'Example',
           'secret': 'never-public', 'tags': ['visible', '__private'],
           'blocks': [{'type': 'text', 'content': 'visible', 'hidden': False,
                      'secret': 'never-public'},
                      {'type': 'text', 'content': 'private', 'hidden': True},
                      {'type': '__system_vk', 'hidden': False, 'publishToVk': True},
                      {'type': ['malformed'], 'hidden': False},
                      {'type': 'text', 'hidden': {'unexpected': True}, 'content': 'private'},
                      {'type': 'image', 'url': 'javascript:synthetic', 'hidden': False}]}
EXPECTED = {'id': 'synthetic', 'status': 'published', 'title': 'Example',
            'tags': ['visible'], 'blocks': [{'type': 'text', 'content': 'visible', 'hidden': False},
                                         {'type': 'image', 'url': '', 'hidden': False}]}
LEGACY_HARNESS = r"""
import fs from 'node:fs';
import assert from 'node:assert/strict';
const source=fs.readFileSync(process.argv[1],'utf8');
const start=source.indexOf('const NEWS_BLOCK_TYPES');
const end=source.indexOf('async function fetchJson',start);
assert.ok(start>=0&&end>start);
const sanitize=new Function('safeString',source.slice(start,end)+'\nreturn safeNewsPayload;')(
  (v,m)=>String(v??'').slice(0,m));
const current=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const rows=sanitize(current);
assert.equal(rows.length,current.items.length);
for(let i=0;i<rows.length;i++)assert.deepEqual(rows[i].blocks,current.items[i].blocks);
const synthetic={items:[{id:'synthetic',status:'published',title:'Example',tags:['visible','__private'],coverImage:'javascript:synthetic',blocks:[
  {type:'text',content:'visible',hidden:false,secret:'never-public'},
  {type:'text',content:'private',hidden:true},{type:'__system_vk',hidden:false},{type:['malformed'],hidden:false},
  {type:'text',hidden:{unexpected:true},content:'private'},
  {type:'image',url:'javascript:synthetic',hidden:false}
]},{id:'__system__',status:'published',blocks:[]},{id:'draft',status:'draft',blocks:[]}]};
const actual=sanitize(synthetic);
assert.equal(actual.length,1);
assert.deepEqual(actual[0].tags,['visible']);assert.equal(actual[0].coverImage,'');
assert.deepEqual(actual[0].blocks,[{type:'text',content:'visible',hidden:false},
                                   {type:'image',url:'',hidden:false}]);
"""


class PublicNewsSnapshotSecurityTest(unittest.TestCase):
    def test_synthetic_hidden_and_private_fields_do_not_escape(self):
        self.assertEqual(serializer.sanitize_public_items([FIXTURE]), [EXPECTED])
        self.assertEqual(serializer.sanitize_public_items([
            dict(FIXTURE, status='draft'), dict(FIXTURE, id='__system__'),
            dict(FIXTURE, tags=['__system__'])
        ]), [])

    def test_current_snapshot_is_already_public_and_idempotent(self):
        current = json.loads((ROOT / 'news-data.json').read_text(encoding='utf-8'))
        self.assertEqual(serializer.sanitize_public_items(current['items']), current['items'])

    def test_legacy_serializer_mocks_and_current_snapshot(self):
        subprocess.run(['node', '--input-type=module', '-e', LEGACY_HARNESS,
                        str(ROOT / 'public-api-proxy/server.js'),
                        str(ROOT / 'news-data.json')], check=True)


if __name__ == '__main__':
    unittest.main()
