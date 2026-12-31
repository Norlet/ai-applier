"""output/applications.xlsx: every posting with its status, plus a Tiers sheet. Needs: pip install openpyxl
data/agents/tiers.json (optional): {"1":["Big Bank"],"2":["Known Startup"]}, matched by the start of the name; the rest is tier 3."""
import glob,json,os
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill
def rows():
    L={'sent':'Sent','rejected':'Rejected','later':'Skipped','skipped':'Skipped'}
    for f in sorted(glob.glob('data/offers/*/job.json')):
        j=json.load(open(f,encoding='utf-8'));s=L.get(j.get('state')) or ('Needs you' if j.get('needs') else 'To send')
        yield [s,j['company'],j['title'],j.get('place') or '',j.get('sent') or '',str(j.get('needs') or j.get('why') or ''),j['url']]
def tier(c,T):return next((k for k in('1','2') if any(c.lower().startswith(x.lower()) for x in T.get(k,[]))),'3')
def main():
    p='data/agents/tiers.json';T=json.load(open(p,encoding='utf-8')) if os.path.exists(p) else {}
    R=list(rows());w=Workbook();s=w.active;s.title='Applications';s.append(['Status','Company','Job','Place','Sent on','Note','Link'])
    for r in R:
        s.append(r)
        for c in s[s.max_row]:c.data_type='s' if c.data_type=='f' else c.data_type  # text from a posting is never a formula
    v=w.create_sheet('Tiers');v.append(['Tier','Company','Sent','Rejected','Waiting']);n=lambda c,*x:sum(r[1]==c and r[0] in x for r in R)
    for c in sorted({r[1] for r in R if r[0]!='Skipped'},key=lambda c:(tier(c,T),c.lower())):v.append([int(tier(c,T)),c,n(c,'Sent','Rejected'),n(c,'Rejected'),n(c,'To send','Needs you')])
    for x,W in((s,(12,28,50,14,12,40,60)),(v,(7,36,8,10,10))):
        x.freeze_panes='A2';x.auto_filter.ref=x.dimensions
        for c,k in zip(x[1],W):c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='1F3864');x.column_dimensions[c.column_letter].width=k
    w.save('output/applications.xlsx');print(len(R),'postings -> output/applications.xlsx')
if __name__=='__main__':main()
