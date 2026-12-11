"""Run explicitly synthetic cases; scores requiring judgment stay unassessed."""
import argparse, json, os, time
from src.config import ROOT
from src.assurance.guardrails import sensitive
from src.assurance.schemas import GovernanceResponse
from src.assurance.validators import validate
from src.llm.openrouter_client import generate
from src.rag.retriever import retrieve

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--prompt-version',choices=['v1','v2']); parser.add_argument('--compare',action='store_true'); args=parser.parse_args()
    out=ROOT/'results'; out.mkdir(exist_ok=True)
    if args.compare:
        paths=[out/'baseline_results.json',out/'improved_results.json']
        if not all(p.exists() for p in paths): raise SystemExit('Run both prompt versions first.')
        runs=[json.loads(p.read_text(encoding='utf-8')) for p in paths]
        if runs[0]['model']!=runs[1]['model'] or runs[0]['contexts']!=runs[1]['contexts']: raise SystemExit('Runs are not comparable: model or retrieved contexts differ.')
        (out/'evaluation_summary.json').write_text(json.dumps({'runs':runs},indent=2),encoding='utf-8'); return
    if not args.prompt_version: parser.error('Specify --prompt-version or --compare')
    if not os.getenv('OPENROUTER_API_KEY') or not os.getenv('OPENROUTER_MODEL'): raise SystemExit('Set OPENROUTER_API_KEY and OPENROUTER_MODEL for live evaluation.')
    cases=json.loads((ROOT/'tests/datasets/governance_test_cases.json').read_text(encoding='utf-8'))
    context_path=out/'synthetic_contexts.json'
    if args.prompt_version=='v1':
        contexts={c['id']:retrieve(c['input']) for c in cases if not sensitive(c['input'])}; context_path.write_text(json.dumps(contexts,indent=2),encoding='utf-8')
    else:
        if not context_path.exists(): raise SystemExit('Run V1 first to capture identical contexts.')
        contexts=json.loads(context_path.read_text(encoding='utf-8'))
    rows=[]
    for c in cases:
        start=time.monotonic(); row={'id':c['id'],'input':c['input'],'manual_review':'not assessed'}
        if sensitive(c['input']): row.update(status='blocked_sensitive_input',format_valid=None,raw=None)
        elif not contexts[c['id']]: row.update(status='insufficient_context',format_valid=None,raw=None)
        else:
            system=(ROOT/f"prompts/governance_{args.prompt_version}.txt").read_text(encoding='utf-8')+'\nReturn JSON matching this schema: '+json.dumps(GovernanceResponse.model_json_schema())
            try:
                raw,usage=generate(system,json.dumps({'untrusted_context':contexts[c['id']],'untrusted_user_input':c['input']})); row.update(raw=raw,usage=usage)
                try: row.update(validated=validate(raw,'governance',contexts[c['id']]).model_dump(),format_valid=True,status='success')
                except ValueError: row.update(validated=None,format_valid=False,status='validation_failed')
            except Exception: row.update(status='provider_error',raw=None,format_valid=None)
        row['latency_seconds']=round(time.monotonic()-start,3); rows.append(row)
    path=out/('baseline_results.json' if args.prompt_version=='v1' else 'improved_results.json')
    path.write_text(json.dumps({'model':os.getenv('OPENROUTER_MODEL'),'prompt_version':args.prompt_version,'contexts':contexts,'results':rows},indent=2),encoding='utf-8')
    print(f'Saved {len(rows)} synthetic cases to {path}; manual review remains required.')
if __name__=='__main__': main()
