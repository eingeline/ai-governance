# GovernAI

A preliminary NIST AI governance assistant for auditors and developers. The NIST AI RMF is voluntary, not automatically legally binding. This tool does not cover all US laws, provide legal advice, or certify compliance. A human auditor must verify all findings.

## Setup

Python 3.11, network access, and a configured OpenRouter account are needed. No GPU or local generative model is used.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` in `.env` to an available model; no model or paid fallback is selected automatically. Check model availability and free-tier terms with OpenRouter. Never commit `.env`.

```powershell
python -m scripts.download_documents
python -m scripts.ingest_documents
streamlit run app.py
python -m pytest -q
```

The first ingestion downloads the embedding model. `python -m scripts.ingest_documents --rebuild` explicitly rebuilds the index. PDFs are downloaded only from the NIST allowlist; the manifest records their checksums. The Playbook is not indexed.

## Architecture

```mermaid
flowchart LR
 A[Official NIST PDFs] --> B[Page extraction and token chunks]
 B --> C[CPU embeddings and persistent Chroma]
 U[User] --> G[Sensitive input screening]
 G --> R[Retrieve source chunks]
 C --> R
 R --> L[OpenRouter]
 L --> V[Schema and citation validation]
 V --> H[Human review]
 V --> S[Sanitized SQLite audit]
```

Cosine distance is a retrieval relevance indicator, not confidence. The default threshold is provisional and requires calibration on real relevant and irrelevant queries. Citation ID validation does not establish claim groundedness. Pattern screening and prompt injection defenses are incomplete. Descriptions are self-reported, missing controls are not proof of failure, and priorities are preliminary judgments. Do not enter private information. SQLite stores metadata only; conversations remain in the browser session.

## Evaluation

Prompt V2 is an unproven candidate. No live evaluation results are bundled. The evaluation dashboard has an empty state until actual results are saved. Assess correctness, faithfulness, citation groundedness, abstention, recommendations and injection resistance manually. Live testing requires an explicit OpenRouter configuration.

## Limitations

The system cannot verify controls, determine law, guarantee safe prompt handling, or ensure that sources entail every claim. NIST guidance can change. Check source dates and independently verify all findings.

Run synthetic prompt evaluation only after configuring a model and initializing the index:

```powershell
python -m scripts.run_evaluation --prompt-version v1
python -m scripts.run_evaluation --prompt-version v2
python -m scripts.run_evaluation --compare
```

The runner saves synthetic raw responses and validated output under `results/`, and reuses V1 retrieval results for V2. Manual assessment is still required. The current runner is a partial evaluation implementation: it does not yet implement all requested scenarios, controlled repair comparison, manual scoring UI, or complete statistical reports.
