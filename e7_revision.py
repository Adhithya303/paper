from docx import Document
from copy import deepcopy
import csv
v={z['slice']:format(float(z['nDCG@10']),'.4f') for z in csv.DictReader(open('audit/results/week3/test_metrics.csv')) if z['system']=='E7_E1_w0.4_0.3_0.3'}
for name in ['Anonymous','Camera_Ready']:
 d=Document(name+'_Updated.docx')
 t=next(t for t in d.tables if [c.text for c in t.rows[0].cells]==['System','IDQ','Exact','Partial','Para.','Control'])
 t._tbl.append(deepcopy(t.rows[-1]._tr))
 for c in t.rows[-2].cells:c.paragraphs[0].paragraph_format.keep_with_next=True
 for c,x in zip(t.rows[-1].cells,['E7 weighted']+[v[k] for k in ['IDQ_pooled','Q-exact','Q-partial','Q-paraphrase','Q-control']]):c.paragraphs[0].runs[0].text=x
 def change(start,text):
  p,=[p for p in d.paragraphs if p.text.startswith(start)]
  p.runs[0].text=text
  for r in p.runs[1:]:r.text=''
 change('The standalone index was strongest','Weighted fusion (E7) had the highest observed partial-query nDCG@10 in Table IX (0.8367), followed by E5-I2 (0.8117) and E6 (0.7614). E6 scored higher than E7 on paraphrases (0.5989 versus 0.4809) and controls (0.6585 versus 0.6140). E5-I2 scored 0.0355 on paraphrases and missed every control target in the top ten.')
 change('Adding identifier matches to lexical','Adding identifier matches to lexical–dense fusion improved source-passage retrieval on generated partial queries at both fusion constants. Weighted fusion achieved the highest observed partial score (0.8367). The primary RRF system, E6, outscored both weighted fusion and the standalone index on paraphrases and controls. Independent developer queries are needed to assess how these trade-offs affect practical search.')
 d.save(name+'_Final.docx')

