import json,re,datetime,urllib.request,urllib.parse,html,pathlib,concurrent.futures
ROOT=pathlib.Path(__file__).parent; DB=ROOT/'drops.json'
SOURCES=['https://www.reddit.com/r/PKMNTCGDeals/new.json?limit=50','https://www.reddit.com/r/PKMNTCGDeals/comments.json?limit=100','https://www.reddit.com/r/PokemonTCGDeals/new.json?limit=50','https://www.reddit.com/r/PokemonTCGDeals/comments.json?limit=100','https://pokeinsider.com/pokemon-restock-tracker/','https://rincontcg.app/drops','https://restockd.app/pokemon-news','https://unripped.app/drops']
DISABLED = {u for u in SOURCES if 'reddit.com' in u or 'rincontcg.app' in u}
def fetch(url):
 req=urllib.request.Request(url,headers={'User-Agent':'PokeDropRadar/1.0 (public listing monitor)','Accept':'text/html,application/json'})
 with urllib.request.urlopen(req,timeout=15) as r: return r.geturl(),r.read(2000000).decode('utf-8','replace')
def normalize(url):
 p=urllib.parse.urlsplit(html.unescape(url).rstrip('.,);]')); host=(p.hostname or '').lower(); path=p.path
 if p.scheme!='https': return None
 if host in ('target.com','www.target.com') and re.search(r'/A-\d+',path,re.I): store='Target'; key=re.search(r'/A-(\d+)',path,re.I)[1]
 elif host in ('bestbuy.com','www.bestbuy.com') and (m:=re.search(r'/(\d{6,})\.p',path)): store='Best Buy'; key=m[1]
 elif host in ('bestbuy.com','www.bestbuy.com') and path.startswith('/product/'): store='Best Buy'; key=path.rsplit('/',1)[-1]
 elif host in ('costco.com','www.costco.com') and (m:=re.search(r'(\d{6,})(?:\.html)?/?$',path)): store='Costco'; key=m[1]
 else: return None
 return store,store+':'+key,urllib.parse.urlunsplit(('https','www.'+host.removeprefix('www.'),path,'',''))
def extract(raw):
 raw=html.unescape(raw.replace('\\/','/').replace('\\u0026','&'))
 return re.findall(r'https://[^\s<>"\\\]\)]+',raw)
def source(url):
 try:
  _,raw=fetch(url); candidates=[]
  if 'reddit.com' in url:
   for item in json.loads(raw)['data']['children']:
    d=item['data']; context=' '.join(str(d.get(k,'')) for k in ('title','body','selftext','url','link_title')); link='https://www.reddit.com'+d.get('permalink',''); candidates.extend((u,link,context[:500]) for u in extract(context))
  else: candidates=[(u,url,'') for u in extract(raw)]
  return candidates,{'url':url,'ok':True,'count':len(candidates)}
 except Exception as e: return [],{'url':url,'ok':False,'error':str(e)[:180]}
def verify(item):
 try:
  final,raw=fetch(item['url']); normalized=normalize(final)
  if not normalized or normalized[1]!=item['id']: raise ValueError('Redirected away from expected product')
  title=re.search(r'<title[^>]*>(.*?)</title>',raw,re.I|re.S); title=html.unescape(title[1]).strip() if title else ''
  if not re.search(r'pok[eé]mon|pokemon',title,re.I): raise ValueError('Product title not confirmed: '+title[:100])
  if re.search(r'access denied|captcha|page not found',title,re.I): raise ValueError('Blocked or missing page')
  item.pop('verification_error',None); item.update(title=title[:200],status='Verified product URL',verified_at=now()); return item
 except Exception as e:
  item.update(verification_error=str(e)[:180],last_attempt=now()); return None
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
 old=json.loads(DB.read_text()) if DB.exists() else {}; items={x['id']:x for x in old.get('items',[])}; pending={x['id']:x for x in old.get('pending',[])}; health=[]; previous={h['url']:h for h in old.get('sources',[])}
 def ready(u):
  h=previous.get(u,{})
  return u not in DISABLED and h.get('retry_after','')<=now()
 active=[u for u in SOURCES if ready(u)]
 for u in SOURCES:
  if u in DISABLED: health.append({'url':u,'ok':False,'error':'Paused pending approved access'})
  elif u not in active: health.append(previous[u])
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
  for candidates,h in pool.map(source,active):
   if not h['ok']: h['retry_after']=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=24)).isoformat()
   health.append(h)
   print(h,flush=True)
   for url,origin,context in candidates:
    n=normalize(url)
    if not n: continue
    store,key,clean=n
    if key not in items and key not in pending: pending[key]={'id':key,'store':store,'url':clean,'source':origin,'first_seen':now()}
  cutoff=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=24)).isoformat()
  batch=[x for x in pending.values() if x.get('last_attempt','')<=cutoff][:20]
  for item,result in zip(batch,pool.map(verify,batch)):
   print(item['id'], 'verified' if result else item.get('verification_error'),flush=True)
   if result: items[item['id']]=result; pending.pop(item['id'],None)
 print(f'Verified: {len(items)}; pending: {len(pending)}',flush=True)
 DB.write_text(json.dumps({'updated':now(),'items':sorted(items.values(),key=lambda x:x['first_seen'],reverse=True),'pending':list(pending.values())[-500:],'sources':health},indent=2))
if __name__=='__main__': main()
