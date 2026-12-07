---
name: everrouter-docking-and-md
description: Run GPU CNN molecular docking and screening (GNINA), protein-protein (LightDock) and small-molecule docking, 2D LigPlot-style interaction SVG diagrams (SARpack), POPC membrane system building, GPU OpenMM MD, orb-mol v3 ML potential optimization/MD, and xTB/g-xTB quantum chemistry via EverRouter.
license: MIT
metadata:
  tumbleweed:
    display:
      en:
        summary: "Run GPU docking, OpenMM MD, and xTB quantum chemistry via EverRouter."
        description: "Use your EverRouter account for GPU GNINA ligand docking, LightDock protein-protein docking, 2D interaction SVGs, POPC membranes, OpenMM/orb-mol MD, and xTB calculations."
      zh:
        summary: "调用 EverRouter 云端 GPU 运行分子对接、动力学模拟与量子化学计算"
        description: "通过个人 EverRouter 账户调用 GPU GNINA 小分子对接、LightDock 蛋白对接、二维互作图绘制、POPC 膜构建、OpenMM/orb-mol 动力学与 xTB 计算。"
    title: EverRouter GPU Docking, MD & Quantum Chemistry
    domains:
      - structural-biology
      - docking
      - molecular-dynamics
      - computational-chemistry
    tags:
      - gnina
      - lightdock
      - openmm
      - membrane-build
      - orbmol
      - xtb
      - sar-svg
      - molecular-dynamics
    maturity: beta
    citations: []
    starterPrompts:
      - Run GNINA GPU CNN docking of my ligand SMILES against my workspace receptor PDB and render a 2D interaction SVG
      - Build a solvated POPC membrane system around my transmembrane protein PDB and run a short GPU OpenMM MD trajectory
      - Relax my ligand geometry with the orb-mol v3 ML interatomic potential on EverRouter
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
      - pdb
      - mmcif
      - sdf
      - smiles
      - json
    outputs:
      - pdb
      - sdf
      - svg
      - json
---

# EverRouter GPU Docking, Interaction Diagrams, MD & Quantum Chemistry

Use the `everrouter` MCP connector (`connector_call`) for GPU-accelerated docking/MD, membrane preparation, ML interatomic potentials, 2D interaction diagrams, and semi-empirical quantum chemistry billed to the user's personal EverRouter balance.

## Available Capabilities in This Workflow (14 endpoints)

- **Docking & 2D interaction diagrams**:
  - `gnina-dock` ($0.03/docking) & `gnina-screen` ($0.10 first 5 + $0.02/extra ligand): GPU CNN pose and affinity rescoring (ranked best-first by `cnn_pose_score`).
  - `protein-dock` ($0.30/run): LightDock protein-protein, protein-peptide, or protein-DNA docking.
  - `small-molecule-docking` ($0.20/run): host-guest / small-molecule vs. small-molecule docking with xTB scoring.
  - `sar-interactions-svg` ($0.01/run) & `sar-interactions` ($0.01/run): SARpack interaction profiling and publication-style 2D LigPlot/Maestro SVG diagrams.
- **Membrane building & GPU molecular dynamics**:
  - `membrane-build` ($0.10/system): MEMEMBED orientation + POPC bilayer embedding + solvation/neutralization (materialized automatically as `membrane_system.pdb`).
  - `openmm-md` ($0.08/min): GPU OpenMM minimization, equilibration, and production MD (supports PDB/mmCIF + ForceField, Amber `prmtop`, or serialized `system_xml`; final frame is automatically gunzipped into `final_frame.pdb`).
  - `orbmol-md` ($0.08/min) & `orbmol-optimize` (from $0.05): `orb-mol v3` ML potential optimization and NVT MD without classical small-molecule force-field parameterization.
- **Quantum chemistry (xTB / g-xTB)**:
  - `xtb-optimize` (from $0.025), `opt-batch` (from $0.025/mol), `xtb-energy` ($0.01), `xtb-frequencies` ($0.01).

## Guidance & Best Practices

1. **Local vs. EverRouter boundary**: Keep quick RDKit conformers, PDBFixer cleanup, fpocket pocket search, and lightweight CPU Vina runs in the local Sandbox when open; use EverRouter for GPU GNINA CNN scoring, GPU OpenMM MD, POPC membrane construction, `orb-mol v3`, `g-xTB`, LightDock, and 2D SVG interaction diagrams.
2. **Always call `everrouter_describe` then `everrouter_plan` first**: Inspect exact options (e.g. box `center`/`size`, MD duration, `n_ter` orientation) and preview estimated cost before calling `everrouter_submit`.
3. **Use `file_inputs` for PDB/CIF structures**: Pass workspace file paths (`payload.receptor`, `payload.complex`, `payload.molecule`, `payload.pdb`) through `connector_call` `file_inputs` instead of inline text.
4. **Runtime-metered MD caution**: `openmm-md` and `orbmol-md` are billed per GPU minute ($0.08/min). Start with short validation runs (e.g. 50–100 ps) and confirm protocol length with the user before submitting long production trajectories.
5. **Artifacts & citations**: Call `everrouter_results({ job_id, capability })` to save `.sdf`, `.pdb`, `.xyz`, and `.svg` outputs into `/workspace/connectors/everrouter/` and report settled cost plus returned DOIs.
