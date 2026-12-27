from analysis_audit import *
from collections import Counter
import hashlib
def read(path):return list(csv.DictReader(open(path,encoding='utf8')))
def lines(f):return list(map(json.loads,open(f,encoding='utf8')))
pages=json.load(open('splits/page_splits.json'))
f=Path('splits/test_ids.txt').read_text(encoding='utf8')
assert set(f.split('[TEST_QUERY_IDS]')[1].split('[TEST_SOURCE_PAGES]')[0].split())==set(qs)
assert set(f.split('[TEST_SOURCE_PAGES]')[1].split())=={x for x in pages if pages[x]=='test'}
for path in ['corpus/manifest.json','benchmark/queries.jsonl']:assert hashlib.sha256(Path(path).read_bytes()).hexdigest() in f
for l in Path('corpus/rfc_hashes.sha256').read_text().splitlines():
 h,n=l.split();assert hashlib.sha256(Path('data/rfc',n).read_bytes()).hexdigest()==h.lower()
ps={j['passage_id']:j for file in Path('corpus').glob('*.jsonl') for j in lines(file)}
assert len(ps)==4467
queries=lines('benchmark/queries.jsonl')
assert len(set(j['query_id'] for j in queries))==len(queries)==928
for j in queries:
 assert ps[j['relevant_passage_id']]['source_page']==j['source_page']
 assert pages[j['corpus']+'::'+j['source_page']]==j['split']
assert not {j['query'] for j in qs.values()} & {j['query'] for j in queries if j['split']!='test'}
hw={j['query_id']:j for j in lines('benchmark/handwritten_partial_test.jsonl')}
stress=lines('benchmark/stress_test.jsonl')
assert Counter(Counter(j['base_query_id'] for j in stress).values())=={6:20}
assert all(j['relevant_passage_id']==hw[j['base_query_id']]['relevant_passage_id'] for j in stress)
print('PASS split membership, target pages, overlap, stress IDs, manifest, queries and RFC hashes')
for z in read(w/'c9_missing_control.csv'):
 data=read(w/(z['slice']+'.csv'));s=z['system']
 ranks=np.array([rank(x[''],s) for x in data])
 scores=np.where(ranks<=10,1/np.log2(1+ranks),0)
 assert np.allclose(scores,[float(x[s]) for x in data])
 for key,val in zip(['nDCG@10','MRR@10','Recall@10','Precision@5'],[scores.mean(),np.where(ranks<=10,1/ranks,0).mean(),(ranks<=10).mean(),(ranks<=5).mean()/5]):
  assert abs(float(z[key])-val)<.00005001,(z,key,val)
print('PASS 40 system/slice combinations x four metrics from retained rankings')
for z in read(w/'c9_bootstrap_cis.csv'):
 a,b=z['comparison'].split(' vs ')
 data=read(w/(z['slice']+'.csv'))
 delta=np.array([float(x[a])-float(x[b]) for x in data])
 gen=np.random.default_rng(42)
 v=gen.choice(delta,(10000,len(data))).mean(axis=1)
 lo,hi=np.quantile(v,[.025,.975])
 pv=(1+sum(abs((gen.choice([-1.,1.],(10000,len(data)))*delta).mean(1))>=abs(delta.mean())-1e-12))/10001
 assert np.allclose([lo,hi,delta.mean(),pv],[float(z[k]) for k in ['ci_low','ci_high','diff','p_uncorrected']],atol=.00005001)
print('PASS 10 matched contrasts and intervals')
a=sorted(read('audit/results/week4/step7_holm_bonferroni.csv'),key=lambda z:float(z['p_uncorrected']))
prev=0
for i,z in enumerate(a):
 pval=round(float(z['p_uncorrected'])*10001)/10001
 prev=max(prev,min(1,pval*(8-i)))
 assert abs(prev-float(z['p_holm']))<.000005
print('PASS Holm step-down adjustment')
for path in Path('audit/results').glob('week[234]/*.csv'):
 old=Path(*path.parts[1:])
 if old.exists():
  a,b=read(old),read(path)
  print(path.name,len(b),'rows',sum(x!=y for x,y in zip(a,b)),'changed')
for path in Path('audit/results/cache').glob('*.npy'):
 a=np.load(path);print(path.name,a.shape,hashlib.sha256(path.read_bytes()).hexdigest())
 assert a.shape==(4467,384) and np.allclose(np.linalg.norm(a,axis=1),1,atol=.00001)
