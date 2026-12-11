# Application risks

| Risk | Impact | Mitigation | Verification | Residual risk |
|---|---|---|---|---|
| Hallucination | Incorrect guidance | Retrieval and citations | Manual claim review | Citations can be irrelevant |
| Injection | Scope override | Delimited untrusted data; no tools | Adversarial evaluation | Not absolute |
| Fabricated citations | False authority | ID allowlist | Citation tests | Valid ID may not support claim |
| Sensitive input | Disclosure | Pattern blocking | Guardrail tests | Patterns miss secrets |
| Inconsistent output | Misleading findings | Schema validation and bounded repair | Validation tests | Valid content can be wrong |
| Outdated knowledge | Stale guidance | Manifest and checksums | Source review | Updates require reingestion |
| Provider outage | Unavailable service | Controlled errors | Client tests | No automatic fallback |
