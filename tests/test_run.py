"""Offline self-check, no career-ops needed: python3 tests/test_run.py"""
import os,re,shutil,subprocess,sys,tempfile,contextlib,io
here=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tmp=tempfile.mkdtemp();os.makedirs(tmp+'/data/agents');os.makedirs(tmp+'/data/offers')
for f in ('candidate.json','cv-bank.json','cv-base.json'):shutil.copy(f'{here}/example/{f}',tmp+'/data/agents/')
os.chdir(tmp);sys.path.insert(0,here+'/agents');sys.argv=['run.py','help'];sys.dont_write_bytecode=True
import run
f=lambda *a:run.fit(*a)[0]
best=f('Working Student Risk Data','Python, SQL, Power BI, machine learning, bank','Vienna')
assert best>f('Junior Java Developer','Java and Spring in a bank','Vienna')
assert best>f('Working Student Risk Data','Python, SQL, Power BI, machine learning, bank. Fluent German required','Vienna')
assert f('Data Intern','Python and Java','Vienna')>f('Java Intern','Python and Java','Vienna')
assert f('Data Intern','Python','Vienna')>f('Data Intern','Python SQL','Europe')
assert '-main language not in CV' not in run.fit('Web Intern','JavaScript')[1]
assert re.search(run.NEG,'I have not worked with X',re.I) and not re.search(run.NEG,'I have worked with X',re.I)
assert run.key('Foo GmbH','Data Analyst (m/w/d)')==run.key('foo','data analyst')
assert "-Master's level" in run.fit('Data Intern','You are a final-year Master student')[1]
assert "-Master's level" not in run.fit('Data Intern',"You are pursuing a bachelor's or master's degree")[1]
for t in ("pursuing a master's or bachelor's degree",'enrolled at a university, interest in master data'):assert "-Master's level" not in run.fit('Data Intern',t)[1],t
early=lambda place:'-starts too early to move' in run.fit('Data Intern','Starting in March 2027',place)[1]
assert early('Europe') and not early('Vienna')
# a letter with a weakness, a cliche and an invented number must fail
p='data/offers/foo-data/';os.makedirs(p);run.jw(p+'job.json',{'url':'u','company':'Foo','title':'Data Intern','state':'new'});run.jw(p+'dossier.json',{'company':'Foo'})
assert run.freeslug('foo','data','other-url')=='foo-data-2' and run.freeslug('foo','data','u')=='foo-data'
open('cv.md','w').close();open('article-digest.md','w').close();open(p+'jd.txt','w').write('Foo needs a data intern with Python.')
open(p+'letter.txt','w').write('Dear team,\n\nI am passionate about Foo and saved 999 hours. I have no experience with SQL.\n\nKind regards,\nAlex Example\n')
run.sh=lambda *a,**k:type('R',(),{'returncode':0,'stdout':'','stderr':''})()
with contextlib.redirect_stdout(io.StringIO()):assert not run.check('foo-data')
e=' '.join(run.jl(p+'check.json')['errors'])
for w in ('cliche','weakness','number without a source: 999','words'):assert w in e,(w,e)
# next: similar titles get two folders, impossible jobs are set aside, "clearance" alone is fine
pad=' Python and SQL.'*40
T={'a':pad,'b':pad,'c':'indefinite right to work in the Netherlands.'+pad,'d':'No active security clearance is needed.'+pad}
cols='place,level,field,company,title,location,posted,url\n'
open('data/austria-boards.ndjson','w').close();open('data/shortlist-europe-and-other.csv','w').write(cols)
open('data/shortlist.csv','w').write(cols+''.join(f'Europe,junior/intern,Finance,{c},{t},Europe,,{u}\n' for c,t,u in (('Bank','Intern in the Finance Team Balance','a'),('Bank','Intern in the Finance Team Planning','b'),('Quant','Data Intern','c'),('Trade','Data Intern','d'))))
run.jd_text=lambda u,b:T[u]
run.C['only_places']=None
with contextlib.redirect_stdout(io.StringIO()):run.nxt(5)
J={j['url']:j['state'] for j in (run.jl(f'data/offers/{s}/job.json') for s in run.slugs())}
assert {u:J.get(u) for u in T}=={'a':'new','b':'new','c':'later','d':'new'},J
# only_places: abroad only when fully remote; remote tied to a country and skipped employers stay out; no limit per company
run.C.update(only_places=['Vienna','Remote'],skip_companies='badco')
N={**{f'v{i}':('Vienna','Many',f'Data Intern {i}',pad) for i in range(5)},'r':('Europe','Resend','Data Engineer','This role is fully remote.'+pad),'o':('Europe','Office','Data Intern','20 work from anywhere days.'+pad),'x/junior-romania':('Remote','Four','Junior Analyst',pad),'p':('Remote','BadCo Card','Data Intern',pad)}
open('data/shortlist.csv','w').write(cols+''.join(f'{p},junior/intern,Data/IT,{c},{t},,,{u}\n' for u,(p,c,t,_) in N.items()))
run.jd_text=lambda u,b:N[u][3]
with contextlib.redirect_stdout(io.StringIO()):run.nxt(9)
J={j['url']:j for j in (run.jl(f'data/offers/{s}/job.json') for s in run.slugs())}
assert all(J[f'v{i}']['state']=='new' for i in range(5)) and (J['r']['state'],J['r']['place'])==('new','Remote'),J
assert J['o']['state']==J['x/junior-romania']['state']=='later' and 'p' not in J,J
# quick: skills named in the posting come first, all bullet ids are real
run.build=lambda s:None;run.jw('q.json',[{'url':'q','company':'Q','title':'Credit Intern','place':'Vienna','jd':'Git and dashboards'}]);run.quick('q.json')
P=run.jl('data/offers/Q-Credit-Intern/cv-plan.json');bank=run.jl('data/agents/cv-bank.json')
assert P['acme'][0]=='fraud' and P['skills'][1][1][:2]==['Power BI','Git'] and all(set(P[c])<=set(bank[c]) for c in run.C['jobs']),P
# rank.py: one Workday job on two career sites is one row, two jobs numbered R-2026-... stay two
W='https://x.wd5.myworkdayjobs.com/'
open('data/pipeline.md','w').write(''.join(f'- [ ] {W}{u} | {c} | {t} | Vienna\n' for u,c,t in (('in/job/A_333379','xint','Data Intern'),('out/job/A_333379-1','X Global','Data Intern'),('s/job/B_R-2026-49363','X','Risk Intern'),('s/job/C_R-2026-49972','X','Audit Intern'))))
subprocess.run([sys.executable,here+'/sources/rank.py'],check=True,capture_output=True)
assert len(open('data/shortlist.csv').readlines())==4
os.chdir(here);shutil.rmtree(tmp);print('OK')
# rank.py: country codes must not match ordinary words
src=open(here+'/sources/rank.py').read();ns={'re':re,'I':re.I}
for l in src.split('\n'):
    if re.match(r'(W|OUT|WW|R)=re',l):exec(l,ns)
assert not ns['OUT'].search('Remote (Germany) Working Student in Data') and ns['OUT'].search('Pune, IN') and ns['OUT'].search('Remote FL')
assert not ns['A'].search('Work at Home NY') and ns['A'].search('Wels, AT')
print('rank OK')
