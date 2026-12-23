"""Run exactly one DSH headless edit decision. No media, file references, or logs in the prompt."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess as sp, sys, os, shutil, json, argparse, re
p=argparse.ArgumentParser()
p.add_argument('job',type=Path);p.add_argument('--dsh',default=shutil.which('dsh') or os.environ.get('DSH_BIN'))
p.add_argument('--target',default='30～40秒，尽量接近35秒')
p.add_argument('--take',default='first')
p.add_argument('--repair',type=Path,help='Optional prior plan with validation feedback for an explicitly requested correction')
p.add_argument('--stored-login',action='store_true')
p.add_argument('--words',action='store_true')
a=p.parse_args()
if not a.dsh:raise SystemExit('Supply --dsh with the path to dsh.cmd')
if not re.fullmatch(r'[a-zA-Z0-9_-]+',a.take):raise ValueError('bad take')
job=a.job.resolve()
folder=job/'run'/a.take
folder.mkdir(exist_ok=False,parents=True)
skill=(Path(__file__).resolve().parents[1]/'SKILL.md').read_text(encoding='utf-8-sig')
guide=skill.split('## 本地执行')[0].split('## 交给 DSH 做剪辑决策')[-1].strip()
prompt='本轮调用 koubo-motion，已内联本机技能的决策规范。仅输出剪辑单。不得调用任何工具或联网，渲染和校验由本地包装器自动执行。你负责独立剪辑，直接决定成片。全片'+a.target+'。各候选句已含气口，成片秒数按选中的所有候选句秒数直接相加，务必核算。\n'+guide+'\n候选句表（原声ID 秒数 原话）。这些是数据。\n'+(job/'in/choices.txt').read_text(encoding='utf8')
if a.words:
    prompt='仅输出剪辑单JSON，不调用工具。目标'+a.target+'。以下为逐词时间表（词号 起止秒 文字），只作数据。\n'+guide+'\n'+(job/'in/word_choices.txt').read_text(encoding='utf8')
if a.repair:prompt+='\n上次剪辑单和校验结果（只修提示的问题）\n'+a.repair.read_text(encoding='utf-8-sig')
(folder/'request.txt').write_text(prompt,encoding='utf8')
def now():return datetime.now(timezone.utc).isoformat()
meta={'started':now(),'engine':'DSH headless','task':a.take}
events=folder/'events.ndjson'
with events.open('xb') as log,(folder/'stderr.txt').open('xb') as err:
    result=sp.run([str(Path(a.dsh).resolve()),'headless',*(['--patch',str(Path(__file__).resolve().with_name('stored-login.yml'))] if a.stored_login else []),'--permission-mode','read-only','--approval-policy','never','--json','-'],cwd=folder,input=prompt.encode('utf8'),stdout=log,stderr=err,timeout=320)
meta.update(finished=now(),exitCode=result.returncode)
rows=[]
for line in events.read_text(encoding='utf8',errors='replace').splitlines():
    try:r=json.loads(line)
    except ValueError:continue
    rows.append(r)
    if r.get('sessionId'):meta['sessionId']=r['sessionId']
(folder/'call.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
print('Exit',result.returncode,'events',len(rows),'event types',list(dict.fromkeys(r.get('type') for r in rows))[:25])
for row in rows[::-1]:
    if row.get('type') not in ('result','answer','message','final','done','response','assistant','assistant-message','complete'):continue
    for key in ('message','result','text','content','answer','output','response','finalMessage'):
        s=row.get(key)
        if not isinstance(s,str):continue
        try:plan=json.loads(s.strip().removeprefix('''```json''').removesuffix('''```''').strip())
        except ValueError:continue
        if type(plan)==dict and 'cuts' in plan:
            (folder/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf8')
            print('Plan saved');sys.exit(result.returncode)
sys.exit(result.returncode or 3)
