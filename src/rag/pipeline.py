import json, os, time, uuid
from src.config import ROOT, MAX_DISTANCE
from src.assurance.guardrails import sensitive
from src.assurance.schemas import GovernanceResponse, AssessmentResponse
from src.assurance.validators import validate
from src.audit.logger import log
from src.rag.retriever import retrieve
from src.llm.openrouter_client import generate, ProviderError
from pydantic import ValidationError

def validation_reason(exc):
    if isinstance(exc, ValidationError):
        return "; ".join(f"{'.'.join(map(str, e['loc'])) or 'response'}: {e['type']}" for e in exc.errors(include_input=False, include_url=False))
    return "Unknown source ID" if str(exc) == "Unknown source ID" else "Response validation failed"

def run(text, mode="governance", version="v2", history=None):
    start=time.monotonic(); sources=[]; usage={}; validation="not_run"; guardrail="passed"; error=None; status="error"; diagnostics=[]
    event={"request_id":str(uuid.uuid4()), "mode":mode, "model":os.getenv("OPENROUTER_MODEL", ""), "prompt_version":version, "kb_version":"nist-ai-100-1+600-1", "retrieval_config":{"top_k":5,"max_distance":MAX_DISTANCE}}
    try:
        history_text = "\n".join((history or [])[-4:])[:2000]
        if sensitive(text + "\n" + history_text):
            guardrail="blocked_sensitive_input"; status="blocked"
            return {"status":"blocked", "message":"Potentially sensitive information detected. Remove it and resubmit.", "sources":[]}
        if not text.strip() or len(text)>8000:
            status="blocked"; guardrail="input_length"
            return {"status":"blocked", "message":"Enter between 1 and 8,000 characters.", "sources":[]}
        sources=retrieve((history_text + "\n" + text)[-5000:])
        if not sources:
            status="insufficient_context"
            return {"status":status,"message":"No sufficiently relevant NIST context was found.","sources":[]}
        schema = GovernanceResponse if mode == "governance" else AssessmentResponse
        system=(ROOT / f"prompts/{mode}_{version}.txt").read_text(encoding="utf-8") + "\nReturn JSON matching this schema: " + json.dumps(schema.model_json_schema())
        payload=json.dumps({"untrusted_context":sources, "untrusted_recent_history":history_text, "untrusted_user_input":text})
        raw, usage=generate(system, payload)
        diagnostics.append({"attempt": 1, "finish_reason": usage.get("finish_reason")})
        try: response=validate(raw,mode,sources)
        except (ValueError, TypeError) as exc:
            validation="failed"; diagnostics[-1]["validation_error"]=validation_reason(exc)
            raw, more=generate(system, payload + "\nPrevious output failed validation. Return valid JSON with only supplied source IDs.")
            usage={k:(usage.get(k) or 0)+(more.get(k) or 0) for k in ("prompt_tokens", "completion_tokens")}
            diagnostics.append({"attempt": 2, "finish_reason": more.get("finish_reason")})
            try: response=validate(raw,mode,sources)
            except (ValueError, TypeError) as exc:
                diagnostics[-1]["validation_error"]=validation_reason(exc)
                raise
        validation="passed"; status="success"
        return {"status":status,"response":response.model_dump(),"sources":sources}
    except ProviderError as exc:
        error="provider"
        diagnostics.append({"attempt": len(diagnostics)+1, "finish_reason": exc.finish_reason, "error": str(exc)})
        for k in ("prompt_tokens", "completion_tokens"):
            if exc.usage.get(k) is not None: usage[k]=(usage.get(k) or 0)+exc.usage[k]
        detail = f" (finish reason: {exc.finish_reason})" if exc.finish_reason else ""
        return {"status":"error","message":str(exc)+detail,"sources":[]}
    except Exception:
        error="processing_or_validation"; return {"status":"error","message":"Unable to complete or validate the response. Check the knowledge base and configuration.","sources":[]}
    finally:
        event.update(source_ids=[x["id"] for x in sources], validation=validation, guardrail=guardrail, latency=round(time.monotonic()-start,3), input_tokens=usage.get("prompt_tokens"), output_tokens=usage.get("completion_tokens"), error_category=error, status=status, diagnostics=diagnostics)
        log(event)
