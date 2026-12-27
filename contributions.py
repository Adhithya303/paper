from docx import Document
from pathlib import Path
for base in ['Anonymous','Camera_Ready']:
 d=Document(base+'_Final.docx')
 p=d.paragraphs
 i=next(i for i,j in enumerate(p) if j.text=='Acknowledgment')
 p[i].text='Acknowledgment: Author Contributions and LLM Use'
 p[i+1].text='The authors used OpenAI ChatGPT and Codex to draft and revise text throughout the manuscript, revise the evaluation code, rerun retrieval experiments, check the statistical analyses and generate Figs. 1–3. Antigravity generated the paraphrases and auxiliary queries described in Sections V and VI after inspecting the target passages. These queries provide no independent evidence of developer search behavior.'
 p[i+1].insert_paragraph_before(Path('author_roles.txt').read_text(encoding='utf8').strip(),style='Body Text')
 d.save(base+'_Contributions.docx')
