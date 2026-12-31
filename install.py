"""python3 install.py [FOLDER], on Windows: python install.py [FOLDER]. Default folder: workspace next to this file.
Puts career-ops there and adds the agent network to it. Never overwrites your own files."""
import glob,os,shutil,subprocess,sys
SRC=os.path.dirname(os.path.abspath(__file__));W=os.path.abspath(os.path.expanduser(sys.argv[1])) if len(sys.argv)>1 else os.path.join(SRC,'workspace')
TAG=os.environ.get('CAREER_OPS_TAG','career-ops-v2.0.0')
def do(c,*a):
    if subprocess.run([shutil.which(c),*a]).returncode:sys.exit(f'Stopped: "{c} {" ".join(a)}" failed, see the message above')  # which() also finds npm.cmd on Windows
def copy(pattern,to,keep=False):
    for f in glob.glob(os.path.join(glob.escape(SRC),pattern)):
        d=os.path.join(to,os.path.basename(f))
        if not(keep and os.path.exists(d)):shutil.copyfile(f,d)
for c in('git','node','npm','npx'):
    if not shutil.which(c):sys.exit(f'Please install {"Node.js" if c!="git" else "Git"} first, then open a new terminal')
if not os.path.isdir(W):do('git','-c','advice.detachedHead=false','clone','--quiet','--depth','1','--branch',TAG,'https://github.com/career-ops-hq/career-ops.git',W)
os.chdir(W)
if not os.path.exists('generate-pdf.mjs'):sys.exit(f'{W} exists but is not an AI Applier folder. Choose another one')
do('npm','install','--silent');do('npx','playwright','install','chromium')
for d in('data/agents','data/offers','data/forms','data/templates','data/cache','output'):os.makedirs(d,exist_ok=True)
for p in('*.py','[1-5]-*.md','README.md','letter-guide.md'):copy('agents/'+p,'data/agents')
for p in('*.py','*.yml'):copy('sources/'+p,'data')
copy('forms/*.mjs','data/forms')
# yours after the first install: never replaced
copy('templates/*','data/templates',True);copy('example/c*.json','data/agents',True);copy('agents/lessons.md','data/agents',True)
m='modes/_custom.md';old=open(m,encoding='utf-8').read() if os.path.exists(m) else ''
if 'data/agents/README.md' not in old:
    with open(m,'a',encoding='utf-8') as f:f.write('\n## Agent network\n- "Run a round of N": read `data/agents/README.md` and follow it. Nothing is submitted without the candidate\'s approval.\n')
do(sys.executable,'data/agents/run.py','status')
print(f'Ready. Now open {W} in Claude Code or Codex and say: set up my profile')
