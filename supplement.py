import zipfile,re
from pathlib import Path
files=list(map(Path,['requirements.txt','README_review.md','developer_study.md','analysis_audit.py','standalone.py','check_standalone.py','figures.py','benchmark/queries.jsonl','audit/frozen_config.json']))
for pattern in ['audit/experiments/*.py','audit/extraction/*.py','audit/extraction/test_cases.jsonl','audit/corpus/*.jsonl','audit/corpus/loader.py','audit/corpus/download_rfcs.py','audit/corpus/manifest.json','audit/corpus/*.sha256','audit/channels/*.py','audit/benchmark/*.jsonl','audit/splits/*.*','audit/results/week[2345]/*.csv','audit/results/week[2345]/*.json','audit/results/frozen_week3/*.json','audit/results/frozen_week3/*.csv','audit/results/cache/*.npy']:
 files.extend(Path('.').glob(pattern))
with zipfile.ZipFile('Review_Supplement.zip','w',zipfile.ZIP_DEFLATED) as f:
 for p in files:
  if 'step2_passages' in p.name or 'rejection_log' in p.name:continue
  b=p.read_bytes()
  if p.suffix!='.npy' and re.search(rb'(?i)adhithya|manimegalai|srijaa|harshini|coimbatore|psg institute|2443860|users[\\/]+adhit',b):print(p,'check')
  f.writestr(zipfile.ZipInfo(p.as_posix()),b,compress_type=zipfile.ZIP_DEFLATED)
