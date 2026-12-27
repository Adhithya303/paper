import fitz,re
from PIL import Image
for name in ['Anonymous_Contributions','Camera_Ready_Contributions']:
 pdf=fitz.open(name+'.pdf')
 im=Image.new('RGB',(4*214,303*2),'white')
 for i,page in enumerate(pdf):
  a=page.get_pixmap(matrix=fitz.Matrix(.355,.355));im.paste(Image.frombytes('RGB',(a.width,a.height),a.samples),(i%4*214,i//4*303))
 t=' '.join(j.get_text() for j in pdf)
 print(name,len(pdf),re.findall('TABLE [IVX]+[.]',t),t.count('[email address]'),t.count('0.8117'),t[-340:])
 im.save(name+'.png')


