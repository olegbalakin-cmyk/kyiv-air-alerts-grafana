import json,subprocess,os
from pathlib import Path
p=Path('ops/seo_monthly_frontend_pin.json');x=json.loads(p.read_text());assert len(x['blobs'])==28
b=json.load(open('proof/bundle.json'));changed=[]
for k,v in x['blobs'].items():
 actual=subprocess.check_output(['git','-C','production','hash-object',k],text=True).strip()
 if actual!=v:changed.append(k)
 x['blobs'][k]=actual
assert set(changed)==set(b['source_changes']),changed
subprocess.run(['git','-C','production','add','--',*b['source_changes']],check=True)
subprocess.run(['git','-C','production','commit','-m','Release verified episode records and integer daily forecast [skip netlify]'],check=True)
source=subprocess.check_output(['git','-C','production','rev-parse','HEAD'],text=True).strip()
x['approved_source']=source
p.write_text(json.dumps(x,indent=2)+'\n')
with open(os.environ['GITHUB_ENV'],'a') as h:h.write('SOURCE='+source+'\n')
