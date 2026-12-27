from analysis_audit import *
import collections
r['I2']=json.loads((w/'standalone_ranks.json').read_text())
for typ in ['Q-partial','Q-paraphrase','Q-exact','Q-control']:
 ids=[k for k,v in qs.items() if v['query_type']==typ]
 for s in [pair,full,'I2']:
  print(typ,s,collections.Counter(min(11,rank(k,s)) for k in ids))
 print(collections.Counter(np.sign(min(11,rank(k,pair))-min(11,rank(k,full))) for k in ids))
 if typ=='Q-paraphrase':
  for k in ids:
   if rank(k,pair)<rank(k,full)<=10:print(qs[k]['query'],rank(k,pair),rank(k,full))
