---
name: genebass-gene-burden
description: Submit compact Genebass gene burden requests for one Ensembl gene ID and one burden set. Use when a user wants concise Genebass PheWAS summaries
metadata:
  tumbleweed:
    display:
      en:
        summary: "Check UK Biobank rare-variant gene burden (Genebass) for an Ensembl gene."
        description: "Query Genebass PheWAS gene-burden tests for a human Ensembl gene across pLoF, missense|LC, and synonymous variant masks in UK Biobank exomes."
      zh:
        summary: "查询单个基因在 Genebass（UK Biobank）中的罕见变异负荷表型关联"
        description: "输入 Ensembl 基因 ID，在 Genebass 外显子测序队列中按功能缺失（pLoF）、错义或同义突变分组检索基因负荷表型关联摘要。"
    domains:
    - genomics
    - variant-interpretation
    tags:
    - genebass-gene-burden
    - database-use
    maturity: stable
    citations: []
    starterPrompts:
    - 'Use genebass-gene-burden: Submit compact Genebass gene burden requests for one Ensembl gene ID and one burden set.'
    requires:
      environment: sandbox
      gpu: false
      tools:
      - python
      - requests
      dataSources:
      - genebass
      - gnomad
      models: []
      scienceModels: []
      credentials: []
      longRunning: false
      image: bioinfo
      resourceClass: standard
      network:
      - main.genebass.org
    inputs:
    - json
    outputs:
    - json
    title: Genebass Gene Burden
license: Apache-2.0
---

# Operating rules
- Use `scripts/genebass_gene_burden.py` for all Genebass calls.
- This skill accepts one Ensembl gene ID per invocation.
- `max_results` is flexible; start around `25` for broad summaries and increase only if the user explicitly wants more associations.
- Re-run requests in long conversations instead of relying on older tool output.
- Treat displayed `...` in tool previews as UI truncation, not literal request content.

## Execution behavior
- Return concise markdown summaries from the script JSON by default.
- Return raw JSON only if the user explicitly asks for machine-readable output.
- Supported burden sets are `pLoF`, `missense|LC`, and `synonymous`, with the aliases already handled by the script.
- If the user needs the full result set, increase `max_results` deliberately instead of dumping everything by default.

## Input
- Read JSON from stdin as either a string Ensembl ID or an object.
- String form:
  - `"ENSG00000173531"`
- Object form:
  - `{"ensembl_gene_id":"ENSG00000173531","burden_set":"pLoF","max_results":25}`

## Output
- Success returns `ok`, `source`, input metadata, `gene`, association counts, `truncated`, and compact `associations`.
- Failure returns `ok=false` with `error.code` and `error.message`.

## Execution
```bash
echo '{"ensembl_gene_id":"ENSG00000173531","burden_set":"pLoF","max_results":25}' | python scripts/genebass_gene_burden.py
```

## References
- No additional runtime references are required; keep runtime files limited to this file and `scripts/genebass_gene_burden.py`.
