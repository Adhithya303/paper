from analysis_audit import *
from audit.experiments.run_c9_control import IdentifierIndex,STOP_PRIMARY,load_all_passages,ROOT,paired_stats
cfg=json.loads((ROOT/'frozen_config.json').read_text())['config']
idx=IdentifierIndex(load_all_passages(ROOT),**cfg['identifier_channel']['I2'])
r['I2']={k:idx.retrieve_one(q['query'],STOP_PRIMARY,top_k=cfg['top_k']) for k,q in qs.items()}
(w/'standalone_ranks.json').write_text(json.dumps(r['I2']))
summary=[]
for sl in ['Q-partial','IDQ_pooled','Q-exact','Q-paraphrase','Q-control']:
 rows=list(csv.DictReader(open(w/(sl+'.csv'))))
 ids=[z[''] for z in rows]
 a=np.array([1/np.log2(1+rank(k,'I2')) if rank(k,'I2')<=10 else 0 for k in ids])
 b=np.array([float(z[full]) for z in rows])
 for s,v in [('E5_I2',a),(full,b)]:
  row=next(z for z in csv.DictReader(open('audit/results/week3/test_metrics.csv')) if z['slice']==sl and z['system']==s)
  assert abs(v.mean()-float(row['nDCG@10']))<.000051
 pages={}
 for k,d in zip(ids,a-b):pages.setdefault((qs[k]['corpus'],qs[k]['source_page']),[]).append(d)
 mat=np.array([[sum(g),len(g)] for g in pages.values()])
 x,y=mat[np.random.default_rng(42).integers(len(mat),size=(10000,len(mat)))].sum(1).T
 lo,hi=np.percentile(x/y,[2.5,97.5])
 summary.append(dict(slice=sl,**paired_stats(a,b),pages=len(mat),page_lo=round(lo,4),page_hi=round(hi,4),wins=int(sum(a>b)),ties=int(sum(a==b)),losses=int(sum(a<b))))
print(summary)
(w/'standalone.json').write_text(json.dumps(summary,indent=2))
