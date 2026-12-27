import docx,zipfile,re
for name in ['Anonymous','Camera_Ready']:
 d=docx.Document(name+'.docx')
 p=d.paragraphs
 i=next(i for i,j in enumerate(p) if j.text=='Code and Data Availability')
 p[i+1].text=('The repository link is withheld for double-blind review.' if name=='Anonymous' else 'The original pipeline and benchmark are available at https://github.com/Adhithya303/paper (commit 2443860).')+' The authors have prepared a separate replication package with evaluation scripts, per-query rankings and statistical analyses. It can be shared through the conference organizers on request, subject to venue policy. Rerunning retrieval requires model weights and RFC source files.'
 p[i+2].insert_paragraph_before('Acknowledgment','Heading 5')
 p[i+2].insert_paragraph_before('The authors used OpenAI ChatGPT and Codex to draft and revise text throughout the manuscript, revise evaluation code, check statistical analyses and generate Figs. 1–3. Antigravity generated the paraphrases and auxiliary queries described in Sections V and VI after inspecting target passages. The authors take responsibility for the manuscript and its results.','Body Text')
 out=name+'_Updated.docx'
 d.save(out)
 if name=='Anonymous':
  with zipfile.ZipFile(out) as z:
   assert not any(re.search(rb'(?i)adhithya|manimegalai|srijaa|harshini|coimbatore|psg institute|2443860|email address|github.com',z.read(n)) for n in z.namelist() if n.endswith(('xml','rels')))
