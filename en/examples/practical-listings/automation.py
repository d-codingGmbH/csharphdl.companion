"""One deterministic, source-guarded repair example; no external AI provider."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from check import EXAMPLES,WORK,job,native,stimuli,synthesis
from formal import model,solve


def digest(text): return hashlib.sha256(text.encode()).hexdigest()


@dataclass(frozen=True)
class Plan:
    preimage: str
    postimage: str
    before: str
    after: str


def preview(text):
    before,after='Hw.U<W8>(254)','Hw.U<W8>(255)'
    if text.count(before)!=1:raise ValueError('No unique repair site')
    return Plan(digest(text),digest(text.replace(before,after)),before,after)


def apply(path,plan):
    text=Path(path).read_text()
    if digest(text)==plan.postimage:return 'already-applied'
    if digest(text)!=plan.preimage:raise ValueError('Source changed after preview')
    if text.count(plan.before)!=1:raise ValueError('Repair site changed')
    result=text.replace(plan.before,plan.after)
    if digest(result)!=plan.postimage:raise ValueError('Unexpected patch result')
    temporary=Path(path).with_suffix('.pending')
    temporary.write_text(result);temporary.replace(path)
    return 'applied'


def qualify(dotnet,tools):
    folder=WORK/'repair';folder.mkdir(exist_ok=True)
    path=folder/'Hardware.cs';original=(EXAMPLES/'measurement-station/Hardware.cs').read_text()
    defective=original.replace('Hw.U<W8>(255)','Hw.U<W8>(254)')
    path.write_text(defective)
    source=path.relative_to(EXAMPLES).as_posix()
    config=job(source,'Book.LP01.Hardware');config['stimuli']=stimuli()
    failure=native(dotnet,'automation-before',config,2)
    plan=preview(defective)
    # A human edit invalidates the proposal; rejection must preserve that edit.
    changed=defective+'\n// independent edit\n';path.write_text(changed)
    try:apply(path,plan)
    except ValueError:pass
    else:raise RuntimeError('Stale proposal overwrote changed source')
    if path.read_text()!=changed:raise RuntimeError('Rejected proposal changed source')
    path.write_text(defective)
    if apply(path,plan)!='applied' or apply(path,plan)!='already-applied':raise RuntimeError('Apply is not idempotent')
    if path.read_text()!=original:raise RuntimeError('Repair differed from reviewed target')
    config['export']=str(WORK/'automation-after')
    result=native(dotnet,'automation-after',config)
    if not result['result']['coverage']['complete']:raise RuntimeError('Repair passed without activation')
    synthesis(tools,WORK/'automation-after')
    smt=model(tools,WORK/'automation-after','automation-after')
    proof=[solve(tools,'automation-bmc',smt),solve(tools,'automation-induction',smt,['-i'])]
    return dict(plan=plan.__dict__,failure=failure,checks=result['result']['checks'],coverage=result['result']['coverage'],proof=proof,stalePlanRejected=True,rejectedSourcePreserved=True,duplicateApply='already-applied',deviceActions=0,externalAIProvider=False,policy='one reviewed deterministic constant repair in an isolated book fixture')
