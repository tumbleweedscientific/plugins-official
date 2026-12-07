---
name: ncbi-datasets
description: Submit compact NCBI Datasets v2 requests for assembly, genome, taxonomy, and related metadata endpoints. Use when a user wants concise NCBI Datasets summaries; save raw JSON or text only on request.
metadata:
  tumbleweed:
    display:
      en:
        summary: "Fetch genome assemblies, gene packages, and taxonomy from NCBI Datasets."
        description: "Query NCBI Datasets v2 endpoints for reference genome assembly metrics, taxon hierarchies, and structured gene/genome metadata."
      zh:
        summary: "从 NCBI Datasets 获取参考基因组组装质量、基因与物种分类元数据"
        description: "通过 NCBI Datasets v2 接口查询参考基因组组装指标、物种分类体系及结构化基因集数据摘要。"
    domains:
    - genomics
    tags:
    - ncbi-datasets
    - database-use
    maturity: stable
    citations: []
    starterPrompts:
    - 'Use ncbi-datasets: Submit compact NCBI Datasets v2 requests for assembly, genome, taxonomy, and related metadata endpoints.'
    requires:
      environment: sandbox
      gpu: false
      tools:
      - python
      - requests
      dataSources:
      - ncbi-datasets
      models: []
      scienceModels: []
      credentials: []
      longRunning: false
      image: bioinfo
      resourceClass: standard
      network:
      - api.ncbi.nlm.nih.gov
    inputs:
    - json
    outputs:
    - json
    title: NCBI Datasets
license: Apache-2.0
---

# Operating rules
- Use `scripts/ncbi_datasets.py` for all Datasets v2 calls in this package.
- Use explicit REST `path` values relative to `https://api.ncbi.nlm.nih.gov/datasets/v2`.
- Prefer targeted metadata paths instead of broad unfiltered pulls.
- Re-run requests in long conversations instead of relying on older tool output.
- Treat displayed `...` in tool previews as UI truncation, not literal request content.

## Execution behavior
- Return concise markdown summaries from the script output by default.
- Return raw JSON or text only if the user explicitly asks for machine-readable output.
- Prefer targeted endpoint calls instead of broad unfiltered dumps.
- If the user needs the full raw response, set `save_raw=true` and report the saved file path.

## Input
- Read one JSON object from stdin.
- Required field: `path`
- Optional fields: `params`, `record_path`, `response_format`, `max_items`, `max_depth`, `timeout_sec`, `save_raw`, `raw_output_path`
- Common Datasets patterns:
  - `{"path":"genome/taxon/9606/dataset_report","params":{"page_size":10},"record_path":"reports","max_items":10}`
  - `{"path":"genome/accession/GCF_000001405.40/dataset_report"}`
  - `{"path":"taxonomy/taxon/9606"}`

## Output
- Success returns `ok`, `source`, path metadata, and either compact `records`, a compact `summary`, or `text_head`.
- Use `raw_output_path` when `save_raw=true`.
- Failure returns `ok=false` with `error.code` and `error.message`.

## Execution
```bash
echo '{"path":"genome/taxon/9606/dataset_report","params":{"page_size":10},"record_path":"reports","max_items":10}' | python scripts/ncbi_datasets.py
```

## References
- No additional runtime references are required; keep runtime files limited to this file and `scripts/ncbi_datasets.py`.
