"""Render the paired-label supplement from status_check.py output, without a web server."""
import argparse, csv, json, sys
from pathlib import Path
from html import escape

p=argparse.ArgumentParser()
p.add_argument("evidence", type=Path, help="status_extension.csv")
p.add_argument("destination", type=Path)
p.add_argument("--english",action="store_true")
p.add_argument("--report",default="status_extension/report.html")
p.add_argument("--home",default="index.html")
a=p.parse_args()
with a.evidence.open(encoding="utf-8-sig",newline="") as h:
    data=list(csv.DictReader(h))
columns="report_row article_doi notice_doi article_pmid notice_pmid cr_forward cr_reverse med_forward med_reverse cr_correction cr_status cr_missing signal article_warning notice_prefix journal cr_title title_cue article_sources notice_sources article_http notice_http group pubmed_types".split()
rows=[[r[c] for c in columns] for r in sorted(data,key=lambda r:int(r['report_row']))]
if len(rows)!=595 or sorted(int(r[0])for r in rows)!=list(range(1,596)):
    sys.exit("Expected the 595 rows of Table S18")
if sum(int(r['signal']) for r in data)!=72:
    sys.exit("Unexpected signal count")
if any(not all(r[k]=='1' for k in ('pubmed_present','pubmed_target','pubmed_inverse','pubmed_type','pubmed_doi'))for r in data):
    sys.exit("Publication evidence has changed")
content=Path(__file__).with_name("label_view.template").read_text(encoding="utf-8")
for k,v in [('LANG','en' if a.english else 'zh'),('REPORT',escape(a.report,quote=True)),('HOME',escape(a.home,quote=True)),('EVIDENCE',json.dumps({"keys":columns,"rows":rows},ensure_ascii=False,separators=(",",":")).replace('<','\\u003c'))]:
    content=content.replace('@@'+k+'@@',v)
style=Path(__file__).with_name("secondary.template").read_text(encoding="utf-8")
content=content.replace("</style>",style+"</style>",1)
a.destination.write_text(content,encoding='utf-8')
print(a.destination.name,len(content))
