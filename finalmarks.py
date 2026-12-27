import fitz,docx,re
d=fitz.open('../Adhithyaragfinal.pdf')
for p in list(d)[2:]:
 rects=[x['rect'] for x in p.get_drawings() if x['fill'] and x['fill'][2]>.8]
 a=[]
 for x in p.get_text('words'):
  hit=any(b.contains(fitz.Point((x[0]+x[2])/2,(x[1]+x[3])/2)) for b in rects)
  if hit:a.append(x[4])
  elif a:print(p.number-1,' '.join(a));a=[]
 if a:print(' '.join(a))
