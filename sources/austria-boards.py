"""Reads jobs.at and jobs.derstandard.at through their public sitemaps -> data/austria-boards.ndjson
A second run reads only new postings. Run: python3 data/austria-boards.py"""
import re,json,time,html,os,threading,urllib.request as U
OUT='data/austria-boards.ndjson';lock=threading.Lock()
done={json.loads(l)['url'] for l in open(OUT,encoding='utf-8')} if os.path.exists(OUT) else set()
GONE='data/cache/austria-gone.json';LIVE={}
gone=set(json.load(open(GONE,encoding='utf-8'))) if os.path.exists(GONE) else set()
def get(u):
    r=U.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; personal-job-search)'})
    return U.urlopen(r,timeout=20).read().decode('utf8','ignore')
def site(name,sm):
    allu=re.findall(r'<loc>([^<]+)',get(sm))
    if len(allu)>100:
        with lock: LIVE[name]=allu
    urls=[u for u in allu if u not in done and u not in gone];bad=0
    print(name,len(urls),flush=True)
    for u in urls:
        time.sleep(.35)
        try:t=get(u);bad=0
        except Exception as e:
            if re.search('404|410',str(e)):  # taken down, not a failure
                with lock: gone.add(u)
                continue
            bad+=1
            if bad>15: print(name,'stopped',e,flush=True);return
            if '429' in str(e) or '403' in str(e): time.sleep(20)
            continue
        o={'url':u,'src':name}
        for m in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>',t,re.S):
            try:d=json.loads(m,strict=False)
            except ValueError:continue
            for x in (d if isinstance(d,list) else d.get('@graph',[d])):
                if isinstance(x,dict) and x.get('@type')=='JobPosting':
                    L=x.get('jobLocation') or [];L=L if isinstance(L,list) else [L]
                    ad=[(l.get('address') or {}) for l in L if isinstance(l,dict)]
                    o.update(title=html.unescape(str(x.get('title',''))),company=html.unescape(str((x.get('hiringOrganization') or {}).get('name',''))),
                      location=', '.join(sorted({str(a.get('addressLocality') or a.get('addressRegion') or '') for a in ad if isinstance(a,dict)})),
                      posted=str(x.get('datePosted',''))[:10],until=str(x.get('validThrough',''))[:10],type=x.get('employmentType'),remote=x.get('jobLocationType'),
                      text=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',html.unescape(str(x.get('description','')))))[:4000])
        if 'title' not in o:
            m=re.search(r'<title>(.*?)</title>',t,re.S);o['title']=html.unescape(m[1].strip()) if m else ''
        with lock: open(OUT,'a',encoding='utf-8').write(json.dumps(o,ensure_ascii=False)+'\n')
    print(name,'done',flush=True)
T=[threading.Thread(target=site,args=a) for a in (('jobs.at','https://www.jobs.at/sitemaps/sitemap-jobs.xml'),('derstandard','https://jobs.derstandard.at/sitemaps/jobs/detailpages.xml'))]
[t.start() for t in T];[t.join() for t in T]

json.dump(sorted(gone),open(GONE,'w',encoding='utf-8'))
if LIVE: json.dump(LIVE,open('data/cache/austria-live.json','w',encoding='utf-8'))
