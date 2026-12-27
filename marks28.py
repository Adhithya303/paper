import fitz,docx,re,difflib
d=fitz.open('../Adhithyarag.pdf')
text=[];marks=[]
for p in list(d)[2:]:
 rects=[x['rect'] for x in p.get_drawings() if x['fill'] and x['fill'][2]>.8]
 print(p.number-1,len(rects))
 for x in p.get_text('words'):
  hit=any(b.contains(fitz.Point((x[0]+x[2])/2,(x[1]+x[3])/2)) for b in rects)
  a=re.sub('[^a-z0-9]','',x[4].lower());text.extend(a);marks.extend([hit]*len(a))
s=''.join(text)
for i,p in enumerate(docx.Document('Anonymous_Revision.docx').paragraphs):
 a=re.sub('[^a-z0-9]','',p.text.lower())
 if len(a)<60:continue
 j=s.find(a)
 if j>=0 and sum(marks[j:j+len(a)])>.1*len(a):print(i,p.text[:67])


