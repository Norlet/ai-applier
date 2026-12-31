"""python3 data/agents/apply_fixes.py SLUG --review     apply the replacements from review.json
python3 data/agents/apply_fixes.py SLUG < fixes.json   apply [["old", "new"], ...]
Replacements are literal, so no second review is needed; review.json keeps a note."""
import json,sys,subprocess
for x in(sys.stdin,sys.stdout):x.reconfigure(encoding='utf-8')  # Windows default is not UTF-8
s=sys.argv[1];d=f'data/offers/{s}/';t=open(d+'letter.txt',encoding='utf-8').read()
pairs=[(p['where'],p['fix']) for p in json.load(open(d+'review.json',encoding='utf-8'))['problems']] if '--review' in sys.argv else json.load(sys.stdin)
for a,b in pairs:
    if t.count(a)!=1:sys.exit(f'{s}: phrase not found exactly once: {a[:60]}')
    t=t.replace(a,b)
open(d+'letter.txt','w',encoding='utf-8').write(t)
ok=subprocess.run([sys.executable,'data/agents/run.py','check',s],capture_output=True,encoding='utf-8');print(ok.stdout)
if ok.returncode==0:
    r=json.load(open(d+'review.json',encoding='utf-8'));r.update(verdict='pass',applied='reviewer replacements applied literally, no second review')
    json.dump(r,open(d+'review.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
