import win32com.client as com
from pathlib import Path
word=com.DispatchEx("Word.Application")
word.Visible=False
word.DisplayAlerts=0
try:
 doc=word.Documents.Open(str(Path('Identifier_Aware_Retrieval_Audited.docx').resolve()),ReadOnly=True,AddToRecentFiles=False)
 doc.ExportAsFixedFormat(str(Path('audit/proof.pdf').resolve()),17)
 doc.Close(False)
finally:word.Quit()
