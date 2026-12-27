import win32com.client as com
from pathlib import Path
word=com.DispatchEx('Word.Application')
word.Visible=False
word.DisplayAlerts=0
try:
 for name in ['Anonymous_Contributions','Camera_Ready_Contributions']:
  doc=word.Documents.Open(str(Path(name+'.docx').resolve()),ReadOnly=True,AddToRecentFiles=False)
  doc.ExportAsFixedFormat(str(Path(name+'.pdf').resolve()),17)
  doc.Close(False)
finally:word.Quit()


