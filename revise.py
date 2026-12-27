from inspectdoc import *
from analysis_audit import *
from docx.shared import Inches,Pt
from docx.oxml import OxmlElement
from copy import deepcopy
def write(j,t):
 if not j.runs:j.add_run()
 j.runs[0].text=t
 for x in j.runs[1:]:x.text=''
def remove(j):j._p.getparent().remove(j._p)
for i in [1,23,96,124]:
 if 'sectPr' not in p[i]._p.xml:remove(p[i])
def put(i,t):write(p[i],t)
put(3,'Abstract—A partial API name can lose its structure during tokenization. We test whether a separate identifier index helps when BM25 already preserves identifiers. Across 4,467 documentation passages, adding this index to reciprocal rank fusion of BM25 and dense search raised nDCG@10 from 0.5328 to 0.7614 on 90 generated partial queries. Omitting dense search raised the score to 0.7914. On 25 paraphrases, adding the index reduced nDCG@10 from 0.6936 to 0.5989. The benchmark shares rules with the index and credits one source passage per query. The results support terse generated lookups, with uncertain applicability to developer searches.')
put(9,'We isolate the contribution of identifier matching by holding the tokenizer, encoder and fusion constant fixed. We then remove dense retrieval, perturb queries and measure incidental activation on negative controls.')
put(15,'Research gap. Generating queries from passages can expand a benchmark [10], but shared normalization rules can favor the system under test. We quantify this risk by comparing rule-generated fragments with contextual formulations and by measuring what changes when the identifier list is omitted.')
for i,t in enumerate(['How does preserving both a symbol and its component words affect BM25?','What does the identifier list add to lexical–dense fusion at the same k?','How does the effect change on paraphrases and conceptual controls?','What are the indexing costs, query latency and activation rates on negative controls?']):
 j=p[17].insert_paragraph_before(style=p[17].style);j.add_run('RQ%d. '%(i+1)).bold=True;j.add_run(t)
remove(p[17])
put(24,'Three retrieval channels contribute up to 100 passages each to the primary ranking.')
put(29,'Table I summarizes the alias rules. A single-word alias must contain at least four characters and occur as a lowercase word in at most 50 passages. Multiword aliases match contiguous tokens.')
put(32,'I2 also checks single query tokens of at least four characters against exact keys present in at most 50 passages. Such fallback matches enter the alias set and receive half weight. The optional guard further limits lowercase word frequency. Joined tokens can recover underscore-separated names, compact names of at least six characters and slash-separated paths.')
put(38,'The retrieval pool combines FastAPI and CPython documentation with three IETF RFCs. The same index serves all splits and auxiliary sets. RFC queries therefore probe a different style of writing within the indexed collection.')
put(39,'The builder segments documents by section and targets 100–400 tokens per passage. Metadata links each passage to its page. Table II gives the source versions and counts.')
put(42,'Exact and partial queries use templates and transformation rules. The generator and I2 share identifier conventions, which may make the generated tasks easier for I2. An AI assistant wrote the paraphrases after seeing target snippets. Conceptual controls use topic templates.')
put(45,'The generator rejects frequent or generic identifiers, ambiguous acronyms and eight-word overlaps. The log contains 16,963 frequency rejections, 4,278 generic identifiers and 1,729 ambiguous acronyms. The split assigns 295 source pages to training, 99 to development and 98 to testing.')
put(51,'All 928 query targets resolve to passages and agree with the page assignments. The 235 test queries use 199 distinct targets from 55 pages. No test query string occurs verbatim in training or development. We verified the manifest and query digests against the split file and checked the split and configuration digests. These checks establish file consistency. The repository also contains earlier test baseline results, so the final analysis is exploratory.')
put(53,'The manifest records MIT and PSF terms for FastAPI and CPython, respectively. The RFC loader reconstructs passages from downloaded text using stored offsets and file hashes.')
put(55,'We reran retrieval on CPU with Python 3.11 at repository revision 2443860, using cached passage vectors and encoding queries locally. The matched comparisons use the same indexed passages and queries for every system.')
put(62,'The primary measure is mean nDCG@10. With a single binary target, the score is 1/log₂(1 + r) for target rank r ≤ 10 and zero otherwise. MRR@10 uses 1/r at the same cutoff. Recall@10 records a hit and precision@5 equals one fifth of a top-five hit.')
put(64,'We resampled paired query differences 10,000 times with replacement (seed 42) and used percentile limits of 2.5% and 97.5%. A sensitivity analysis resampled whole source pages, retaining all queries on each sampled page and dividing by the resampled query count. Two-sided sign flips used 10,000 draws and a plus-one correction [11]. Holm adjustment [12] covers eight retrospectively selected comparisons. All intervals are pointwise.')
put(66,'We timed individual stages on the 235 test queries. The dense build measures FAISS insertion from cached vectors. Python allocation tracing excludes native index storage and model weights.')
put(68,'CPU rerun. Build time, traced peak memory and query latency. Pipeline means sum the component and fusion means.')
put(70,'Dense search accounted for 19.22 ms of the estimated 19.89 ms E6 mean. I2 took 0.07 ms per query. These single-machine measurements do not establish a latency advantage.')
put(72,'Each query credits only its designated source passage. Other useful passages receive zero credit, including those on the same page. Figure 2 illustrates how adding I2 can either restore a target to the top ten or move it down.')
put(73,'The AI assistant authored 32 auxiliary partial queries, 60 contextual queries and 20 RFC queries after inspecting target material. The stress test uses 20 base queries from the 32-query set with five transformations each. Its 120 rows represent repeated measurements. None of these sets supplies independent developer judgments.')
put(74,'Two sets of 30 negative probes test whether I2 returns any passage and whether its addition changes rank one. The first includes HTTP 499, a nonstandard code used for client disconnects [13]. These probes can contain real terms. Activation alone does not establish an incorrect match.')
put(75,'We also substituted all-MiniLM-L6-v2 for BGE and evaluated the same test queries. The eight-test adjustment excludes the subsequent matched comparisons.')
put(77,'Source-passage ranks for two generated partial queries. Pair combines E2-dual and E3. E6 adds I2 at the same k = 20. Lower ranks are better.')
put(79,'The identifier pool (IDQ) combines 90 exact queries, 90 partial queries and 25 paraphrases. The remaining 30 test queries are conceptual controls.')
put(82,'E6 exceeded E4 by 0.2096 on IDQ. E4 changes both the tokenizer and k, so this difference combines several design choices. Against E2-dual alone, the E6 difference was +0.1295 on partial queries and −0.0161 on exact queries.')
put(83,'For the 32 auxiliary AI-written partial queries, E6 scored 0.9454 and E4 scored 0.9133. The paired interval for their difference spans zero [−0.0096, +0.0893]. Twelve distinct targets also occur in the main test set.')
put(86,'The configuration designates E6 as primary. E7 combines standardized E1, E3 and I2 scores with weights 0.4, 0.3 and 0.3. It scored higher on pooled IDQ but lower on controls. Its test IDQ changed from 0.8051 in the archive to 0.8047 in the rerun. The implementation builds its candidate list from an unordered set. We fixed the Python hash seed at 42 for replication.')
put(89,'Paired nDCG@10 differences with pointwise 95% query bootstrap intervals. Pair uses E2-dual and E3 at k = 20.')
put(91,'For RQ1, indexing both views raised partial nDCG@10 from 0.4365 to 0.6319. For RQ2, Table XIII isolates I2 by comparing two and three lists at each k. The pooled gains were 0.1568 at k = 20 and 0.1918 at k = 60. The partial gains were 0.2286 and 0.2724, respectively (Fig. 3).')
put(92,'At k = 20, resampling 49 IDQ source pages gave a 95% interval of [0.1272, 0.1909] for the pooled gain. Across 36 partial-query pages the interval was [0.1820, 0.2935]. Partial gains averaged 0.2682 for Python (58 queries), 0.1199 for FastAPI (10) and 0.1737 for RFC 9110 (22). The frozen BM25 lists include zero-score entries when fewer than 100 passages match. Excluding those entries before fusion changed the partial scores to 0.5478 for the pair and 0.7693 for E6.')
put(93,'Matched nDCG@10 comparisons. Pair combines E2-dual and E3. E6 adds I2. Compare within each k.')
put(95,'For RQ3, adding I2 at k = 20 reduced paraphrase nDCG@10 by 0.0947 [−0.1801, −0.0239]. The control difference was −0.0123 [−0.0369, 0.0000]. Only ten source pages contribute controls. No noninferiority margin was specified, so these data cannot establish preservation.')
put(98,'Change in nDCG@10 after adding I2 at matched k. Bars show paired 95% query bootstrap intervals.')
put(100,'On 60 contextual queries, E3 scored 0.8620 and E4 scored 0.8505. E6 scored 0.8122. Its difference from E4 was −0.0382 [−0.0913, +0.0133]. The difference from E2-dual was +0.0522 [−0.0205, +0.1234]. Both estimates are uncertain.')
put(101,'Contextual AI-written queries, 15 per type. Mean nDCG@10.')
put(103,'For paths, E6 trailed E4 by 0.1055. The bootstrap interval excluded zero [−0.2060, −0.0246], but the sign-flip test gave p = 0.1266. With 15 queries and multiple subgroup comparisons, this result is descriptive.')
put(104,'Across 20 RFC queries, E6 scored 0.9262, E2-dual 0.9315 and E4 0.9815. Eight queries target RFC 9110 and six each target RFCs 9111 and 9457. RFC 9110 also supplies 69 main test queries, limiting claims of external transfer.')
put(105,'Mean nDCG@10 for 20 AI-written base queries under five paired perturbations.')
put(107,'Replacing a symbol with prose reduced E6 nDCG@10 by 0.1991 and recall@10 by 0.1000. A one-edit typo changed mean nDCG@10 by only +0.0006. With MiniLM, E6 exceeded E2-dual on IDQ by 0.0525 [0.0120, 0.0943]. The unadjusted p-value was 0.0129 and the Holm-adjusted value was 0.0645.')
put(109,'For RQ4, I2 fired on 26 of 30 first-set probes (86.7%). A guard selected on development data restricts single-token fallback to words found in at most ten passages. It reduced activation to 14/30 (46.7%). On the second set, activation fell from 21/30 to 11/30 (36.7%), still above the 20% target. Relative to the matched pair at k = 20, changes at rank one fell from 11 to 7 on the first set and from 7 to 6 on the second. The main results use unguarded I2.')
put(111,'At k = 60, replacing I2 with raw matching reduced pooled nDCG@10 from 0.7749 to 0.6701 and partial nDCG@10 from 0.7548 to 0.4821. This comparison changes normalization and alias matching together.')
put(112,'Selected ablations at k = 20. Mean nDCG@10.')
put(114,'Removing dense retrieval increased partial nDCG@10 from 0.7614 to 0.7914 but reduced paraphrase and control scores to 0.2915 and 0.4577. Among individual rule removals, disabling snake-case folding produced the largest partial decline. These changes need not be additive.')
put(116,'The strongest partial result among the ablations came from combining lexical and identifier evidence alone. The dense channel was valuable on contextual formulations, where an identifier fragment can carry less information than the surrounding words.')
put(117,'The two examples in Fig. 2 illustrate this trade-off. For “what does 203 status mean,” I2 restored the target from rank 15 to rank 2. For “find flatten,” the same channel moved it from rank 3 to rank 5.')
put(118,'A useful next experiment would compare fixed fusion with query-dependent routing on independently collected searches, using pooled judgments for all plausible answers.')
put(120,'The source passage defines both the question and the credited answer. This design can reward shared extraction rules and penalize valid alternatives. The auxiliary sets vary phrasing while retaining exposure to the target. They cannot establish how often developers issue these queries.')
put(121,'The page bootstrap captures clustering within the observed collection. It cannot measure uncertainty across new documentation projects. The eight tests were grouped retrospectively. The repository contains dated plans but only one local commit, which cannot establish that those plans preceded access to the results.')
put(122,'Exploratory comparisons. Holm-adjusted p-values for C1–C8. C9 was analyzed separately.')
put(126,'On generated partial lookups, an identifier list improved lexical–dense fusion at both tested constants. The best partial score among the ablations omitted dense search. Lower paraphrase scores and frequent activation on negative probes limit the case for applying all three channels to every query.')
put(128,'The public repository at https://github.com/Adhithya303/paper (commit 2443860) contains the original pipeline, query files, split definitions and archived results. Reproduction requires RFC downloads and model weights. The baseline script builds the BGE cache. The matched comparisons and page bootstrap are additional analyses beyond that commit.')
from docx.text.paragraph import Paragraph
last=p[138]
for t in ['L. Bonifacio et al., “InPars: Data Augmentation for Information Retrieval using Large Language Models,” arXiv:2202.05144, 2022.','R. Dror et al., “The Hitchhiker’s Guide to Testing Statistical Significance in Natural Language Processing,” Proc. ACL, 2018, doi: 10.18653/v1/P18-1128.','S. Holm, “A Simple Sequentially Rejective Multiple Test Procedure,” Scand. J. Statist., vol. 6, pp. 65–70, 1979.','Cloudflare, “Error 499,” Cloudflare Support, developers.cloudflare.com/support/troubleshooting/http-status-codes/4xx-client-error/error-499/.']:
 node=deepcopy(last._p);last._p.addnext(node);last=Paragraph(node,last._parent);write(last,t)
def row(i,k,items):
 for c,v in zip(d.tables[i].rows[k].cells,items):
  if v is not None:write(c.paragraphs[0],str(v))
row(3,3,[None,None,'AI-authored from target snippets'])
row(3,5,['Auxiliary partial','32 AI-written queries','20 reused for perturbations'])
row(4,3,[None,'AI-authored'])
row(6,3,[None,'Exact weight 1.0, alias weight 0.5. Single-word alias limit of 50 passages. Optional word-frequency guard disabled.'])
row(7,4,[None,'RRF(E1, E3), k = 60','Historical baseline'])
row(7,8,['E8','Raw identifier list, k = 60','Joint ablation'])
row(7,9,['Pair','RRF(E2-dual, E3)','Matched control'])
for k,t in enumerate([['E1','2.47','79.33','0.65','0.90'],['E2-dual','137.03','89.44','0.54','0.74'],['E3 (FAISS)','0.03','6.87','19.22','25.30'],['I2','3.66','10.84','0.07','0.16'],['E4 (sum)','—','—','19.94','—'],['E6 (sum)','—','—','19.89','—']],1):row(8,k,t)
row(10,2,['E7 weighted','0.8024','0.8047','0.5465','0.6140'])
for k,t in enumerate([['E1','0.7807','0.6188','0.6809','0.6339'],['E2 single','0.8687','0.4365','0.6377','0.6462'],['E2-dual','0.8858','0.6319','0.7272','0.6339']],1):row(11,k,t)
def readcsv(path):return list(csv.DictReader(open(path,encoding='utf8')))
b=readcsv('audit/results/week3/bootstrap_cis.csv')
m=readcsv(w/'c9_bootstrap_cis.csv')
for k,(sl,base) in enumerate([('IDQ_pooled','E4'),('IDQ_pooled','E2-dual'),('Q-partial','E2-dual'),('Q-exact','E2-dual'),('Q-paraphrase','E2-dual'),('Q-control','E2-dual'),('IDQ_pooled',pair),('Q-partial',pair)],1):
 z=next(j for j in b+m if j['slice']==sl and j['comparison']==full+' vs '+base)
 row(12,k,['E6 vs '+('Pair' if base==pair else base),sl.replace('_pooled','').replace('Q-',''),z['n'],f"{float(z['diff']):+.4f}",f"[{float(z['ci_low']):+.4f}, {float(z['ci_high']):+.4f}]"])
d.tables[13]._tbl.append(deepcopy(d.tables[13].rows[-1]._tr))
row(13,0,['System','IDQ','Partial','Exact','Para.','Control'])
for k,(s,label) in enumerate(zip(['E2-dual',pair,full,'RRF_E2-dual_E3_k60','E6_k60'],['E2-dual','Pair, k = 20','E6, k = 20','Pair, k = 60','E6, k = 60']),1):
 z={j['slice']:float(j['nDCG@10']) for j in readcsv(w/'c9_missing_control.csv') if j['system']==s}
 row(13,k,[label]+[f'{z[a]:.4f}' for a in ['IDQ_pooled','Q-partial','Q-exact','Q-paraphrase','Q-control']])
for k in range(1,7):row(15,k,[c.text.split(' (')[0] for c in d.tables[15].rows[k].cells])
for k,t in enumerate(['Full E6','No dense channel','No snake-case folding','No case folding','No camel-case split','No brace removal'],1):row(16,k,[t])
row(17,0,['ID','E6 compared with','Query set','Adj. p'])
for k,z in enumerate(readcsv('audit/results/week4/step7_holm_bonferroni.csv'),1):
 row(17,k,[None,['E4','E2-dual','E2-dual','E2-dual','E4','E2-dual','E2-dual (MiniLM)','E1'][k-1],['IDQ','IDQ','Partial','Context','Context','RFC','IDQ','Control'][k-1],f"{float(z['p_holm']):.4f}"])
row(17,9,['C9','Pair at matched k','Table XIII','—'])
for i,t in enumerate(d.tables):
 if not i:continue
 for k,rr in enumerate(t.rows):
  rr._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
  for c in rr.cells:
   for j in c.paragraphs:
    j.paragraph_format.keep_with_next=k<len(t.rows)-1
    j.paragraph_format.keep_together=True
    for run in j.runs:run.font.size=Pt(8)
for i,j in enumerate([22,76,97],1):
 p[j].clear().add_run().add_picture('audit/fig%d.png'%i,width=Inches(3.32));p[j].paragraph_format.keep_with_next=True
for j in p:
 if j.style.name=='table head':j.paragraph_format.keep_with_next=True
d.save('Identifier_Aware_Retrieval_Audited.docx')
put(7,'BM25 ranks passages by lexical evidence [1]. Dense retrieval can bridge differences in wording [2]. When an identifier is incomplete, either method may lose a distinction that matters to a developer.')
put(15,'Research gap. BM25 remains competitive across heterogeneous benchmarks [9]. Generating queries from passages can expand a benchmark [10], but shared normalization rules may favor the system under test. We measure the incremental value of a separate identifier list and examine where it fails.')
put(64,p[64].text.replace('Two-sided sign flips used 10,000 draws and a plus-one correction [11].','For paired testing [11], we used 10,000 random sign flips and added one to both the two-sided exceedance count and the number of draws.'))
put(91,p[91].text+' At k = 60 the respective 95% intervals were [0.1469, 0.2380] and [0.2075, 0.3407].')
put(107,p[107].text.replace('With MiniLM, E6','With MiniLM, E6'))
put(117,p[117].text.replace('this trade-off','how I2 can help or hurt'))
put(56,'The environment pins bm25s 0.2.14, faiss-cpu 1.9.0.post1, sentence-transformers 3.3.1, PyTorch 2.5.1+cpu, NumPy 2.2.6 and ranx 0.3.20. The development sweep contains 52 candidates and four reference runs.')
row(17,7,['C7','E2-dual','MiniLM IDQ','0.0645'])
row(12,0,['Contrast','Slice','n','Mean Δ','95% CI'])
for i,width in enumerate([.87,.58,.26,.49,1.17]):
 t=d.tables[12];t.columns[i].width=Inches(width)
 for c in t.columns[i].cells:c.width=Inches(width)
for i in range(1,9):
 c=d.tables[12].cell(i,0);write(c.paragraphs[0],c.text.replace('E6 vs E2-dual','E6 vs dual'))
put(89,'Paired nDCG@10 differences with 95% query bootstrap intervals. Dual denotes E2-dual. Pair uses E2-dual and E3 at k = 20.')
d.save('Identifier_Aware_Retrieval_Audited.docx')
