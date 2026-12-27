from pathlib import Path
import json,collections,hashlib
def read(f):return [json.loads(l) for l in Path(f).read_text(encoding='utf8').splitlines()]
pages=json.load(open('splits/page_splits.json'))
print(collections.Counter(pages.values()))
ps={}
for f in Path('corpus').glob('*.jsonl'):
 a=read(f);print(f,len(a),len(set(x['source_page'] for x in a)));ps.update({x['passage_id']:x for x in a})
q=read('benchmark/queries.jsonl')
print(collections.Counter(x['reason'] for x in read('benchmark/rejection_log.jsonl')))
for split in ['train','dev','test']:
 a=[x for x in q if x['split']==split];print(split,collections.Counter(x['query_type'] for x in a),len(set(x['query'] for x in a)),len(set(x['source_page'] for x in a)),len(set(x['relevant_passage_id'] for x in a)))
print('mismatch',sum(pages.get(x['corpus']+'::'+x['source_page'])!=x['split'] for x in q))
print('test overlap',len(set(x['query'] for x in a)&set(x['query'] for x in q if x['split']!='test')))
print('ids',set(x['query_id'] for x in a)==set(Path('splits/test_ids.txt').read_text().splitlines()))
for f in Path('benchmark').glob('*.jsonl'):
 b=read(f)
 if b and 'relevant_passage_id' in b[0]:print(f,len(b),sum(x['relevant_passage_id'] not in ps for x in b),len(set(x['relevant_passage_id'] for x in b)&set(x['relevant_passage_id'] for x in a)))
