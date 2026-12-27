import csv,json,numpy as np
from pathlib import Path
w=Path('audit/results/week5')
qs={x['query_id']:x for x in map(json.loads,open('benchmark/queries.jsonl',encoding='utf8')) if x['split']=='test'}
r=json.loads((w/'rankings.json').read_text())
pair='RRF_E2-dual_E3_k20'
full='E6_E2-dual_I2_k20'
def rank(q,s):
 a=list(r[s][q]); t=qs[q]['relevant_passage_id']
 return a.index(t)+1 if t in a else 101
if __name__=='__main__':
 for name in ['IDQ_pooled','Q-partial','Q-paraphrase','Q-control','Q-exact']:
  rows=list(csv.DictReader(open(w/(name+'.csv'))))
  for x,y in [(full,pair),(full,'E2-dual'),('positive_E6','positive_pair')]:
   groups={}
   for row in rows:
    q=qs[row['']];groups.setdefault((q['corpus'],q['source_page']),[]).append(float(row[x])-float(row[y]))
   v=np.array([[sum(d),len(d)] for d in groups.values()])
   a,b=v[np.random.default_rng(42).integers(len(v),size=(10000,len(v)))].sum(1).T
   print(name,x,y,len(v),round(v[:,0].sum()/len(rows),4),np.percentile(a/b,[2.5,97.5]).round(4))
   if y==pair:
    for c in ['python','fastapi','rfc']:
     z=[u for k,d in groups.items() if k[0]==c for u in d];print(c,len(z),round(np.mean(z),4))
 for q,j in qs.items():
  if j['query_type']=='Q-partial' and len(j['query'])<42 and rank(q,full)!=rank(q,pair):print(q,j['query'],[rank(q,s) for s in ['E2-dual',pair,full]])
