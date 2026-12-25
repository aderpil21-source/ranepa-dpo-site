// Public-only news proxy. Never forward the raw CMS response or private blocks.
const SOURCE = 'https://script.google.com/macros/s/AKfycbznjvWDxlxxlANkzTCChnvlyEbW3N74vpOEE8pJaccExiXQG7DZU1SghQApDslMNEOk/exec?type=news';
const origins = new Set(['https://ranepa-dpo39.ru','https://www.ranepa-dpo39.ru','https://aderpil21-source.github.io','https://ranepa-dpo-site.vercel.app']);
const str = (v,max=8000) => typeof v === 'string' ? v.slice(0,max) : '';
const url = v => {try {const u=new URL(v); return u.protocol==='https:' ? u.href : '';}catch{return '';}};
const types=new Set(['text','insert','image','video']);
export function sanitizeNews(raw) {
  if (!raw || !Array.isArray(raw.items)) throw new Error('invalid_upstream');
  return raw.items.filter(n=>n&&typeof n.id==='string'&&n.id&&n.status==='published'&&!n.id.startsWith('__')&&!(Array.isArray(n.tags)&&n.tags.some(t=>t==='__system__'||t==='__site_version__'))).map(n=>({
    id:str(n.id,200),title:str(n.title,2000),lead:str(n.lead),tags:Array.isArray(n.tags)?n.tags.filter(t=>typeof t==='string'&&!t.startsWith('__')).map(t=>str(t,200)).slice(0,30):[],
    coverImage:url(n.coverImage),coverImageGoogleUrl:url(n.coverImageGoogleUrl),coverImageYandexUrl:url(n.coverImageYandexUrl),
    status:'published',createdAt:str(n.createdAt,200),updatedAt:str(n.updatedAt,200),
    blocks:(Array.isArray(n.blocks)?n.blocks:[]).filter(b=>b&&!b.hidden&&types.has(b.type)).slice(0,200).map(b=>({
      type:b.type,hidden:false,content:str(b.content,50000),html:str(b.html,50000),caption:str(b.caption,2000),
      url:url(b.url),googleUrl:url(b.googleUrl),yandexUrl:url(b.yandexUrl),presentation:str(b.presentation,40),provider:str(b.provider,40)
    }))
  }));
}
export default async function handler(req,res) {
  const origin=req.headers.origin;
  if(origins.has(origin)) res.setHeader('Access-Control-Allow-Origin',origin);
  res.setHeader('Vary','Origin');
  res.setHeader('Content-Type','application/json; charset=utf-8');
  res.setHeader('X-Content-Type-Options','nosniff');
  res.setHeader('Cache-Control','no-store');
  if(req.method!=='GET'){res.statusCode=405;return res.end(JSON.stringify({ok:false,error:'method_not_allowed'}));}
  try {
    const response=await fetch(SOURCE,{signal:AbortSignal.timeout(7500),cache:'no-store',redirect:'follow'});
    if(!response.ok) throw new Error('upstream_unavailable');
    const items=sanitizeNews(await response.json());
    res.setHeader('Cache-Control','public, max-age=0, s-maxage=20');
    return res.end(JSON.stringify({items}));
  } catch {
    res.statusCode=503;
    return res.end(JSON.stringify({ok:false,error:'news_unavailable'}));
  }
}
