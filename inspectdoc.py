import docx,glob,sys
d=docx.Document(glob.glob('../Identifier* (1).docx')[0])
p=d.paragraphs
if __name__=='__main__':
 for i in sys.argv[1:]:
  if i.startswith('t'):
   for r in d.tables[int(i[1:])].rows:print('|'.join(c.text for c in r.cells))
  else: print(i,p[int(i)].text)
