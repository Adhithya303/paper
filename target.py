from docx import Document
from pathlib import Path
for n in ['Camera_Ready','Anonymous']:
 d=Document(n+'_Refined.docx')
 p=d.paragraphs
 if n=='Camera_Ready':p.insert(1,None)
 def edit(i,t):
  j=next(r for r in reversed(p[i].runs) if r.text)
  j.text=t
 edit(8,'The examples above show how a passage can lose ground even when it still counts as a hit. BM25 [1] may favor the passage because it contains a distinctive term. A dense encoder [2] may favor it because of the surrounding words. Adding a third ranking based on symbols can change either advantage.')
 edit(9,'We track each source passage across the saved rankings.')
 edit(10,'1) We add the symbol ranking to the same pair of BM25 and dense result lists.')
 edit(11,'2) We measure how much of the gain comes from new entries in the top ten and how much comes from higher positions among existing hits.')
 edit(12,'3) We calculate the pooled scores twice, once with the 25 paraphrases and once without them, and compare the order of the systems.')
 edit(14,'In the subprocess example, the query contains check and call as separate words. The documentation joins them with an underscore. BM25 [1] assigns weights using term frequencies, and the count for check_call tells us little about the counts for either word. We therefore compare two ways of representing that span in the index.')
 edit(15,'A description can lead a dual encoder [2] to the relevant operation even if the writer never names it. '+p[15].runs[1].text.split('name. ')[1])
 edit(17,'Xue et al. [7] compare grep with embedding search. Radha and Goktas [8] hold tokenization fixed when studying BM25. Our passages often put a function signature next to a sample call and a prose explanation. The baseline indexes all three together. A matching symbol can also contribute to the passage score through the separate identifier index.')
 edit(18,'BEIR [9] draws on a range of collections. For a narrower domain, one option is to generate questions from the passages themselves [10]. Consider a query derived from BaseHeader. If the generator and the index both place a space after Base, the query matches a stored alias by construction. The boundaries studied by Hill et al. [11] can thus affect the gain we attribute to retrieval.')
 for i,t in enumerate(['How does the BM25 score for retrieval change when we index both a normalized key and the words in the symbol?','What share of the nDCG@10 gain comes from passages entering the top ten?','Do symbol matches improve retrieval for task descriptions and topic queries?','How much time and memory does the index use at build and query time, and how often do negative probes activate it?'],20):edit(i,t)
 edit(20,'How does BM25 retrieval quality change when the index retains a symbol’s component words alongside its normalized key?')
 edit(23,'What does the index cost to build and search, and how often do negative probes activate it?')
 edit(26,'The three rankings in Fig. 1 refer to individual passages. Two sections that mention timerfd_gettime share a key for that name, but each has its own passage ID. Fusion combines scores only when two lists refer to the same passage ID.')
 edit(28,'E6 applies RRF (k = 20) to the first 100 results from each index, or fewer when a list is shorter.')
 edit(62,'We split 492 pages into 295 for training, 99 for development and 98 for testing. The rejection log contains 16,963 entries for symbols found in at least four passages, more than for any other reason. Generic names account for 4,278 entries and ambiguous acronyms for 1,729. We also screened queries for runs of eight words copied from their source.')
 edit(67,'Split integrity checks')
 edit(68,'The 235 test queries refer to 199 distinct passages because a passage can supply several queries. Those passages come from 55 of the 98 reserved pages. We verified the stored hashes and checked that all 928 queries followed the page assignments. No test query occurred word for word in training or development. We treat the later comparisons as exploratory because the baseline runs had already used the test queries.')
 edit(92,p[92].text.split('They can still')[0]+'Real terms can occur in these probes. For example, some systems record HTTP 499 when a client disconnects [16].')
 edit(93,'We repeated the experiment with all-MiniLM-L6-v2 [17] to see how the choice of encoder affected the result. The later standalone and matched comparisons were outside the C1–C8 family, so their p-values are unadjusted.')
 edit(95,'Position of the source passage for each query in Fig. 2.'.replace(' in Fig. 2',' about a status code or flatten')+' Pair and E6 use k = 20. The first result has rank 1.')
 edit(95,'Source-passage positions for the status-code and flatten searches. Pair and E6 use k = 20. Rank 1 denotes the first result.')
 edit(97,'We pool 90 exact lookups, 90 partial lookups and 25 paraphrases into one set of 205 identifier queries (IDQ). The 30 conceptual controls form a separate comparison.')
 edit(106,p[106].text.split('Its control')[0]+'E6 led on controls in both development and test (Table X). For E7, the archived test IDQ score was 0.8051 and our rerun yielded 0.8047. The implementation takes candidates from an unordered set. We fixed the Python hash seed at 42 for the rerun.')
 edit(115,'For RQ3, Pair and E6 placed the same 22 paraphrase targets in the top ten. At rank three the counts differed by five. Pair found 21 targets within that cutoff and E6 found 16. Eight targets moved down and one moved up, giving a mean change of −0.0947 [−0.1801, −0.0239]. Only one control score changed. It fell, leaving 29 ties and a mean difference of −0.0123 [−0.0369, 0.0000]. We specified no margin for noninferiority.')
 edit(117,'Mean change in nDCG@10 when I2 joins the two-list system at the same k. Bars indicate paired 95% query bootstrap intervals.')
 edit(119,'For the 60 contextual queries, mean nDCG@10 reached 0.8620 with the dense retriever alone. '+p[119].text.split('contextual queries. ')[1])
 edit(145,p[145].text.split('These trade-offs')[0]+'The choice of retriever therefore depends on what users ask and how many results they see.')
 if n=='Camera_Ready':edit(147,'Commit 2443860 at https://github.com/Adhithya303/paper contains the benchmark and original retrieval pipeline. The authors can share the evaluation scripts, ranked lists and paired analyses in a separate package through the organizers if venue policy allows. Repeating retrieval requires the model weights and RFC source files.')
 edit(149,'The authors chose the three sources, designed and implemented the retrieval comparisons and ran the experiments. They examined both the rankings for individual queries and the aggregate scores. They take responsibility for the interpretation of these results.')
 tab=d.tables[2 if n=='Anonymous' else 3]
 for i,t in enumerate(['Original spelling in template','Some rules shared with I2','LLM given target excerpt','Template based on topic','20 used in stress tests'],1):
  j=tab.cell(i,2).paragraphs[0];next(r for r in j.runs if r.text).text=t
 d.save(n+'_Targeted.docx')
