"""Merges every source -> data/shortlist.csv without duplicates. Run: python3 data/rank.py
Main list: internships, student and junior jobs in Austria or remote, any field.
Duplicate = same company and same title; cities are merged, the link from the employer's site wins."""
import re,csv,json,os,collections,datetime
I=re.I
J=re.compile(r'\b(intern|interns|internships?|junior\w*|jr|trainee\w*|graduates?|working student|werkstudent\w*|student\w*|studierende\w*|\w*praktik\w*|entry.?level|early career|ferial\w*|new grad|volontariat\w*|diplomand\w*|berufseinsteiger\w*|(master|bachelor|diplom)arbeit\w*|summer (analyst|associate))\b',I)
D=re.compile(r'(\bdata\b|analyst|analytics|machine learning|\bml\b|\bai\b|\bki\b|\bllm|\bnlp\b|business intelligence|\bbi\b|quant|scientist|python|deep learning|datenanal|software|developer|entwickl|\bit\b|informatik|engineer)',I)
F=re.compile(r'(financ|finanz|risk|risiko|treasury|controll|audit|credit|kredit|kyc|aml|bank|investment|asset|capital|trading|fraud|buchhalt|account(ing|ant)|steuer|\btax\b|consult|berat)',I)
OLD=re.compile(r'\b(senior|sr|lead|principal|head of|director|leitung|leiter|lehrling|lehre|evaluating ai agents|unpaid)\b',I)
W=re.compile(r'(vienna|\bwien\b)',I);A=re.compile(r'(austria|österreich|\bgraz\b|\blinz\b|salzburg|innsbruck|, AT\b|(?-i:\bAT\b)|klagenfurt|villach|\bwels\b|bregenz|dornbirn|st\. pölten)',I)
R=re.compile(r'(remote|remoto|worldwide|anywhere|home ?office)',I)
WW=re.compile(r'(worldwide|anywhere|global|emea|europe|\beu\b|\beea\b|dach)',I)
OUT=re.compile(r'(\bU\.?S\.?A?\b|united states|(?-i:\b(Remote|Home) (FL|GA|NY|CT|TX|CA|OH|NC|PA|MI|IL)\b)|canada|latam|brazil|(?-i:\bBR\b)|mexico|colombia|argentin|(?-i:\bAR\b)|chile|peru|panama|india|(?-i:\bIN\b)|philippin|(?-i:\bPH\b)|manila|singapore|indonesia|jakarta|malaysia|vietnam|hanoi|thailand|bangkok|japan|tokyo|korea|china|hong kong|taiwan|australia|melbourne|sydney|new zealand|wellington|africa|nigeria|kenya|egypt|pakistan|bangladesh|sri lanka|israel|dubai|\bUAE\b|honduras|puerto|california|texas|florida|new york|ohio|wisconsin|idaho|nebraska|colorado|virginia|georgia, us|nevada|bengaluru|karnataka|dallas|avondale|analista|pessoa |vaga |banco de talentos)',I)
SUF=re.compile(r'\b(gmbh|ag|se|kg|co|inc|ltd|llc|sa|nv|bv|gesmbh|mbh|m b h|ges|group|austria|österreich|deutschland|the|and|und|flexco|eu)\b',I)
def nc(c):
    w=re.sub(r'[^\w ]',' ',SUF.sub(' ',c.lower().split(' / ')[0])).split();return ''.join(w[:2])
# "Entwicklung" and "Engineer" are not always IT: buildings, electrics, mechanics, production
NOTIT=re.compile(r'(?i)hausverwalt|electrical|elektro|mechanical|maschinenbau|hydraulic|wasserkraft|shift engineer|engineer quality|product engineer$|fertigungs|influencer|displays & remotes|physics models|robotics')
def nt(t):
    # word order, gender marks and hours do not matter: "Java Developer" = "Developer Java (m/w/d)"
    t=re.sub(r'\([^)]*\)|\[[^\]]*\]',' ',t.lower())
    t=re.sub(r'\d+([.,–-]+\d+)?\s*(%|h\b|std\w*|stunden|wochenstunden|hours?)',' ',t)
    t=re.sub(r'[:*/_](in|innen|r|n|e)\b','',t)
    w=[x for x in re.findall(r'\w+',t) if x not in NOISE]
    return ' '.join(sorted(set(w))) or t
NOISE=set('m w f d x i div gn all gender genders vz tz vollzeit teilzeit the and und for für of in im at bei der die das'.split())
AGG=re.compile(r'(jobs\.at|derstandard|himalayas|arbeitnow|startup\.jobs|welcometothejungle|remoteok|remotive|jobicy|jobspresso|4dayweek|weworkremotely|nodesk|workingnomads|landing\.jobs|arbeitsagentur|ycombinator)',I)
raw=[];LIM={};OLDEST=str(datetime.date.today()-datetime.timedelta(days=210))
LX=re.compile(r'(EU-Staatsb|EU-B[üu]rger|EWR-B[üu]rger|(österreichische|EU|EWR)[^.]{0,40}Staatsb[üu]rgerschaft|EU citizen|full access to the Austrian labou?r market|(uneingeschränkte|unbeschränkte|freie|voller|vollen)[^.]{0,30}(Arbeitsmarkt|Arbeitserlaubnis|Arbeitsbewilligung)|gültige Arbeits(erlaubnis|bewilligung|genehmigung)|valid work permit)',I)
for l in open('data/pipeline.md',encoding='utf-8'):
    if not l.startswith('- [ ] '):continue
    p=[x.strip() for x in l[6:].split(' | ')]
    if len(p)<3:continue
    loc=p[3] if len(p)>3 and not re.match(r'(posted|note):',p[3]) else ''
    raw.append((p[0],p[1],p[2].replace('\\',''),loc,(re.search(r'posted: (\S+)',l) or [0,''])[1],''))
LV='data/cache/austria-live.json';live=json.load(open(LV,encoding='utf-8')) if os.path.exists(LV) else {}
live={k:set(v) for k,v in live.items()};GN='data/cache/austria-gone.json';gone=set(json.load(open(GN,encoding='utf-8'))) if os.path.exists(GN) else set()
if os.path.exists('data/austria-boards.ndjson'):
    for l in open('data/austria-boards.ndjson',encoding='utf-8'):
        x=json.loads(l)
        if x.get('until') and x['until']<str(datetime.date.today()):continue
        if x['url'] in gone or (x.get('src') in live and x['url'] not in live[x['src']]):continue  # taken down
        q=LX.search(x.get('text') or '')
        if q:LIM[x['url']]=q[0]
        raw.append((x['url'],x.get('company') or '',x.get('title') or '',(x.get('location') or '')+', Austria',x.get('posted') or '','AT'))
jobs={};ids={};dup=0
for url,co,ti,loc,post,at in raw:
    if not co or OLD.search(ti) or (post and post<OLDEST):continue
    lt=loc+' '+ti
    place='Vienna' if W.search(lt) else 'Austria' if at or A.search(loc) else 'Remote' if R.search(lt) and not (OUT.search(lt) and not WW.search(loc)) else '' if R.search(lt) or OUT.search(loc) else 'Europe'
    if loc.count(',')>8: place='Remote'
    if not place:continue
    jr=bool(J.search(ti));f='Data/IT' if D.search(ti) and not NOTIT.search(ti) else 'Finance' if F.search(ti) else 'Other'
    if not jr and f=='Other':continue
    k=(nc(co),nt(ti),'AT' if place in('Vienna','Austria') else place)
    rid=re.search(r'myworkdayjobs\.com/.*_([A-Z]*-?\d{4,})(?:-\d{1,2})?/?$|join\.com/companies/[^/]+/(\d+)',url)  # one job under two links
    if rid:k=ids.setdefault((url.split('.')[0],rid[1] or rid[2]),k)
    o=jobs.get(k)
    if o:
        dup+=1
        if place=='Vienna':o['place']='Vienna'
        if loc and loc not in o['locs']:o['locs'].append(loc)
        if AGG.search(o['url']) and not AGG.search(url):o['url']=url
        o['posted']=max(o['posted'],post);continue
    jobs[k]=dict(place=place,level='junior/intern' if jr else 'level not stated',field=f,company=co,title=ti,locs=[loc],posted=post,url=url)
P={'Vienna':0,'Austria':1,'Remote':1.5,'Europe':4};Fi={'Data/IT':0,'Finance':0.2,'Other':2}
for o in jobs.values():
    o['main']='yes' if o['level'][0]=='j' and o['place']!='Europe' else ''
rows=sorted(jobs.values(),key=lambda o:o['posted'],reverse=True)
rows.sort(key=lambda o:(o['main']=='',o['level'][0]!='j',P[o['place']]+Fi[o['field']]))
def dump(fn,rs):
    with open(fn,'w',newline='',encoding='utf-8-sig') as h:
        w=csv.writer(h);w.writerow(['place','level','field','company','title','location','posted','url','permit_condition'])
        for o in rs:w.writerow([o['place'],o['level'],o['field'],o['company'],o['title'],'; '.join(o['locs'])[:200],o['posted'],o['url'],LIM.get(o['url'],'')])
dump('data/shortlist.csv',[o for o in rows if o['main']]);dump('data/shortlist-europe-and-other.csv',[o for o in rows if not o['main']])
m=[o for o in rows if o['main']]
print('in sources',len(raw),'| duplicates',dup,'| main list',len(m),'| other',len(rows)-len(m))
print(collections.Counter(o['place'] for o in m));print(collections.Counter((o['place'],o['field']) for o in m))
