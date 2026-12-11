from src.assurance.schemas import GovernanceResponse, AssessmentResponse

def validate(raw, mode, sources):
    schema = GovernanceResponse if mode == "governance" else AssessmentResponse
    response = schema.model_validate_json(raw)
    allowed = {x["id"] for x in sources}
    entries = response.claims if mode == "governance" else response.findings
    for entry in entries:
        if not set(entry.source_ids).issubset(allowed): raise ValueError("Unknown source ID")
    return response
