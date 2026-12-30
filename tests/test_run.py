"""Offline self-check, no career-ops needed: python3 tests/test_run.py"""
import os,re,shutil,sys,tempfile,contextlib,io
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
shutil.rmtree(tmp);print('OK')
# rank.py: country codes must not match ordinary words
src=open(here+'/sources/rank.py').read();ns={'re':re,'I':re.I}
for l in src.split('\n'):
    if re.match(r'(W|OUT|WW|R)=re',l):exec(l,ns)
assert not ns['OUT'].search('Remote (Germany) Working Student in Data') and ns['OUT'].search('Pune, IN') and ns['OUT'].search('Remote FL')
assert not ns['A'].search('Work at Home NY') and ns['A'].search('Wels, AT')
print('rank OK')
