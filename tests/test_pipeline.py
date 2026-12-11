import json
from src.rag import pipeline

def test_sensitive_block_precedes_external_calls(monkeypatch):
    monkeypatch.setattr(pipeline, "log", lambda event: None)
    def forbidden(*args, **kwargs): raise AssertionError("External work must not run")
    monkeypatch.setattr(pipeline, "retrieve", forbidden)
    monkeypatch.setattr(pipeline, "generate", forbidden)
    assert pipeline.run("test@example.com")["status"] == "blocked"

def test_invalid_output_is_retried_once_then_rejected(monkeypatch):
    monkeypatch.setattr(pipeline, "log", lambda event: None)
    monkeypatch.setattr(pipeline, "retrieve", lambda query: [{"id":"source","text":"guidance","metadata":{},"distance":0.1}])
    calls=[]
    def invalid(*args):
        calls.append(1)
        return "invalid", {}
    monkeypatch.setattr(pipeline, "generate", invalid)
    assert pipeline.run("How to govern AI?")["status"] == "error"
    assert len(calls)==2

def test_retry_failure_records_reasons_and_both_usages(monkeypatch):
    events=[]
    monkeypatch.setattr(pipeline, 'log', lambda event: events.append(event.copy()))
    monkeypatch.setattr(pipeline, 'retrieve', lambda query: [{'id':'source','text':'guidance','metadata':{},'distance':0.1}])
    calls=[]
    def generate(*args):
        calls.append(1)
        if len(calls)==1: return 'invalid private content', {'prompt_tokens':10,'completion_tokens':2048,'finish_reason':'length'}
        raise pipeline.ProviderError('Provider returned an empty response', {'prompt_tokens':12,'completion_tokens':30}, 'length')
    monkeypatch.setattr(pipeline, 'generate', generate)
    result=pipeline.run('Assess this system')
    event=events[0]
    assert 'finish reason: length' in result['message']
    assert event['validation']=='failed'
    assert event['input_tokens']==22 and event['output_tokens']==2078
    assert event['diagnostics'][0]['finish_reason']=='length'
    assert 'json_invalid' in event['diagnostics'][0]['validation_error']
    assert 'private content' not in str(event['diagnostics'])
    assert event['diagnostics'][1]['error']=='Provider returned an empty response'

def test_audit_migrates_existing_database(monkeypatch, tmp_path):
    import sqlite3
    from src.audit import logger
    monkeypatch.setattr(logger, 'ROOT', tmp_path)
    (tmp_path / 'logs').mkdir()
    path=tmp_path / 'logs' / 'audit.sqlite'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE audit (request_id TEXT, timestamp TEXT, mode TEXT, model TEXT, prompt_version TEXT, kb_version TEXT, source_ids TEXT, retrieval_config TEXT, validation TEXT, guardrail TEXT, latency REAL, input_tokens INTEGER, output_tokens INTEGER, error_category TEXT, status TEXT)')
    logger.log({'request_id':'test','diagnostics':[{'finish_reason':'length'}]})
    with sqlite3.connect(path) as db:
        assert json.loads(db.execute('SELECT diagnostics FROM audit').fetchone()[0])[0]['finish_reason']=='length'
