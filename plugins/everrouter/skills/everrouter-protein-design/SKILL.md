---
name: everrouter-protein-design
description: Run hosted protein folding, equilibrium conformational ensemble sampling (BioEmu2), restraint-guided co-folding (Chai-1, ESMFold2, Boltz-2, OpenFold3), and all-atom binder/sequence design (RFdiffusion3, LigandMPNN, BoltzGen, RFD4-Proteina) through the user's BYOK EverRouter connector.
license: MIT
metadata:
  tumbleweed:
    display:
      en:
        summary: "Run cloud BioEmu2 ensembles, co-folding, and binder design via EverRouter."
        description: "Access BioEmu2 conformational ensembles, Chai-1/ESMFold2/Boltz-2/OpenFold3 co-folding, and RFdiffusion3/LigandMPNN/BoltzGen protein design through your personal EverRouter account."
      zh:
        summary: "用 EverRouter 运行构象采样、复合物折叠与蛋白设计"
        description: "接入个人 EverRouter 账户运行蛋白平衡态构象采样（BioEmu2）、带约束多模态复合物预测（Chai-1/Boltz-2/OpenFold3）以及全原子骨架与结合蛋白设计。"
    title: EverRouter Protein Folding & Design
    domains:
      - structural-biology
      - protein-design
    tags:
      - bioemu2
      - chai-1
      - esmfold2
      - boltz-2
      - boltzgen
      - rfdiffusion3
      - ligandmpnn
      - rfd4
      - protein-design
    maturity: beta
    citations: []
    starterPrompts:
      - Sample an equilibrium conformational ensemble for PDB 1AKE with BioEmu2 via EverRouter
      - Co-fold my protein sequence and ligand SMILES with pocket restraints using Chai-1 on EverRouter
      - Design 4 soluble ligand-aware sequences for my workspace complex PDB using LigandMPNN on EverRouter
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
      - fasta
      - pdb
      - mmcif
      - smiles
      - json
    outputs:
      - mmcif
      - pdb
      - fasta
      - csv
      - json
---

# EverRouter Protein Folding, Ensembles & All-Atom Design

Use the `everrouter` MCP connector (`connector_call`) to run hosted biomolecular structure prediction, conformational ensemble sampling, and binder/sequence design billed to the user's personal EverRouter credit balance.

## Available Capabilities in This Workflow (10 endpoints)

- **Structure & ensemble prediction**:
  - `compute-bioemu2` ($0.30/run): structure prediction (`mode="structure"`), equilibrium ensemble (`mode="equilibrium"`), or trajectory rollout from `pdb_id` or `system_yaml`.
  - `compute-chai` ($0.10/run): multi-modal co-folding (`protein`/`rna`/`dna`/`ligand`) with optional pocket or contact `restraints`.
  - `compute-esmfold` ($0.10/run): fast all-atom folding supporting non-canonical residues and `covalent_bonds`.
  - `compute-boltz` ($0.10/run): Boltz-2 co-folding + optional ligand binding affinity from `yaml` (leave `extra_args` empty).
  - `compute-openfold3` ($0.10/run): AlphaFold3-style complex prediction (prefer `compute-boltz` or `compute-chai` when speed matters).
- **All-atom backbone, binder & sequence design**:
  - `compute-boltzgen` ($0.30 first + $0.03/extra): end-to-end generative binder design from `spec_yaml` + `target_cif` (or `target_sequence`).
  - `compute-rfdiffusion3` ($0.20 first + $0.01/extra): unconditional or target-conditioned all-atom backbone generation.
  - `compute-ligandmpnn` ($0.10 first + $0.01/extra): `ligand_mpnn`, `protein_mpnn`, or `soluble_mpnn` inverse folding on a fixed PDB/CIF backbone.
  - `compute-rfdiffusion3-ligandmpnn` ($0.20 first + $0.01/extra candidate): chained target-conditioned binder backbone + sequence design.
  - `compute-rfd4` ($0.20/run): RFD4-Proteina flow-matching all-atom design.

## Standard Execution Loop

1. **Inspect live schema & manual**: Call `everrouter_describe({ capability })` to verify exact required fields, parameter defaults, and current pricing.
2. **Offline pre-flight & cost check**: Call `everrouter_plan({ capability, payload })` before submitting. Never skip `everrouter_plan` for variable-price design jobs (`compute-boltzgen`, `compute-rfdiffusion3-ligandmpnn`, `compute-ligandmpnn`).
3. **Stage workspace structures via `file_inputs`**: For large PDB/CIF inputs (`payload.structure`, `payload.target_cif`, `payload.target_structure`), pass workspace paths through `connector_call`'s `file_inputs` rather than pasting coordinates into JSON.
4. **Submit with approval**: Call `everrouter_submit({ capability, payload, idempotency_key? })`. Tumbleweed's runtime approval gate will ask the user to confirm data egress and charges. Do not re-submit timed-out jobs blindly; check `everrouter_status` first or inspect the sidecar's deduplication response.
5. **Poll & retrieve artifacts**: Poll `everrouter_status({ job_id, wait_seconds: 15 })` until terminal status (`succeeded`/`failed`), then call `everrouter_results({ job_id, capability })`. Extracted `.cif`, `.pdb`, `.fasta`, and `.csv` files are saved under `/workspace/connectors/everrouter/` and activate 3D structure inspection tools automatically.
6. **Cite methods**: Report the settled `cost` and cite only the DOIs returned for endpoints actually executed.
