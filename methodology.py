from docx import Document
from docx.shared import Pt
d=Document('Identifier_Aware_Retrieval_Audited.docx')
p=d.paragraphs
def head(i,t):p[i].insert_paragraph_before(t,'Heading 2')
def body(i,t):p[i].insert_paragraph_before(t,'Body Text')
p[20].text='Proposed Methodology'
head(21,'System Architecture')
p[21].text='Figure 1 shows how the system ranks a shared collection of passages. At indexing time, each passage receives a stable identifier linking its BM25 entry, dense vector and identifier postings. At query time, each channel returns a ranked list of passage identifiers. Fusion uses these common identifiers to combine evidence for the same passage across lists.'
p[21]._p.addnext(p[24]._p)
p[24]._p.addnext(p[25]._p)
body(22,'The central comparison keeps the lexical and dense lists fixed. The two-channel system (Pair) combines these lists directly. The three-channel system (E6) adds the identifier list (I2). This design separates the effect of the additional list from the effect of changing how BM25 tokenizes a passage.')
head(22,'Identifier-Aware Lexical Retrieval')
p[22].text='We evaluate three ways of representing the same passage for BM25. The default tokenizer (E1) lowercases the text, extracts word tokens and removes English stopwords and query-template terms. The single-view tokenizer (E2) replaces each recognized identifier span with its normalized key. Words outside the span remain available for ordinary lexical matching.'
body(23,'The dual-view tokenizer (E2-dual) retains the normalized key and also indexes lowercase word tokens extracted from the original span. A query can therefore match the complete key or individual words that survive tokenization. This distinction matters when punctuation separates parts of an identifier. The separate I2 index handles additional transformations, including splitting camel-case names.')
head(23,'Dense Semantic Retrieval')
p[23].text=p[23].text.replace('Dense channel. ','').replace(' Figure 1 summarizes the pipeline.','')
body(26,'The dense channel can retrieve a passage through the surrounding description even when a query omits the symbol. To measure how much that evidence contributes, we also fuse E2-dual and I2 without the dense list, keeping the same fusion constant and candidate depth.')
p[26].text='Identifier Extraction and Normalization'
body(30,'For a key present in df passages out of N, the index assigns the weight ln((N + 1)/(df + 1)) + 1. Exact and alias postings have separate frequency counts. Consequently, a rare symbol can contribute more than a common term, and the same surface form can carry different weights in the two indexes.')
head(30,'Partial-Identifier Matching')
body(31,'For example, a developer may enter “timerfd gettime” without the underscore in timerfd_gettime. The index stores a space-separated alias for the symbol. At query time, I2 removes stopwords and tests sequences of one to five consecutive remaining tokens. The two-word sequence can match the stored alias even when the original symbol is absent from the query.')
p[34].text='Reciprocal Rank Fusion'
p[35].text='The three channels produce scores on different scales. Reciprocal Rank Fusion (RRF) [3] uses each passage’s position in the contributing lists. For passage d, the score is'
p[37].text='where rankᵣ(d) starts at one in list r. Each list contributes at most 100 passages. A passage absent from a list receives no contribution from that list. The system sums the contributions, sorts by decreasing score and breaks ties by passage identifier.'
body(38,'The constant k controls how much the first few positions matter. At k = 20, a first-place result contributes 1/21 and a tenth-place result contributes 1/30. At k = 60, the corresponding contributions are 1/61 and 1/70. Increasing k narrows the relative advantage of the first position. We compare Pair and E6 at the same k in each experiment, using 20 for the primary comparison and 60 for sensitivity analysis.')
body(38,'If I2 returns no candidates, E6 reduces to Pair at the same k. If I2 returns candidates, it can promote a passage already retrieved by another channel or introduce a new passage. This distinction motivates measuring both identifier activation and changes to the first-ranked result on negative probes.')
for j in p:
 if j.style.name=='table head':
  j.paragraph_format.space_before=Pt(9);j.paragraph_format.space_after=Pt(6)
for t in d.tables[1:]:
 for r in t.rows:
  for c in r.cells:
   for j in c.paragraphs:
    a=j.paragraph_format;a.line_spacing=1.0;a.space_before=Pt(3);a.space_after=Pt(3)
d.save('Identifier_Aware_Retrieval_Proposed_Methodology.docx')
