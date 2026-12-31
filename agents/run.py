#!/usr/bin/env python3
"""Dispatcher of the agent network. Run it from the career-ops folder:
  python3 data/agents/run.py scan          read every source, build one list without duplicates
  python3 data/agents/run.py next N        take the N best new postings (reads 3N, keeps the best by fit)
  python3 data/agents/run.py fit SLUG...   fit score 0-100 with reasons
  python3 data/agents/run.py add URL COMPANY TITLE PLACE   add one posting by hand
  python3 data/agents/run.py quick FILE    postings from a JSON list (url, company, title, place, jd): folder, CV order by the posting text, PDF
  python3 data/agents/run.py build SLUG    build the CV PDF from cv-plan.json
  python3 data/agents/run.py check SLUG    automatic check of letter and CV
  python3 data/agents/run.py status        where every posting stands
  python3 data/agents/run.py pack          data/batch-ready.md: what waits for your approval
Personal settings live in data/agents/candidate.json. Optional there:
  only_places     ["Vienna","Austria","Remote"]: other places are skipped unless the text says fully remote
  skip_companies  regex of employers never to propose
  quick           bullet order and skill groups for `quick`, see example/candidate.json
"""
import sys,os,re,json,csv,subprocess,datetime,html,urllib.request,urllib.error
sys.path.insert(0,'data')
O='data/offers';A='data/agents'
rd=lambda p:open(p,encoding='utf-8').read()
def jl(p,d=None):
    try:return json.loads(rd(p))
    except (OSError,ValueError):return d
def jw(p,o):open(p,'w',encoding='utf-8').write(json.dumps(o,ensure_ascii=False,indent=1))
def sh(*a,**k):return subprocess.run(a,capture_output=True,text=True,**k)
C=jl(f'{A}/candidate.json') or sys.exit('data/agents/candidate.json is missing or not valid JSON')
CV=lambda s:f"output/{C['file_name']}-CV-{s}.pdf"
LT=lambda s:f"output/{C['file_name']}-Cover-Letter-{s}.pdf"
slugs=lambda:sorted(d for d in os.listdir(O) if os.path.exists(f'{O}/{d}/job.json'))
def key(c,t):
    n=lambda s:re.sub(r'[\W_]+','',re.sub(r'\([^)]*\)','',s.lower()))
    return n(re.sub(r'(?i)\b(gmbh|ag|se|inc|ltd|llc|group)\b','',c)),n(t)
def slugify(c,t):
    s=lambda x,n:'-'.join(re.findall(r'[A-Za-z0-9]+',x.translate(str.maketrans({'ä':'ae','ö':'oe','ü':'ue','Ä':'Ae','Ö':'Oe','Ü':'Ue','ß':'ss'})))[:n])
    t=re.sub(r'\([^)]*\)',' ',t);return (s(c,2)+'-'+s(t,5)).strip('-')
NOWAY=re.compile(r'(must (be|reside|live|be located|be based) in the (US|U\.S\.|United States)|US-based only|only (accept|consider)[^.]{0,40}(US|United States)|authorized to work in the (US|U\.S\.|United States)|U\.S\. citizen|401\(k\)|eligible to work in the (US|U\.S\.|United States)|(within|anywhere in|located in|residents? of) the (US|U\.S\.|United States)|legally (authorized|entitled) to work in (the U|Canada)|wohnsitz in deutschland|residencia en|reside in (?!austria|europe|the eu)[A-Z]|enrolled[^.]{0,60}\bin (ireland|the uk|france|germany|spain|poland)|based in (india|brazil|the philippines))',re.I)
NEVER=re.compile(r'indefinite right to work in|top secret',re.I)  # holds for office jobs too
FULL=re.compile(r'(?<!not )\b(fully|100 ?%|completely) remote\b(?! days)',re.I)
ABROAD=re.compile(r'\b(romania|poland|polska|portugal|spain|italy|france|greece|cyprus|bulgaria|serbia|hungary|croatia|turkey|ukraine|estonia|latvia|lithuania|india|philippines|brazil|mexico|colombia|canada|usa|uk)\b',re.I)
SEN=re.compile(r'\b([3-9]|1\d)\+? ?(\+|or more|plus)? ?(years|yrs|jahre)[^.]{0,40}(experience|erfahrung)',re.I)

# fit orders the queue, it never drops a posting. C['have'] and C['miss'] are [label, regex, weight, optional list of places].
def fit(title,text,place=''):
    x=title+' '+text;s=20;why=[]
    for n,rx,w,*only in C['have']+C['miss']:
        hit=(not only or place in only[0]) and re.search(rx,x,re.I)
        if hit and n==C['other_language_label'] and re.search(C['own_language'],x,re.I) and not re.search(rx,title,re.I):continue  # your language is asked for as well
        if hit:
            s+=w+(4 if w>0 and re.search(rx,title,re.I) else 0);why.append(('+' if w>0 else '-')+n)
    if re.search(r'werkstudent|working student|student ?job|studentenjob|studentjob|praktik|intern(ship)?\b|teilzeit|part.time',title,re.I):s+=8;why.append('+student job')
    s+=C['places'].get(place,C['places']['other'])
    return max(0,min(100,s)),why

def freeslug(c,t,url):
    s=b=slugify(c,t);n=1
    while (j:=jl(f'{O}/{s}/job.json')) and j['url']!=url:n+=1;s=f'{b}-{n}'  # similar titles must not overwrite each other
    return s

def scan():
    env=dict(os.environ)
    def go(n,*a,**e):
        r=sh(*a,env={**env,**e});print(n,'OK' if r.returncode==0 else 'ERROR: '+(r.stderr or r.stdout)[-200:],flush=True)
    here=os.getcwd()
    go('employers and boards','node','scan.mjs','--since','14')
    go('index: Austria','node','scan.mjs',CAREER_OPS_PORTALS=here+'/data/portals-map-austria.yml')
    go('index: remote','node','scan.mjs',CAREER_OPS_PORTALS=here+'/data/portals-map-remote.yml')
    go('jobs.at and derStandard',sys.executable,'data/austria-boards.py')
    go('all employer boards','node','scan-ats-full.mjs','--since','120','--skip-vendors','paylocity','--resume-if-compatible',CAREER_OPS_PORTALS=here+'/data/portals-full.yml')
    r=sh(sys.executable,'data/rank.py');print(r.stdout,r.stderr[-300:])

def ld_text(url):
    # Workday, join.com and others keep the text in JobPosting markup, which fetch-jd.mjs does not read
    try:h=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read(5_000_000).decode('utf8','replace')
    except urllib.error.HTTPError as e:return None if e.code==429 else ''  # None: the site asks us to wait
    except (OSError,ValueError):return ''
    for m in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>',h,re.S):
        try:o=json.loads(m,strict=False)
        except ValueError:continue
        for x in (o if isinstance(o,list) else o.get('@graph') or [o]):
            if isinstance(x,dict) and x.get('@type')=='JobPosting':
                b=re.sub(r'<[^>]+>',' ',html.unescape(x.get('description') or ''))
                return f"Posted: {(x.get('datePosted') or '')[:10]} {html.unescape(b)}"
    return ''

def jd_text(url,boards):
    if url in boards:return boards[url]
    t=ld_text(url)
    if t is None or len(t)>=400:return t
    r=sh('node','fetch-jd.mjs',url,'--visible',timeout=90);t=r.stdout.strip()
    try:
        o=json.loads(t);t=o.get('text') or o.get('description') or o.get('jd') or t
    except ValueError:pass
    return html.unescape(re.sub(r'<[^>]+>',' ',t)) if r.returncode==0 else ''

def nxt(n):
    seen=set()
    for s in slugs():
        j=jl(f'{O}/{s}/job.json')
        if j.get('why')=='no text' and j.get('taken')!=str(datetime.date.today()):continue  # another day: try again
        seen.add(key(j['company'],j['title']));seen.add(j['url'])
    ap=rd('data/applications.md') if os.path.exists('data/applications.md') else ''
    done=set()  # already in the tracker
    for l in ap.splitlines():
        c=[x.strip() for x in l.split('|')]
        if len(c)>5 and c[1].isdigit():done.add(key(c[3],c[4]))
    boards={}
    for l in open('data/austria-boards.ndjson',encoding='utf-8'):
        x=json.loads(l);boards[x['url']]=x.get('text') or ''
    rows=[]
    for f in ('data/shortlist.csv','data/shortlist-europe-and-other.csv'):
        rows+=list(csv.DictReader(open(f,encoding='utf-8-sig')))
    P={'Vienna':0,'Remote':1,'Austria':2,'Europe':4};F={'Data/IT':0,'Finance':1,'Other':5}
    core=re.compile(r'(?i)\b(data|analy|machine learning|ml|ai|ki|bi|quant|risk|risiko|software|python)')
    today=datetime.date.today()
    def sc(r):
        try:age=(today-datetime.date.fromisoformat(r['posted'][:10])).days
        except ValueError:age=20
        agg=bool(re.search(r'himalayas|arbeitnow|startup\.jobs|remoteok|jobs\.at|derstandard',r['url']))
        return P.get(r['place'],6)+F.get(r['field'],5)+(0 if core.search(r['title']) else 2)+min(age,40)/20+agg*0.7+(r['level'][0]!='j')*4
    OK=re.compile(r'(?i)austria|österreich|vienna|wien|worldwide|anywhere|europe|\beu\b|emea|dach')
    BARE=re.compile(r'(?i)^[\s,;·/-]*((fully )?remote|home ?office|full-time|headquarter)?([\s,;·/-]+(remote( work)?|home ?office))*[\s,;·/-]*$')
    base=sc
    def sc(r):  # remote but tied to another country: after the open ones
        return base(r)+(3 if r['place']=='Remote' and not OK.search(r['location']) and not BARE.match(r['location']) else 0)
    rows.sort(key=sc);got=0;pool=[];only=C.get('only_places');skip=C.get('skip_companies');tries=0
    for r in rows:
        if got>=3*n:break
        k=key(r['company'],r['title'])
        if k in seen or r['url'] in seen or (k[0],k[1]) in done:continue
        if skip and re.search(skip,r['company'],re.I):continue
        away=only and r['place'] not in only
        if away:
            tries+=1
            if tries>5*n:break  # shortcut: reads 5N postings from other places per run, raise it if remote jobs run dry
        seen.add(k)
        try:t=jd_text(r['url'],boards)
        except subprocess.TimeoutExpired:t=''
        if t is None:continue  # not recorded, the posting comes back next time
        if away and FULL.search(t):r['place']='Remote';away=False
        tied=only and r['place']=='Remote' and ABROAD.search(re.sub(r'[\W_]+',' ',r['title']+' '+r['url'].split('/',3)[-1]))
        why='no text' if len(t)<400 else 'on site in another place' if away else 'remote, but tied to another country' if tied else 'only for residents of another country' if NEVER.search(t) or r['place']=='Remote' and NOWAY.search(t) else 'needs 3+ years of experience' if SEN.search(t) else ''
        t2=re.sub(r'(?i)posted on (\d\d)/(\d\d)/(20\d\d)',r'Posted \3-\1-\2',t)  # Zoho: MM/DD/YYYY
        m=re.search(r'Posted:?\s*(20\d\d-\d\d-\d\d)',t2)  # the employer's date beats the date in the list
        if m:
            r['posted']=m[1]
            if (today-datetime.date.fromisoformat(m[1])).days>120:why=why or 'old posting from '+m[1]
        if not why:
            got+=1;pool.append((fit(r['title'],t,r['place']),r,t));continue
        s=freeslug(r['company'],r['title'],r['url'])
        os.makedirs(f'{O}/{s}',exist_ok=True)
        jw(f'{O}/{s}/job.json',{**r,'slug':s,'taken':str(today),'state':'later','why':why})
        open(f'{O}/{s}/jd.txt','w',encoding='utf-8').write(t)
        print('  later:',r['company'],'|',r['title'][:60],'|',why)
    for (f,why),r,t in sorted(pool,key=lambda x:-x[0][0])[:n]:  # the rest stay in the list for next time
        s=freeslug(r['company'],r['title'],r['url'])
        os.makedirs(f'{O}/{s}',exist_ok=True)
        jw(f'{O}/{s}/job.json',{**r,'slug':s,'taken':str(today),'state':'new','why':'','fit':f,'fit_why':why})
        open(f'{O}/{s}/jd.txt','w',encoding='utf-8').write(t);print(f,s,'|',r['place'],'|',r['title'][:70],'|',' '.join(why))

def add(url,co,ti,place):
    boards={}
    for l in open('data/austria-boards.ndjson',encoding='utf-8'):
        x=json.loads(l);boards[x['url']]=x.get('text') or ''
    t=jd_text(url,boards) or '';s=freeslug(co,ti,url);os.makedirs(f'{O}/{s}',exist_ok=True)
    jw(f'{O}/{s}/job.json',dict(place=place,level='junior/intern',field='',company=co,title=ti,location=place,posted='',url=url,slug=s,taken=str(datetime.date.today()),state='new',why=''))
    open(f'{O}/{s}/jd.txt','w',encoding='utf-8').write(t);print(s,len(t),'characters')

def build(s):
    bank=jl(f'{A}/cv-bank.json');pl=jl(f'{O}/{s}/cv-plan.json');d=jl(f'{A}/cv-base.json');er=[]
    if not pl:return print('cv-plan.json is missing or not valid')
    ds=jl(f'{O}/{s}/dossier.json') or {}
    if ds.get('still_open')=='no' or ds.get('location_ok')=='not_possible':return print(s,'skipped: closed or impossible by location')
    for i,c in enumerate(C['jobs']):
        ids=pl.get(c,[])
        if not ids or any(x not in bank[c] for x in ids) or len(set(ids))!=len(ids):er.append(f'{c}: wrong bullet ids {ids}')
    fl=[x for _,g in pl['skills'] for x in g];bad=[x for x in fl if x not in bank['allowed_skills']]
    if bad:er.append(f'skills not in the bank: {bad}')
    LANG=set(C['languages'])  # the template prints languages itself
    pl['skills']=[[a,[x for x in g if x not in LANG]] for a,g in pl['skills']];pl['skills']=[x for x in pl['skills'] if x[1]]
    fl=[x for x in fl if x not in LANG]
    for m in C['always_skills']:
        if m not in fl:er.append('required skill missing: '+m)
    if len(fl)>10:er.append('too many skills')
    if er:return print('ERROR',er)
    d['skills']=[{'category':a,'items':', '.join(g)} for a,g in pl['skills']]
    # Achievements are never dropped: the plan sets the order, every bullet is printed
    P=bank['projects'];job=jl(f'{O}/{s}/job.json') or {}
    fin='finance' if re.search(r'risk|risik|credit|kredit|bank|finan|bilanz|collection|zahlung|macro|versicher|insurance',job.get('title','')+job.get('company',''),re.I) else 'other'
    for i,c in enumerate(C['jobs']):
        ids=pl[c]+[x for x in bank[c] if x not in pl[c]]
        d['experience'][i]['bullets']=[bank[c][x] for x in ids]
    pr=list(C['project_order'][fin])
    b=f'{O}/{s}/cv'
    while True:
        d['projects']=[{'name':P[x][0],'description':P[x][1]} for x in pr]
        jw(b+'.json',d);sh('node','build-cv-html.mjs',b+'.json',b+'.html',C['template'])
        h=rd(b+'.html').replace('[[LANGUAGES]]',html.escape(', '.join(C['languages'])));open(b+'.html','w',encoding='utf-8').write(re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',h))
        r=sh('node','generate-pdf.mjs',b+'.html',CV(s),'--format=a4','--max-pages=1','--strict-pages');o=r.stdout+r.stderr
        ok='✅' in o and r.returncode==0
        if ok or not pr:break
        pr=pr[:-1]  # does not fit on one page: drop only the last extra project
    print(s,('OK, projects '+str(len(pr))) if ok else 'ERROR '+o[-400:])

# CV without a writer: order and skills follow the words of the posting, the texts stay from the bank
def quick(f):
    Q=C.get('quick') or sys.exit('add "quick" to data/agents/candidate.json first, see example/candidate.json')
    for x in jl(f) or sys.exit(f+' is missing or not valid JSON'):
        s=freeslug(x['company'],x['title'],x['url']);os.makedirs(f'{O}/{s}',exist_ok=True);t=x['title']+' '+x['jd'];sc,why=fit(x['title'],x['jd'],x['place'])
        order=next(o for rx,o in Q['order'] if re.search(rx,x['title'],re.I))
        w=lambda k:k in C['always_skills'] or bool(re.search(Q['words'].get(k,r'\b'+re.escape(k)+r'\b'),t,re.I))
        sk=[[a,sorted(g,key=lambda k:not w(k))[:m]] for a,g,m in Q['skills']]
        jw(f'{O}/{s}/cv-plan.json',{**order,'skills':sk,'why':'ordered by script'})
        if not jl(f'{O}/{s}/job.json'):jw(f'{O}/{s}/job.json',{**{k:v for k,v in x.items() if k!='jd'},'slug':s,'taken':str(datetime.date.today()),'state':'new','why':'','fit':sc,'fit_why':why})
        open(f'{O}/{s}/jd.txt','w',encoding='utf-8').write(x['jd']);build(s)

BAN='passionate|excited|thrilled|leverag|dynamic|innovative|cutting.edge|perfect fit|great fit|resonat|aligns? (perfectly|closely|well)|fast.paced|proven track record|unique opportunity|deeply|truly|i am writing to|i have always|since childhood|admire|delve|tapestry|pivotal|testament|spearhead|synerg|robust|seamless|look forward to hearing|esteemed|keen interest|hiermit bewerbe|hochmotiviert|teamfähig|spannende herausforderung|einladung freuen|leidenschaft|mit großem interesse|not just|not only|landscape|game.chang'
NEG=r"no (prior |previous |real )?experience|not (yet )?(worked|used|built|written)|haven't|have not|noch (nicht|nie|keine)|keine erfahrung|habe ich nicht|i lack|i am not there yet"
TABOO=r'\bvisa\b|citizen|residence permit|work permit|\bstudent permit|years old|jahre alt|aufenthalt|staatsb'
def words(t):return re.findall(r"[\w']+",t.lower())
def grams(t,n):
    w=words(t);return {' '.join(w[i:i+n]) for i in range(len(w)-n+1)}
def check(s,quiet=False):
    p=f'{O}/{s}/';er=[];wa=[];j=jl(p+'job.json')
    if not os.path.exists(p+'letter.txt'):er.append('letter.txt is missing');t=''
    else:t=rd(p+'letter.txt')
    ds=jl(p+'dossier.json');
    if not ds:er.append('dossier.json is missing or not valid')
    if t:
        paras=[x for x in re.split(r'\n\s*\n',t.strip()) if x.strip()];body=' '.join(paras[1:-1]);n=len(words(body))
        if not 110<=n<=260:er.append(f'{n} words, 110-200 wanted')
        for m in re.finditer(BAN,t,re.I):er.append(f'cliche: "{m[0]}"')
        for m in re.finditer(TABOO,t,re.I):er.append(f'forbidden topic: "{m[0]}"')
        if '—' in t or ' – ' in t:er.append('long dash')
        de=lambda x:len(re.findall(r'(?i)\b(und|der|die|das|mit|für|wir|sie|eine?|zu|von)\b',x))/max(1,len(words(x)))
        jg,lg=de(rd(p+'jd.txt'))>.09,de(t)>.09
        if jg!=lg:er.append('letter language differs from the posting: write in '+('German' if jg else 'English'))
        if lg and C['german_level'] not in t:er.append('no honest German level in a German letter: '+C['german_level'])
        for m in re.finditer(NEG,t,re.I):er.append(f'weakness in the letter: "{m[0]}"')
        if paras[-2].strip().endswith('?'):er.append('the letter ends with a question')
        if re.search(r'^\s*[-•*] ',t,re.M):er.append('a list instead of text')
        c=re.sub(r'(?i)\b(gmbh|ag|se|inc|ltd|llc|group|austria)\b','',j['company']).split()
        if c and c[0].lower() not in t.lower() and not(ds and ds.get('company','~').split()[0].lower() in t.lower()):er.append('company name is missing')
        if not t.strip().endswith(C['name']):er.append('signature is missing')
        for q in paras:
            if C['paid_work'] and re.search(r'kursprojekt|course project|eigene[sn]? projekt|project of mine|my own project',q,re.I) and re.search(C['paid_work'],q,re.I):er.append('the letter calls paid work a project')
        src=rd('cv.md')+rd('article-digest.md')+json.dumps(ds or {},ensure_ascii=False)+rd(p+'jd.txt')+j['title']
        D=lambda x:re.sub(r'\D','',x);S={D(m) for m in re.findall(r'\d(?:[\d.,\u00a0 ]*\d)?',src)}|{D(m) for m in re.findall(r'\d[\d.,]*',src)}
        for m in set(re.findall(r'\d[\d.,]*',t)):
            if D(m) not in S:er.append(f'number without a source: {m}')
        cv=' '.join(x for c in C['jobs'] for x in jl(f'{A}/cv-bank.json')[c].values())
        ov=grams(t,6)&grams(cv.replace('**',''),6)
        if ov:wa.append('repeats the CV: '+sorted(ov)[0])
        jo=grams(t,8)&grams(rd(p+'jd.txt'),8)
        if jo:er.append('copied from the posting: '+sorted(jo)[0])
        for o in slugs():
            if o!=s and os.path.exists(f'{O}/{o}/letter.txt'):
                nolang=lambda x:' '.join(z for z in re.split(r'(?<=[.!?])\s+',x) if C['german_level'] not in z)  # the language line may repeat
                sm=grams(nolang(body),6)&grams(nolang(rd(f'{O}/{o}/letter.txt')),6)
                if len(sm)>=4 and o.split('-')[0]==s.split('-')[0]:er.append(f'close to letter {o}: "{sorted(sm)[0]}" and {len(sm)-1} more')
                elif sm:wa.append(f'shares a phrase with {o}: "{sorted(sm)[0]}"')
        r=sh('node','data/forms/letter-pdf.mjs',p+'letter.txt',LT(s))
        if r.returncode:er.append('letter PDF was not built')
    if not os.path.exists(CV(s)):er.append('CV PDF is missing')
    elif os.path.exists(p+'cv.html'):
        r=sh('node','verify-cv-facts.mjs',p+'cv.html');
        if r.returncode:er.append('CV facts: '+(r.stdout+r.stderr)[-200:])
    jw(p+'check.json',{'ok':not er,'errors':er,'warnings':wa,'at':str(datetime.datetime.now())[:16]})
    if not quiet:print(s,'OK' if not er else 'ERRORS',*er,*['(!) '+x for x in wa],sep='\n  ')
    return not er

def state(s):
    p=f'{O}/{s}/';j=jl(p+'job.json');d=jl(p+'dossier.json');r=jl(p+'review.json');c=jl(p+'check.json')
    if j['state'] in('later','sent','approved'):return j['state']
    if d and (d.get('still_open')=='no' or d.get('location_ok')=='not_possible'):return 'closed' if d.get('still_open')=='no' else 'impossible'
    if j.get('needs'):return 'needs_you'
    if r and r['verdict']=='drop':return 'dropped'
    lm=os.path.getmtime(p+'letter.txt') if os.path.exists(p+'letter.txt') else 0
    if r and c and c['ok'] and r['verdict']=='pass' and os.path.getmtime(p+'review.json')>=lm:return 'ready'
    if r and os.path.getmtime(p+'review.json')>=lm:return 'rework'
    if lm:return 'to_review' if c and c['ok'] else 'to_check'
    if d:return 'to_write'
    return 'new'
def status():
    import collections
    c=collections.defaultdict(list)
    for s in slugs():c[state(s)].append(s)
    for k,v in c.items():print(f'{k}: {len(v)}',*(v if k!='later' else []),sep='\n   ')
def pack():
    L=['# Waiting for your approval','']+(rd(A+'/open-questions.md').splitlines()+[''] if os.path.exists(A+'/open-questions.md') else [])
    n={'ready':0,'needs_you':0}
    for st,h in (('ready','## Ready to fill in after your yes'),('needs_you','## Written, but needs your answer')):
        L+=[h,'']
        for s in slugs():
            if state(s)!=st:continue
            n[st]+=1;j=jl(f'{O}/{s}/job.json');d=jl(f'{O}/{s}/dossier.json');r=jl(f'{O}/{s}/review.json') or {'scores':{}}
            u=d.get('employer_url') or j['url'];u=j['url'] if u.count('/')<4 else u
            L+=[f"### {j['company']}: {j['title']}",f"- Place: {j['place']}",f"- Posting: {u}",f"- CV: {CV(s)}",f"- Letter: {LT(s)}",
                f"- Reviewer score: {sum(r['scores'].values())/max(1,len(r['scores'])):.1f} of 5"]+([f"- **Needed from you:** {j['needs']}"] if j.get('needs') else [])+[f'- The form asks: {x}' for x in d.get('asks_directly',[])[:4]]+['']
    open('data/batch-ready.md','w',encoding='utf-8').write('\n'.join(L));print(n,'-> data/batch-ready.md')
if __name__=='__main__':
    if os.name=='nt' and not sys.flags.utf8_mode:  # Windows reads and prints in an old encoding by default, node writes UTF-8
        os.environ['PYTHONUTF8']='1';sys.exit(subprocess.call([sys.executable,*sys.argv]))
    a=sys.argv[1:] or ['help']
    if a[0]=='scan':scan()
    elif a[0]=='next':nxt(int(a[1]))
    elif a[0]=='fit':
        for f,s,w in sorted(((*fit(j['title'],rd(f'{O}/{s}/jd.txt'),j['place'])[:1],s,fit(j['title'],rd(f'{O}/{s}/jd.txt'),j['place'])[1]) for s in (a[1:] or slugs()) for j in [jl(f'{O}/{s}/job.json')]),reverse=True):print(f,s,*w)
    elif a[0]=='add':add(*a[1:5])
    elif a[0]=='quick':quick(a[1])
    elif a[0]=='build':[build(s) for s in a[1:]]
    elif a[0]=='check':sys.exit(0 if all([check(s) for s in a[1:]]) else 1)
    elif a[0]=='status':status()
    elif a[0]=='pack':pack()
    else:print(__doc__)
