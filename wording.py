from docx import Document
from pathlib import Path
h=[j.text for j in Document('../Camera_Ready_Humanized.docx').paragraphs]
for name in ['Camera_Ready','Anonymous']:
 d=Document(name+'_Revised.docx')
 p=d.paragraphs
 if name=='Camera_Ready': p.insert(1,None)
 def edit(i,t):
  j=p[i]
  j.runs[0].text=t
  for r in j.runs[1:]:r.text=''
 edit(3,h[1].replace('actually help','help').replace('appended one ranked list to a fixed blend of','added a symbol ranking to a fixed combination of').replace('in 19 new cases without a single existing hit dropping out, pushing mean','for 19 additional queries. All 68 existing hits stayed in the top ten. Mean').replace('nDCG@10 from','nDCG@10 rose from').replace('however, both systems located the exact same 22 targets, yet the mean dropped','both systems found the same 22 targets in the top ten. The mean nevertheless fell').replace('—eight targets slipped down the rankings while only one climbed.', '. Eight targets moved down and only one moved up.').replace('share identical rules for splitting symbols, these figures specifically measure how well the system recovers designated source passages under that particular query design.', 'share some rules for splitting symbols, these estimates may favor the index on generated fragments.'))
 edit(6,h[4].replace('knocks','moves').replace('Bringing in an explicit identifier match pulls it right back to rank 2—so here, the third channel simply rescues a result the lexical engine had already found.', 'Adding an explicit identifier match brings it back to rank 2. In this case, the third channel recovers a result the lexical engine had already found.'))
 edit(7,'For “find flatten,” the same change moves the target from third to fifth place. A metric that checks only whether the passage lands somewhere in the top ten misses this regression. We therefore track both the position of the source passage and whether it reaches the top ten.')
 edit(8,h[6].replace('actually adds once both of those signals are already in play','adds when the search engine already uses both signals'))
 edit(9,'We approach this question in three steps.')
 edit(10,h[8].replace('pure contribution','contribution'))
 edit(11,'2) Tracking exact ranks alongside top-ten hit rates separates newly retrieved targets from shifts among existing hits.')
 edit(12,h[10])
 edit(14,h[12].replace('Take timerfd_gettime: keeping it intact rewards exact lookups, whereas a reader who replaces the underscore with a space enters two separate words.', 'Take timerfd_gettime. Keeping it intact rewards exact lookups. A reader who replaces the underscore with a space enters two separate words.').replace('the unified key and the split word tokens from its original spelling','the normalized key and the words the default tokenizer extracts from the original spelling'))
 edit(15,'Dense retrieval and fusion. Dual encoders can retrieve a passage even when it shares little vocabulary with the query [2]. Reciprocal Rank Fusion (RRF) [3] uses only the position of each passage in each list. A passage ranked first by BM25 can fall behind a passage that appears farther down several lists.')
 edit(16,h[14].replace('Multimodal search literature','Earlier work on multimodal search').replace('Here, we deliberately apply the exact same rule to a short fragment and a full sentence, then examine where that one-size-fits-all choice breaks down.', 'We apply the same rule to a short fragment and a full sentence, then examine where that choice breaks down.'))
 edit(17,h[15].replace('weigh embeddings against','compare embeddings with').replace('Changing the tokenizer while simultaneously introducing a third list would muddy the cause of any gain, so we compare against','To separate the effect of the third list from that of tokenization, we use'))
 edit(18,'Benchmark design. BM25 remains competitive across the BEIR collections [9]. Generating queries from passages [10] can expand a small benchmark. In our setting, however, a generator that splits a name at a case boundary may produce exactly the spelling stored in the alias index. Hill et al. [11] evaluate identifier splitting directly. We measure how it shifts passage rank.')
 for i in range(20,24):
  p[i].runs[-1].text=h[i-2].split('. ',1)[1]
 edit(26,h[24])
 edit(29,h[27].replace('fuse BM25','fuse the E2-dual BM25').replace('the only variable that changes','the only input that changes'))
 a,b=h[29].split('In the dual view')
 edit(31,a.strip().replace('swaps','replaces').replace('for its normalized key','with its normalized key'))
 edit(32,'In the dual view'+b)
 a,b=h[31].split('Encoding passages once')
 edit(34,a.strip())
 edit(35,'Encoding passages once lets us reuse cached vectors across queries, as in Sentence-BERT [13]. Both matched runs use the same dense rankings.')
 edit(36,'A separate ablation drops the dense list entirely. We fuse only E2-dual and I2 to test whether the encoder helps when a query consists mostly of a symbol fragment.')
 edit(38,h[33].replace('config symbol','configuration symbol'))
 edit(39,'One development example shows why we checked both type and key. In “Return status_code=201 when a new user was created,” the extractor missed status_code and inferred an unwanted HTTP 201 key. This one sentence produced a false negative and a false positive. Across 60 development passages, we recorded 58 true positives, three false positives and one false negative (precision 0.9508, recall 0.9831, F1 0.9667). These cases helped shape the extraction rules.')
 edit(40,'Each key points to a posting list of passage IDs. At query time, a passage earns one contribution per distinct matching query key. We give full weight to a direct match and half weight to an alias.')
 edit(43,'Table I outlines the alias rules. Single-word aliases must contain at least four characters and occur as lowercase words in at most 50 passages. Multiword aliases match contiguous tokens after stopword removal.')
 edit(44,'For timerfd_gettime, the underscore rule stores “timerfd gettime”. The query processor checks sequences of one to five adjacent tokens, so it can match both words even if the reader omits the separator.')
 edit(51,'where the top passage has rank 1 and passages outside a list’s top 100 contribute zero for that list. We break ties by passage ID.')
 edit(52,'At k = 20, rank 1 contributes 1/21 versus 1/30 at rank 10. At k = 60, those contributions become 1/61 and 1/70. A smaller constant gives a single high rank more influence. We run the primary comparison at k = 20 and repeat both sides at k = 60.')
 edit(55,'All 4,467 passages remain indexed. Page assignments govern only which split may draw queries from a page. A test query can therefore retrieve a passage from any page in the collection.')
 edit(56,'Using section headings as boundaries, we targeted 100–400 tokens per passage. Table II gives the source versions and the number of pages and passages retained from each.')
 edit(68,'Fifty-five of the 98 reserved pages supplied test queries. The 235 queries point to 199 distinct passages. We checked all 928 queries against their page assignments and found no verbatim test query in the other splits. We also verified the hashes of the manifest, queries, split and configuration. Earlier baseline runs used the test set, so we treat the analysis as exploratory.')
 edit(88,'Dense retrieval dominated runtime at 19.22 ms per query. Summing component means gives 19.89 ms for E6, including 0.07 ms for I2. These figures describe individual searches on one CPU and exclude delays from concurrent requests.')
 edit(100,'E5-I2 placed the source first on 56 of 90 partial queries versus 48 for E6. Across the 90 paired scores, E5-I2 won 26, lost 14 and tied 50. Its mean of 0.8117 exceeded E6’s 0.7614 by 0.0502 using unrounded scores. The 95% query interval [−0.0107, +0.1108] includes zero (unadjusted p = 0.1118).')
 edit(101,'Resampling the 36 source pages gave a similar interval [−0.0209, +0.1023]. Extending the cutoff from first place to the top ten reverses the coverage comparison. E6 found 87 targets and E5-I2 found 85.')
 edit(103,'On the 32 auxiliary partial queries, E6 scored 0.9454 versus 0.9133 for E4. Their paired difference has a 95% interval of [−0.0096, +0.0893]. Twelve targets also occur in the main test set.')
 edit(135,'The better system depends on what a reader types. E7 recorded the highest mean on generated fragments (0.8367), yet its score dropped to 0.4809 on paraphrases, where E6 reached 0.5989 and Pair reached 0.6936. Standalone I2 found just two paraphrase targets in the top ten and missed every control target.')
 edit(136,'Those 25 paraphrases alone reversed the ordering of E6 and E5-I2. On the 180 exact and partial queries, E5-I2 led by 0.8288 to 0.8156. Including paraphrases put E6 ahead by 0.0571 [0.0116, 0.1028]. Without search logs, we cannot tell how closely the proportions in this benchmark match everyday use.')
 edit(140,'Removing an underscore assumes the searcher still recalls the surrounding words. Our generator starts with those words. A developer who remembers what a function does but has forgotten its name faces a different task. Substituting a prose description for the symbol captures only part of that difficulty.')
 edit(145,'Adding a symbol list at k = 20 brought 19 more partial-query targets into the top ten. On paraphrases, it found no new targets and moved eight down the rankings. Weighted fusion recorded the highest partial score (0.8367), while E6 outperformed it on paraphrases and controls. The practical choice hinges on how often users arrive with a fragment of a symbol name or a description of what they need.')
 edit(149,'The authors designed the study, selected the FastAPI, CPython and IETF corpora, built the retrieval pipeline and ran the experiments. They reviewed the results across query types, interpreted the differences between retrieval systems and take responsibility for the findings.')
 d.save(name+'_Edited.docx')
