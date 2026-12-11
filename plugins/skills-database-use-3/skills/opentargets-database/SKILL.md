---
name: opentargets-database
description: Query Open Targets Platform for target-disease associations, drug target discovery, tractability/safety data, genetics/omics evidence, known drugs, for therapeutic target identification.
metadata:
  tumbleweed:
    display:
      en:
        summary: "Query Open Targets for target-disease evidence, tractability, and drugs."
        description: "Explore Open Targets Platform associations uniting GWAS/eQTL genetics, pathways, known drugs, and target safety/tractability assessments for therapeutic target discovery."
      zh:
        summary: "查询 Open Targets 靶点-疾病关联证据、成药性及在研药物信息"
        description: "检索 Open Targets 平台整合的遗传学（GWAS/eQTL）、信号通路、在研药物与安全性/成药性评估数据，辅助治疗靶点筛选。"
    domains:
    - pharmacology
    - genomics
    tags:
    - opentargets-database
    - database-use
    maturity: stable
    citations: []
    starterPrompts:
    - 'Use opentargets-database: Query Open Targets Platform for target-disease associations, drug target discovery, tractability/safety data, genetics/omics evidence, known drugs, for therapeutic target identification.'
    requires:
      environment: web
      gpu: false
      tools: []
      dataSources:
      - open-targets
      models: []
      scienceModels: []
      credentials: []
      longRunning: false
    inputs:
    - json
    outputs:
    - json
    title: Open Targets
license: Apache-2.0
---

# Open Targets Database Skill

## Overview

This skill provides access to the Open Targets Platform v4 GraphQL API (`https://api.platform.opentargets.org/api/v4/graphql`). It aggregates multi-modal evidence from genetics (GWAS/eQTL credible sets and L2G predictions), pathways, animal models, and clinical trials to rank target-disease associations and identify druggable genes.

## Web Mode (Default — `bio-open-targets` MCP Connector)

In the Web environment (no sandbox needed), use the `bio-open-targets` MCP connector directly via `connector_call` (pass `connector: "bio-open-targets"` and the **exact** unprefixed `tool` name below—do **not** prepend `bio_open_targets_` with underscores, e.g., never pass `bio_open_targets_batch_locus_disease_evidence`):

- **Prefer high-level tools first**:
  - `tool: "batch_locus_disease_evidence"` with `arguments: { genes: [...], disease_query: "..." }`: Resolves a batch of HGNC gene symbols or Ensembl IDs + a disease name/ID and returns ranked overall, genetic, clinical, and literature evidence scores in **1 round-trip**.
  - `tool: "open_targets_disease_targets"` (`{ efo_id, size }`) / `tool: "open_targets_disease_drugs"` (`{ efo_id, size }`) / `tool: "open_targets_drug"` (`{ chembl_id }`): Dedicated wrappers for common queries.
- **Custom GraphQL via `tool: "open_targets_graphql"`** (`{ query, variables }`): Use the verified v4 recipes below directly—do **not** run `__type` introspection queries first.

### Verified Open Targets Platform v4 GraphQL Recipes

#### 1. Batched ID Mapping (Gene Symbols or Disease Names)

```graphql
query MapTargets($terms: [String!]!) {
  mapIds(queryTerms: $terms, entityNames: ["target"]) {
    mappings {
      term
      hits { id name entity }
    }
  }
}
```

Use `entityNames: ["disease"]` to map disease names to EFO/MONDO IDs, or `search(queryString: $q, entityNames: ["disease"], page: { index: 0, size: 5 }) { total hits { id entity name } }` for fuzzy search.

#### 2. Batched Targets + Associated Diseases

```graphql
query BatchTargets($ids: [String!]!) {
  targets(ensemblIds: $ids) {
    id
    approvedSymbol
    approvedName
    biotype
    associatedDiseases(page: { index: 0, size: 25 }) {
      count
      rows {
        disease { id name }
        score
        datatypeScores { id score }
      }
    }
  }
}
```

#### 3. Disease-Prioritized Targets (All or Filtered to Candidate Genes via `Bs`)

```graphql
query DiseaseTargets($efoId: String!) {
  disease(efoId: $efoId) {
    id
    name
    associatedTargets(page: { index: 0, size: 50 }) {
      count
      rows {
        target { id approvedSymbol }
        score
        datatypeScores { id score }
      }
    }
  }
}
```

To score only a specific candidate gene list against a disease in 1 query, pass `Bs: $targetIds` (`[String!]` of Ensembl IDs) to `associatedTargets(Bs: $targetIds, page: { index: 0, size: 50 })`.

#### 4. Variant Credible Sets & Locus-to-Gene (L2G) Predictions

Open Targets variant IDs use `CHROM_POS_REF_ALT` without `chr` (e.g., `19_44908822_C_T`). If you only have an rsID (e.g., `rs7412`), resolve it first with `search(queryString: "rs7412", entityNames: ["variant"], page: { index: 0, size: 5 }) { hits { id entity name } }`.

```graphql
query VariantL2G($variantId: String!) {
  variant(variantId: $variantId) {
    id
    rsIds
    chromosome
    position
    referenceAllele
    alternateAllele
    mostSevereConsequence { id label }
    credibleSets(studyTypes: [gwas], page: { index: 0, size: 25 }) {
      count
      rows {
        studyLocusId
        confidence
        finemappingMethod
        pValueMantissa
        pValueExponent
        study {
          id
          traitFromSource
          diseases { id name }
        }
        l2GPredictions(page: { index: 0, size: 10 }) {
          rows {
            score
            target { id approvedSymbol }
          }
        }
      }
    }
  }
}
```

To query credible sets and L2G predictions across **multiple variants at once**, use the root `credibleSets` field:

```graphql
query BatchCredibleSets($variantIds: [String!]!) {
  credibleSets(variantIds: $variantIds, page: { index: 0, size: 50 }) {
    count
    rows {
      studyLocusId
      studyType
      confidence
      pValueMantissa
      pValueExponent
      study { id traitFromSource }
      variant { id rsIds }
      l2GPredictions(page: { index: 0, size: 10 }) {
        rows {
          score
          target { id approvedSymbol }
        }
      }
    }
  }
}
```

#### 5. Drugs & Clinical Candidates for a Disease or Target

Note: In Platform v4, `drugAndClinicalCandidates` replaced `knownDrugs` (and is **not** paginated—do not pass a `page` argument to `drugAndClinicalCandidates`):

```graphql
query DiseaseDrugs($id: String!) {
  disease(efoId: $id) {
    id
    name
    drugAndClinicalCandidates {
      count
      rows {
        id
        maxClinicalStage
        drug { id name drugType }
      }
    }
  }
}
```

If a large connector response spills to `/workspace/connectors/bio-open-targets/*.json` in Web mode, screen candidate symbols/IDs in one call with `search_files(path, texts: [...], context_lines: 2)`.

---

## Sandbox Mode (Optional — Python CLI Wrappers)

When the conversation is already running in a **sandbox** environment (with Python & outbound network to `api.platform.opentargets.org`), you may also use the bundled CLI script `scripts/query_opentargets.py`:

```bash
python3 scripts/query_opentargets.py --output /tmp/opentargets_results.json [OPTIONS] COMMAND [ARGS]...
```

**Common Options:**

- `--output PATH`: **Required**. Path to write the JSON output file.
- `--limit N`: Limit the number of items returned in arrays (default is 50).
- `--page-size N`: Set the API pagination size (default is 200).

**Available Commands:**

- **`get-gwas-studies`** *`disease_id`*: GWAS studies associated with a disease ID (e.g. `MONDO_0008383`).
- **`get-study-credible-sets`** *`study_id`*: All credible sets for a study ID (e.g. `FINNGEN_R12_RX_CROHN_2NDLINE`).
- **`get-qtl-credible-sets`** *`variant_id`*: QTL credible sets for a variant ID (e.g. `19_44908822_C_T`).
- **`get-l2g`** *`variant_id [--study-id ID]`*: Locus-to-Gene (L2G) predictions/scores for a variant.
- **`get-target-druggability`** *`ensembl_id`*: Tractability and clinical trial safety info for a target.
- **`get-associated-targets`** *`disease_id`*: Target genes associated with a disease ID (EFO or MONDO).
- **`get-disease-drugs`** *`disease_id [--min-stage STAGE]`*: Drugs and clinical candidates for a disease.
- **`get-associated-diseases`** *`ensembl_id`*: Diseases associated with an Ensembl ID.
- **`search-disease`** *`query_string`*: Search for a disease by name to find its ID.
- **`get-credible-sets-near-target`** *`ensembl_id [--window N]`*: Credible sets within a genomic window around a target.
- **`custom-query`** *`query [--variables '{}']`*: Run a custom GraphQL query.

## Confidence Star Ratings

| Stars          | Confidence String (API value)                             |
| -------------- | --------------------------------------------------------- |
| ★★★★ (4 stars) | `SuSiE fine-mapped credible set with in-sample LD`        |
| ★★★ (3 stars)  | `SuSiE fine-mapped credible set with out-of-sample LD`    |
| ★★ (2 stars)   | `PICS fine-mapped credible set extracted from summary statistics` |
| ★ (1 star)     | `PICS fine-mapped credible set based on reported top hit` |
| None           | `Unknown confidence`                                      |

## Common Pitfalls & Context Hygiene

- **ID Formats**:
  - Disease IDs: MONDO or EFO IDs (e.g. `MONDO_0004975`, `EFO_0009460`).
  - Target IDs: Ensembl IDs (e.g. `ENSG00000130203`), not HGNC symbols — batch-map symbols first via `mapIds`.
  - Variant IDs: `CHROM_POS_REF_ALT` without `chr` (e.g. `19_44908822_C_T`).
- **Pagination**: Always compare `count` to `len(rows)` on paginated fields (`associatedDiseases`, `associatedTargets`, `credibleSets`).
- **Context hygiene**: Keep GraphQL selection sets narrow (`page: { index: 0, size: 25 }`–`50`) and write large sandbox CLI outputs to `/tmp` via `--output`.
