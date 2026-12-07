---
name: bgee
description: Submit compact Bgee SPARQL requests for healthy wild-type expression metadata and ontology-aware lookup patterns. Use when a user wants concise Bgee summaries; save raw results only on request.
metadata:
  tumbleweed:
    display:
      en:
        summary: "Query normal wild-type tissue expression across species in Bgee."
        description: "Run targeted Bgee SPARQL lookups by anatomy ontology or species to retrieve curated healthy baseline gene expression metadata across organisms."
      zh:
        summary: "查询 Bgee 多物种健康野生型组织与细胞本体基线基因表达"
        description: "通过解剖本体与物种条件检索 Bgee 数据库，获取经过人工整理的多物种正常野生型组织基因表达基线元数据。"
    domains:
    - transcriptomics
    - genomics
    tags:
    - bgee
    - database-use
    maturity: stable
    citations: []
    starterPrompts:
    - 'Use bgee: Submit compact Bgee SPARQL requests for healthy wild-type expression metadata and ontology-aware lookup patterns.'
    requires:
      environment: sandbox
      gpu: false
      tools:
      - python
      - requests
      dataSources:
      - bgee
      models: []
      scienceModels: []
      credentials: []
      longRunning: false
      image: bioinfo
      resourceClass: standard
      network:
      - www.bgee.org
    inputs:
    - json
    outputs:
    - json
    title: Bgee
license: Apache-2.0
---

# Operating rules
- Use `scripts/sparql_request.py` for all Bgee SPARQL work.
- Start with small `SELECT` or `ASK` queries and add `LIMIT` early.
- Prefer ontology-aware, healthy wild-type expression questions over broad triple dumps.
- Use `query_path` for longer SPARQL documents instead of pasting large inline queries.
- Re-run requests in long conversations instead of relying on older tool output.

## Execution behavior
- Return concise markdown summaries from the SPARQL JSON by default.
- Return raw results only if the user explicitly asks for machine-readable output.
- Default to JSON result format unless the user explicitly asks for text output.

## Input
- Read one JSON object from stdin.
- Required field: `query` or `query_path`
- Optional fields: `method`, `params`, `response_format`, `max_items`, `max_depth`, `timeout_sec`, `save_raw`, `raw_output_path`
- Common Bgee patterns:
  - `{"query":"ASK {}"}`
  - `{"query":"SELECT * WHERE { ?s ?p ?o } LIMIT 3","max_items":3}`

## Output
- Success returns `ok`, `source`, a compact `summary`, and `raw_output_path` when `save_raw=true`.
- Failure returns `ok=false` with `error.code` such as `invalid_json`, `invalid_input`, `network_error`, or `invalid_response`.

## Execution
```bash
echo '{"query":"ASK {}"}' | python scripts/sparql_request.py
```

## References
- No additional runtime references are required; keep runtime files limited to this file and `scripts/sparql_request.py`.
