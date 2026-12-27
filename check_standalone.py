from analysis_audit import *
r['I2']=json.loads((w/'standalone_ranks.json').read_text())
for z in json.loads((w/'standalone.json').read_text()):
 ids=[q for q,j in qs.items() if (j['query_type']!='Q-control' if z['slice']=='IDQ_pooled' else j['query_type']==z['slice'])]
 def scores(s):
  v=np.array([rank(q,s) for q in ids])
  return np.where(v<=10,1/np.log2(v+1),0)
 a,b=scores('I2'),scores(full)
 delta=a-b
 rng=np.random.default_rng(42)
 lo,hi=np.quantile(rng.choice(delta,(10000,len(ids))).mean(1),[.025,.975])
 pv=(1+np.sum(abs((rng.choice([-1.,1.],(10000,len(ids)))*delta).mean(1))>=abs(delta.mean())-1e-12))/10001
 assert np.allclose([a.mean(),b.mean(),delta.mean(),lo,hi],[z[k] for k in ['mean_a','mean_b','diff','ci_low','ci_high']],atol=.000051)
 assert abs(pv-z['p_uncorrected'])<.000001
 print(z['slice'],len(ids),sum(a>0),sum(b>0),round(delta.mean(),4),round(pv,6))
