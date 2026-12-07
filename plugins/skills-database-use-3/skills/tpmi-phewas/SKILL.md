---
name: tpmi-phewas
description: Fetch compact TPMI PheWAS summaries for single variants by accepting rsID, GRCh37, or GRCh38 input and resolving to the required GRCh38 query. Use when a user wants concise TPMI association results for one variant
metadata:
  tumbleweed:
    display:
      en:
        summary: "Look up Taiwan Precision Medicine Initiative (TPMI) PheWAS for a variant."
        description: "Accept an rsID or GRCh37/GRCh38 coordinate and query Taiwan Precision Medicine Initiative (TPMI) phenome-wide variant-trait associations."
      zh:
        summary: "查询单个基因变异在台湾精准医学队列（TPMI）的表型关联结果"
        description: "输入 rsID、GRCh37 或 GRCh38 变异坐标，检索台湾精准医学计划（TPMI）人群队列中的全表型关联统计摘要。"
    domains:
    - genomics
    - variant-interpretation
    tags:
    - tpmi-phewas
    - database-use
    maturity: stable
    citations: []
    starterPrompts:
    - 'Use tpmi-phewas: Fetch compact TPMI PheWAS summaries for single variants by accepting rsID, GRCh37, or GRCh38 input and resolving to the required GRCh38 query.'
    requires:
      environment: sandbox
      gpu: false
      tools:
      - python
      - requests
      dataSources:
      - tpmi
      models: []
      scienceModels: []
      credentials: []
      longRunning: false
      image: bioinfo
      resourceClass: standard
      network:
      - grch37.rest.ensembl.org
      - pheweb.ibms.sinica.edu.tw
      - rest.ensembl.org
    inputs:
    - json
    outputs:
    - json
    title: TPMI PheWAS
license: Apache-2.0
---

# Operating rules
- Use `scripts/tpmi_phewas.py` for all TPMI PheWAS lookups.
- Accept exactly one of `rsid`, `grch37`, `grch38`, or `variant`; resolve to the canonical GRCh38 `chr:pos-ref-alt` query before calling TPMI.
- The script accepts `max_results`; start with `max_results=10` and only increase it if the first slice is insufficient.
- Re-run the lookup in long conversations instead of relying on older tool output.
- Treat displayed `...` in tool previews as UI truncation, not literal request content.
- If the user needs the full association payload, set `save_raw=true` and report `raw_output_path` instead of pasting large arrays into chat.

## Execution behavior
- Return concise markdown summaries from the script JSON by default.
- Return the JSON verbatim only if the user explicitly asks for machine-readable output.
- Surface the canonical queried variant, total association count, and whether the results were truncated.
- Increase `max_results` gradually instead of asking for large association dumps in one call.

## Input
- Read one JSON object from stdin, or a single JSON string containing the variant.
- Required input: exactly one of `rsid`, `grch37`, `grch38`, or `variant`
- Optional fields: `max_results`, `save_raw`, `raw_output_path`, `timeout_sec`
- Common patterns:
  - `{"grch38":"6:160540105-T-C","max_results":10}`
  - `{"grch37":"6:162447146-T-C","max_results":10}`
  - `{"rsid":"rs9273363","max_results":10}`
  - `{"variant":"6:160540105:T:C","max_results":25,"save_raw":true}`

## Output
- Success returns `ok`, `source`, `input`, `query_variant`, `max_results_applied`, `association_count`, `association_count_total`, `truncated`, `associations`, `variant`, `variant_url`, `raw_output_path`, and `warnings`.
- Use `raw_output_path` when `save_raw=true`.
- Failure returns `ok=false` with `error.code` and `error.message`.

## Execution
```bash
echo '{"grch38":"6:160540105-T-C","max_results":10}' | python scripts/tpmi_phewas.py
```

## References
- No additional runtime references are required; keep runtime files limited to this file and `scripts/tpmi_phewas.py`.
