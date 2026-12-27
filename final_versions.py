from docx import Document
from docx.shared import Inches,Pt
from docx.text.paragraph import Paragraph
from copy import deepcopy
from pathlib import Path
import json,csv,zipfile,re
src='Identifier_Aware_Retrieval_Proposed_Methodology.docx'
stats=json.loads(Path('audit/results/week5/standalone.json').read_text())
metrics=list(csv.DictReader(open('audit/results/week3/test_metrics.csv')))
for blind in [False,True]:
 d=Document(src);p=d.paragraphs
 def put(i,t):
  p[i].runs[0].text=t
  for x in p[i].runs[1:]:x.text=''
 def add(i,t):
  return p[i].insert_paragraph_before(t,'Body Text')
 put(2,'Abstract—We test whether an identifier index improves source-passage retrieval when BM25 already preserves technical symbols. Across 4,467 passages, adding the index to lexical–dense fusion raised nDCG@10 from 0.5328 to 0.7614 on 90 generated partial queries. The index alone scored 0.8117, but the paired 95% interval for its advantage included zero. On 25 paraphrases, the index alone scored 0.0355, three-channel fusion scored 0.5989 and lexical–dense fusion scored 0.6936. The benchmark shares rules with the index and credits one target per query. These results show how the value of identifier matching varies with query wording.')
 put(8,'We make three empirical contributions to the evaluation of technical documentation search.')
 for n,t in enumerate(['We isolate the effect of adding identifier matches by holding the tokenizer, encoder, candidate depth and fusion constant fixed.','We compare the identifier index alone with two- and three-channel systems to distinguish performance on symbol fragments from coverage across query types.','We measure how the results change under query perturbations, incidental identifier matches and resampling by source page.'],1):
  j=add(9,str(n)+') '+t);j.paragraph_format.left_indent=Pt(13);j.paragraph_format.first_line_indent=Pt(-13)
 put(14,p[14].text+' Hill et al. [11] evaluate how accurately tools split identifiers into words. Here, the outcome is the rank of a source passage. A split that recovers meaningful words can still introduce unrelated matches when several symbols share those words.')
 put(30,p[30].text.replace('BAAI/bge-small-en-v1.5','BAAI/bge-small-en-v1.5 [12]'))
 add(31,'Sentence-BERT [13] illustrates the advantage of encoding passages independently of queries. We reuse the same passage vectors for the matched comparisons so that any difference in the fused ranking comes from the additional list.')
 put(67,'We ran retrieval on a CPU using Python 3.11, cached passage vectors and locally encoded queries. All matched systems used the same passages and queries.')
 put(76,p[76].text.replace('[11]','[14]').replace('[12]','[15]'))
 put(86,p[86].text.replace('[13]','[16]'))
 put(87,'We repeated the evaluation with all-MiniLM-L6-v2, which uses a distilled Transformer [17]. The matched and standalone comparisons were added after the eight-test family was defined. We report their intervals separately and label unadjusted tests as exploratory.')
 put(92,'Source-passage nDCG@10. IDQ pools exact (90), partial (90) and paraphrase (25) queries. Controls (30) are separate.')
 t=d.tables[9]
 t._tbl.append(deepcopy(t.rows[-1]._tr))
 for i in range(2):t._tbl.tblGrid.append(deepcopy(t._tbl.tblGrid[-1]))
 for tr in t._tbl.tr_lst:
  for i in range(2):tr.append(deepcopy(tr.tc_lst[-1]))
 t.autofit=False
 for i,width in enumerate([.83,.49,.49,.52,.5,.55]):
  t.columns[i].width=Inches(width)
  for c in t.columns[i].cells:c.width=Inches(width)
 rows=[['System','IDQ','Exact','Partial','Para.','Control']]
 for label,s in [('E1','E1'),('E2-dual','E2-dual'),('E3','E3'),('E4','E4'),('E5-I2','E5_I2'),('E6','E6_E2-dual_I2_k20')]:
  vals={z['slice']:z['nDCG@10'] for z in metrics if z['system']==s}
  rows.append([label]+[format(float(vals[k]),'.4f') for k in ['IDQ_pooled','Q-exact','Q-partial','Q-paraphrase','Q-control']])
 for i,row in enumerate(rows):
  for c,v in zip(t.rows[i].cells,row):
   j=c.paragraphs[0];j.clear();r=j.add_run(v);r.font.size=Pt(8);r.bold=i==0;j.paragraph_format.keep_with_next=i<6
 add(94,'E5-I2 runs the identifier channel alone. On generated partial queries it scored 0.8117, compared with 0.7914 for lexical–identifier fusion and 0.7614 for E6. E5-I2 outscored E6 on 26 queries, tied on 50 and scored lower on 14. Their mean paired difference was +0.0502 (95% interval [−0.0107, +0.1108], unadjusted p = 0.1118). Differences use unrounded scores.')
 add(94,'Resampling the 36 source pages gave an interval of [−0.0209, +0.1023]. Neither analysis establishes that E5-I2 is superior. E6 recovered 87 of the 90 targets in the top ten, compared with 85 for E5-I2. Thus the higher average discounted score for E5-I2 coexisted with slightly lower coverage.')
 put(127,'The standalone index was strongest on generated fragments by observed nDCG@10. Its performance depended on the presence of recognizable symbols. On paraphrases E5-I2 scored 0.0355, and on controls it never placed the target in the top ten. E6 scored 0.5989 and 0.6585, respectively.')
 add(128,'The pooled result depends on query composition. E6 exceeded E5-I2 by 0.0571 on IDQ (95% query interval [0.0116, 0.1028]). The 25 paraphrases accounted for much of that advantage. The benchmark proportions need not reflect traffic in a documentation search service.')
 put(129,'A prospective evaluation could collect queries from developers before showing them candidate passages. Independent assessors could then judge pooled results from all systems, including alternative passages that answer the same question. This design would separate the ability to recover the original passage from the ability to answer a developer’s question.')
 put(132,'The page bootstrap measures variation within this collection. It cannot estimate variation across new projects. The eight tests were grouped retrospectively. The available records do not establish that the analysis plan preceded access to the results.')
 put(136,'Adding identifier matches to lexical–dense fusion improved source-passage retrieval on generated partial queries at both fusion constants. The identifier index alone had the highest observed partial score, although its advantage over E6 remained uncertain. E6 covered a wider range of query types, while lexical–dense fusion retained the highest paraphrase score among these three systems. Independent developer queries are needed to evaluate these trade-offs in practice.')
 put(138,('The supplementary package contains the evaluation scripts, per-query rankings and paired analyses. The public repository link is withheld for anonymous review.' if blind else 'The original pipeline is available at https://github.com/Adhithya303/paper (commit 2443860). The supplementary package adds matched fusion runs, standalone rankings and page-level resampling.')+' Repeating retrieval requires the model weights and RFC source files. The retained rankings support statistical checks without re-encoding passages.')
 def ref(i,t):
  node=deepcopy(p[140]._p);p[i]._p.addprevious(node);Paragraph(node,p[i]._parent).text=t
 ref(150,'E. Hill et al., “An empirical study of identifier splitting techniques,” Empir. Softw. Eng., vol. 19, pp. 1754–1780, 2014, doi: 10.1007/s10664-013-9261-0.')
 ref(150,'Beijing Academy of Artificial Intelligence, “BGE small English v1.5,” model card. [Online]. Available: https://huggingface.co/BAAI/bge-small-en-v1.5')
 ref(150,'N. Reimers and I. Gurevych, “Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks,” in Proc. EMNLP-IJCNLP, 2019, doi: 10.18653/v1/D19-1410.')
 node=deepcopy(p[140]._p);p[152]._p.addnext(node);Paragraph(node,p[152]._parent).text='W. Wang et al., “MiniLM: Deep Self-Attention Distillation for Task-Agnostic Compression of Pre-Trained Transformers,” in Proc. NeurIPS, vol. 33, 2020.'
 if blind:
  t=d.tables[0]._tbl;t.getparent().remove(t)
  p[1].insert_paragraph_before('Anonymous submission','Author')
 for key in ['author','last_modified_by','comments','keywords','subject','identifier']:setattr(d.core_properties,key,'')
 d.core_properties.title=p[0].text
 name='Anonymous' if blind else 'Camera_Ready'
 from docx.enum.text import WD_BREAK
 j=p[139].insert_paragraph_before()
 j.paragraph_format.space_after=Pt(0)
 j.paragraph_format.line_spacing=Pt(1)
 j.add_run().add_break(WD_BREAK.COLUMN)
 d.save(name+'.docx')
 if blind:
  for n in zipfile.ZipFile(name+'.docx').namelist():
   raw=zipfile.ZipFile(name+'.docx').read(n)
   if n.endswith(('xml','rels')):print(n,re.findall(rb'(?i)adhithya|manimegalai|srijaa|harshini|coimbatore|psg institute|2443860|email address',raw)) if re.search(rb'(?i)adhithya|manimegalai|srijaa|harshini|coimbatore|psg institute|2443860|email address',raw) else None
