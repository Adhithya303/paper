import fitz
from PIL import Image
pdf=fitz.open('audit/methodology.pdf')
im=Image.new('RGB',(900,425*((len(pdf)+2)//3)),'white')
for i,page in enumerate(pdf):
 a=page.get_pixmap(matrix=fitz.Matrix(.5,.5));im.paste(Image.frombytes('RGB',(a.width,a.height),a.samples),(i%3*300,i//3*425))
 print(i+1,[t for t in page.get_text().splitlines() if 'TABLE' in t or 'Fig.' in t or 'Figure' in t or 'No brace' in t])
im.save('audit/layout.png')

