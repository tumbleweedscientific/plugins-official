---
name: everrouter-medchem-and-sourcing
description: Generate small-molecule analogs/linkers (RiemannMol, GenMol), predict single-step retrosynthesis (RetroChimera), ~60 OpenADMET properties, crystal structure packings (Genarris 3.0 CSP), extract SMILES from structure images, and run free read-only Onepot makeable-space and supplier catalog searches via EverRouter.
license: MIT
metadata:
  tumbleweed:
    display:
      en:
        summary: "Generate analogs, predict ADMET/retrosynthesis, and source via EverRouter."
        description: "Use your EverRouter account for GenMol/RiemannMol analog design, RetroChimera retrosynthesis, ~60 OpenADMET properties, crystal packing, structure OCR, and free vendor sourcing."
      zh:
        summary: "使用 EverRouter 开展衍生分子生成、逆合成、ADMET 预测与免费查价"
        description: "借助个人 EverRouter 账户生成类似物与连接臂、预测单步逆合成路线与近 60 项 ADMET 性质、解析晶体堆积与分子图谱，并免费查询可合成化合物库存。"
    title: EverRouter MedChem, Retrosynthesis & Sourcing
    domains:
      - cheminformatics
      - medicinal-chemistry
      - admet
    tags:
      - genmol
      - riemannmol
      - retrosynthesis
      - openadmet
      - csp
      - image-to-smiles
      - onepot
      - sourcing
    maturity: beta
    citations: []
    starterPrompts:
      - Predict single-step retrosynthetic routes and OpenADMET properties for my lead SMILES via EverRouter
      - Design 10 linkers between two fragment SMILES with GenMol and check makeable analogs in Onepot
      - Extract SMILES from this chemical structure image and search commercial supplier pricing (read-only)
    requires:
      environment: web
      gpu: false
      tools: []
      dataSources:
        - everrouter
      models: []
      scienceModels: []
      credentials:
        - everrouter
      connectors:
        - everrouter
      longRunning: true
    inputs:
      - smiles
      - sdf
      - png
      - json
    outputs:
      - smiles
      - json
---

# EverRouter Medicinal Chemistry, Retrosynthesis, CSP & Read-Only Sourcing

Use the `everrouter` MCP connector (`connector_call`) for small-molecule generative design, retrosynthesis, broad ADMET profiling, crystal structure prediction, structure OCR, and free read-only makeable-chemistry / supplier lookups.

## Available Capabilities in This Workflow (13 endpoints)

- **Paid medicinal chemistry & CMC (`everrouter_submit`, approval-gated)**:
  - `generate-analogs` ($0.02 first 10 + $0.01/extra): RiemannMol analog sampling around a seed SMILES.
  - `genmol-linker-design`, `genmol-motif-extension`, `genmol-random`, `genmol-scaffold-decoration`, `genmol-superstructure-generation` ($0.05 first 10 + $0.02/extra): structured GenMol small-molecule generation modes.
  - `retrosynthesis` ($0.02/molecule, max 50 SMILES): RetroChimera ranked single-step reactant predictions.
  - `admet-predict` ($0.02 first 5 + $0.005/extra, **sync**): OpenADMET ~60 ADMET and physicochemical endpoints.
  - `crystal-structure-predict` (**$0.20 `lite` vs. $5.00 `production`**): Genarris 3.0 single-component crystal packing prediction. Always start with `options.mode: "lite"` unless the user explicitly requests and approves the $5.00 production tier.
  - `image-to-smiles` ($0.01/run, **sync**): chemistry OCR from base64/data-URL image (<= 2 MB) or public image URL.
- **Free read-only wet-lab sourcing (`everrouter_sourcing`, $0.00, no approval prompt)**:
  - `onepot-search`: search Onepot makeable chemistry space by `smiles_list` for priced analogs, synthetic/supplier risks, and decomposition metadata.
  - `onepot-space-sample`: sample makeable molecules from Onepot CORE space.
  - `supplier-api`: look up commercial listings (default `medkoo`) by name, CAS, catalog number, or SMILES (`q` >= 2 chars).

## Guardrails

1. **Read-only sourcing only**: Commercial synthesis order placement (`onepot-order`) is intentionally disabled in the sidecar. Present sourcing results and pricing as informational lookups only; never claim an order was placed.
2. **Use `everrouter_sourcing` for free lookups and `everrouter_submit` for paid compute**: Always run `everrouter_describe` and `everrouter_plan` before any paid submit so variable pricing (batch size or CSP `lite` vs. `production`) is transparent before approval.
3. **Sync vs. async handling**: `admet-predict` and `image-to-smiles` return results directly from `everrouter_submit`; all other compute endpoints return a `job_id` to poll with `everrouter_status` and fetch with `everrouter_results`.
4. **Databases stay on native gateway connectors**: Use Tumbleweed's built-in ChEMBL/PubChem/ZINC/SureChEMBL connectors for database queries and Sandbox RDKit for local descriptors/fingerprints.
5. **Cite DOIs**: Include returned DOIs (e.g. OpenADMET, GenMol, RiemannMol) for every endpoint actually executed.
