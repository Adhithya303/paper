from analysis_audit import *
import fitz,collections
r['I2']=json.loads((w/'standalone_ranks.json').read_text())
for label,types in [('partial',['Q-partial']),('paraphrase',['Q-paraphrase']),('exact and partial',['Q-exact','Q-partial'])]:
 ids=[k for k,v in qs.items() if v['query_type'] in types]
 def nd(k,s):
  a=rank(k,s)
  return 1/np.log2(1+a) if a<=10 else 0
 print(label,len(ids))
 for s in [pair,full,'I2']:
  print(s,np.mean([nd(k,s) for k in ids]),collections.Counter((rank(k,s)<=10,rank(k,full)<=10) for k in ids))
 print('empty I2',sum(not r['I2'][k] for k in ids))
for p in list(fitz.open('../AIDS_COnference_2027.pdf'))[2:]:
 rects=[x['rect'] for x in p.get_drawings() if x['fill']==(0.3203125,0.77734375,0.85546875)]
 words=[x[4] for x in p.get_text('words') if any(b.contains(fitz.Rect(x[:4]).tl+(fitz.Rect(x[:4]).br-fitz.Rect(x[:4]).tl)*.5) for b in rects)]
 print(p.number+1,len(words),' '.join(words[:9]))
