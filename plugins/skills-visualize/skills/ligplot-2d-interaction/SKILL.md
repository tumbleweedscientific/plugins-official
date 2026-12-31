---
name: ligplot-2d-interaction
description: Generate publication-grade LigPlot-style 2D/2.5D protein-ligand interaction diagrams (editable SVG + 300 DPI PNG + structured JSON) offline in the sandbox using PLIP and RDKit CoordGen. Use when visualizing ligand binding modes, hydrogen bonds, water bridges, catalytic metal coordination, salt bridges, pi-stacking, halogen bonds, and brick-red hydrophobic eyelash contacts, or pairing a 2D interaction diagram with a 3D PyMOL pocket render.
metadata:
  tumbleweed:
    display:
      en:
        summary: "Render LigPlot-style 2D/2.5D protein-ligand interaction diagrams (SVG/PNG)."
        description: "Detect authoritative protein-ligand interactions with PLIP and render publication-ready LigPlot+ style vector diagrams with RDKit CoordGen, subtle 2.5D shaded bonds and spheres, explicit residue fragments, and hydrophobic eyelash arcs."
      zh:
        summary: "用 PLIP 与 RDKit 生成 LigPlot 风格 2D/2.5D 互作图"
        description: "离线调用 PLIP 进行权威作用力判定，并用 RDKit CoordGen 绘制出版级 LigPlot 风格矢量 SVG/PNG（含 2.5D 立体化学键与球体、显式残基片段、绿虚线氢键距离、催化金属配位与砖红疏水睫毛弧）。"
    domains:
    - structural-biology
    - visualization
    - docking
    tags:
    - ligplot
    - plip
    - rdkit
    - protein-ligand
    - 2d-interaction-diagram
    - visualize
    maturity: stable
    citations:
    - 10.1093/nar/gkab294
    starterPrompts:
    - Generate a LigPlot-style 2D/2.5D interaction diagram (SVG and PNG) for the ligand bound in my workspace PDB/mmCIF complex.
    - Render a paired 3D PyMOL binding-pocket view and 2D LigPlot interaction diagram for my docked complex.
    requires:
      environment: sandbox
      gpu: false
      tools:
      - plip
      - rdkit
      - openbabel
      - numpy
      - pymupdf
      dataSources: []
      models:
      - vision
      scienceModels: []
      credentials: []
      longRunning: false
      image: bioinfo
      resourceClass: standard
      network: []
    inputs:
    - pdb
    - mmcif
    outputs:
    - svg
    - png
    - json
    title: LigPlot 2D Interaction Diagram
license: Apache-2.0
---

# LigPlot-Style 2D/2.5D Protein-Ligand Interaction Diagrams

Generate commercial-safe, publication-grade **LigPlot / LigPlot+ style** 2D interaction diagrams offline inside the sandbox — zero extra package installations required.

## Visual Grammar & Scientific Rigor

- **Authoritative interaction backend (`PLIP`)**: All hydrogen bonds, water bridges, catalytic metal coordinations, salt bridges, $\pi$-stacking, $\pi$-cation, and halogen bonds are computed directly by `PLIP` (DOI: `10.1093/nar/gkab294`).
- **LigPlot+ visual conventions**:
  - **Central ligand**: RDKit `CoordGen` horizontal depiction with royal-purple covalent bonds, CPK atom spheres, PDB atom names, and hydrophobic radial spokes.
  - **Directional contacting residues**: Warm orange-brown explicit 2D chemical backbone/sidechain fragments (never generic pill boxes), connected via olive-green dashed H-bonds (`2.70`), red dashed salt bridges, violet $\pi$-links, teal halogen bonds, or solid violet metal coordination bonds.
  - **Hydrophobic contacts**: Brick-red spoked **eyelash arcs** opening toward their contacting ligand atoms.
  - **Bridging waters & catalytic metals**: Luminous cyan water spheres (`HOH`) and silver-slate metal spheres (`Zn`, `Mg`, etc.).
- **Two styles**: `--style 2.5d` (default: subtle satin 3D cylindrical bonds, 4-layer ceramic spheres, soft ground shadows, large publication typography) or `--style classic` (flat print LigPlot+).

## Quick Start

Run directly with the sandbox's `/opt/conda/bin/python` — do **not** install extra packages or call `cmd.fetch`:

```bash
# 1. Inspect available binding sites in a PDB or mmCIF complex
python scripts/ligplot_render.py /workspace/complex.pdb --list-sites

# 2. Render LigPlot-style 2.5D diagram (editable SVG + 300 DPI PNG + JSON report)
python scripts/ligplot_render.py /workspace/complex.pdb \
  --site AQ4:A:999 \
  --out-svg /workspace/figures/complex_ligplot.svg \
  --out-png /workspace/figures/complex_ligplot.png \
  --out-json /workspace/figures/complex_contacts.json
```

### Useful Options

| Flag | Default | When to adjust |
| --- | --- | --- |
| `--site RES:CHAIN:NUM` | auto-largest non-buffer ligand | Always specify explicitly on homomultimers or structures with multiple copies of the same ligand (e.g. `AZM:A:701`). |
| `--style 2.5d \| classic` | `2.5d` | Use `classic` if the user explicitly requests flat monochrome-friendly line art. |
| `--hydrophobic-mode ligplot \| plip` | `ligplot` | `ligplot` adds LigPlot-standard $\le 3.9\ \text{Å}$ non-bonded contacts; switch to `plip` for strict PLIP aliphatic/aromatic hydrophobic contacts only. |
| `--hbond-cutoff 3.5` | PLIP default (`4.1`) | Pass `--hbond-cutoff 3.5` to filter out weak >3.5 Å donor-acceptor H-bonds in crowded pockets. |
| `--max-hydrophobic N` | `12` | Lower to `8`–`10` for very tight pockets to keep generous whitespace. |

## Mandatory Visual Self-Check Loop

After generating `--out-png`, **always inspect the rendered PNG with your vision capability** before delivering it to the user:

1. Verify **zero overlapping labels** (residue names, distances, water/metal labels, and ligand atom names are all cleanly legible).
2. Verify **no H-bond or metal line crosses through the ligand skeleton** or another H-bond line.
3. Verify **all brick-red eyelash arcs face the ligand** and do not sit on top of dashed lines.
4. Report exact interaction counts and key distances from `--out-json` in your response, and mention that the editable `.svg` is saved alongside the `.png` for journal layout software (Illustrator / Inkscape).

## Pairing with 3D PyMOL Publication Renders

For full binding-mode figures (e.g. **Figure 1a: 3D binding pocket + Figure 1b: 2D LigPlot interaction map**):

1. Run `ligplot_render.py` with `--out-json /workspace/figures/contacts.json` and `--out-png /workspace/figures/panel_b_2d.png`.
2. Use the **`pymol`** skill (`scripts/pymol_pub_kit.py`) to load `contacts.json` so the 3D pocket highlights the exact same interacting residues and distances (`panel_a_3d.png`), then compose both panels into one journal-width plate.
