import {test} from 'node:test';
import assert from 'node:assert/strict';
import {sanitizeNews} from '../api/news.mjs';
test('only visible news and allowed fields reach browser', ()=>{
  const result=sanitizeNews({items:[
    {id:'__site_admin_settings__',status:'published',lead:'secret'},
    {id:'draft',status:'hidden',title:'private'},
    {id:'v',status:'published',tags:['__site_version__']},
    {id:'real',status:'published',title:'news',token:'secret',blocks:[
      {type:'text',content:'visible',html:'<b>visible</b>'},
      {type:'text',hidden:true,content:'secret'},
      {type:'__system_vk',content:'private'},
      {type:'image',url:'https://example.org/a.jpg',yandexUrl:'https://storage.yandexcloud.net/a.jpg',other:'secret'}]}
  ]});
  assert.equal(result.length,1);assert.equal(result[0].id,'real');
  assert.equal(result[0].blocks.length,2);assert.equal(result[0].blocks[0].content,'visible');
  assert(!JSON.stringify(result).includes('secret'));assert.equal(result[0].blocks[1].yandexUrl,'https://storage.yandexcloud.net/a.jpg');
  assert.throws(()=>sanitizeNews({error:'upstream'}));
});
