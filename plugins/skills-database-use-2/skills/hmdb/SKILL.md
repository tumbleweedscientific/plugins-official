---
name: hmdb
description: Submit compact HMDB search requests for metabolites, proteins, diseases, and pathways. Use when a user wants concise HMDB summaries
metadata:
  tumbleweed:
    display:
      en:
        summary: "Search the Human Metabolome Database (HMDB) for metabolites and pathways."
        description: "Look up human endogenous and exogenous metabolites, chemical structures, associated enzymes/proteins, diseases, and metabolic pathways in HMDB."
      zh:
        summary: "检索人类代谢组数据库（HMDB）代谢物、关联蛋白、疾病与代谢通路"
        description: "按分类关键词检索 HMDB 中人类内源性及外源性小分子代谢物信息、相关酶蛋白、临床疾病关联及生化代谢通路摘要。"
    domains:
    - metabolomics
    tags:
    - hmdb
    - database-use
    maturity: stable
    citations: []
    starterPrompts:
    - 'Use hmdb: Submit compact HMDB search requests for metabolites, proteins, diseases, and pathways.'
    requires:
      environment: sandbox
      gpu: false
      tools:
      - python
      - requests
      dataSources:
      - hmdb
      models: []
      scienceModels: []
      credentials: []
      longRunning: false
      image: bioinfo
      resourceClass: standard
      network: []
    inputs:
    - json
    outputs:
    - json
    title: HMDB
license: Apache-2.0
---

# Operating rules
- Use `scripts/rest_request.py` for all HMDB calls.
- Use `base_url=https://hmdb.ca`.
- Search endpoints are better with `per_page=10` and `max_items=10`.
- Keep category-specific requests narrow instead of broad searches across multiple categories at once.
- Re-run requests in long conversations instead of relying on older tool output.
- Treat displayed `...` in tool previews as UI truncation, not literal request content.

## Execution behavior
- Return concise markdown summaries from the script JSON by default.
- Prefer `unearth/q` with explicit `query`, `category`, and `format=json`.
- If the user needs the full payload, set `save_raw=true` and report the saved file path.

## Input
- Read one JSON object from stdin.
- Required fields: `base_url`, `path`
- Optional fields: `method`, `params`, `headers`, `json_body`, `form_body`, `record_path`, `response_format`, `max_items`, `max_depth`, `timeout_sec`, `save_raw`, `raw_output_path`
- Common HMDB patterns:
  - `{"base_url":"https://hmdb.ca","path":"unearth/q","params":{"query":"serotonin","category":"metabolites","format":"json","per_page":10},"record_path":"metabolites","max_items":10}`
  - `{"base_url":"https://hmdb.ca","path":"unearth/q","params":{"query":"glycolysis","category":"pathways","format":"json","per_page":10},"max_items":10}`

## Output
- Success returns `ok`, `source`, `path`, `method`, `status_code`, `warnings`, and either compact `records` or a compact `summary`.
- Use `raw_output_path` when `save_raw=true`.
- Failure returns `ok=false` with `error.code` and `error.message`.

## Execution
```bash
echo '{"base_url":"https://hmdb.ca","path":"unearth/q","params":{"query":"serotonin","category":"metabolites","format":"json","per_page":10},"record_path":"metabolites","max_items":10}' | python scripts/rest_request.py
```

## References
- No additional runtime references are required; keep runtime files limited to this file and `scripts/rest_request.py`.
