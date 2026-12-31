---
name: pymol
description: Generate publication-grade, ray-traced 3D protein and ligand structure figures (.png + .pse) in the sandbox using headless PyMOL (pymol-open-source). Use for journal figures (Nature/Cell/ACS/JMC), matte ChimeraX-style lighting, Goodsell illustrative outlines, binding pocket cutaways, structural superpositions with RMSD, AlphaFold/OpenFold3 pLDDT coloring, electrostatic surfaces, multi-angle renders, and 3D+2D co-panels paired with ligplot-2d-interaction. Do not use for docking, molecular dynamics, or interactive exploration better served by Mol*.
metadata:
  tumbleweed:
    display:
      en:
        summary: "Render publication-grade 3D protein and ligand figures with headless PyMOL."
        description: "Run headless PyMOL in the sandbox with curated matte/illustrative/pocket presets, automatic ligand isolation, RMSD superposition, 300 DPI transparent PNG ray-tracing, .pse session export, and optional 3D+2D LigPlot plate composition."
      zh:
        summary: "用无头 PyMOL 渲染出版级 3D 蛋白与配体结构图（含多预设与 .pse 工程）"
        description: "在沙盒中直接调用预装 PyMOL，内置哑光出版风、Goodsell 描边风、结合口袋剖面、pLDDT 着色与叠合 RMSD 预设，支持草图视觉自检、300 DPI 透明底光追出图、.pse 会话保存及与 LigPlot 2D 互作图联排。"
    domains:
    - structural-biology
    - visualization
    tags:
    - pymol
    - publication-figures
    - structure-rendering
    - binding-pocket
    - visualize
    maturity: stable
    citations: []
    starterPrompts:
    - Render a publication-grade 300 DPI matte 3D binding-pocket figure (.png + .pse) for my workspace complex PDB.
    - Superpose these two protein structures in PyMOL, report RMSD, and export a Nature-style comparison figure.
    requires:
      environment: sandbox
      gpu: false
      tools:
      - pymol
      - pymol-open-source
      - pillow
      - matplotlib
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
    - png
    outputs:
    - png
    - pdb
    title: PyMOL Publication Structure Rendering
license: Apache-2.0
---

# PyMOL Publication-Grade 3D Structure Rendering

Render journal-ready, CPU ray-traced 3D molecular figures directly inside the Tumbleweed sandbox using the pre-installed `pymol-open-source` (`/opt/conda/bin/python`) and the bundled `scripts/pymol_pub_kit.py` helper library.

## When to Use PyMOL vs. Built-in Mol\*

- **Use built-in Mol\* (`structure_*`)** for interactive inspection, quick exploratory previews, user residue picking, or live annotations in the side panel.
- **Use this PyMOL skill** when the user needs:
  1. **Publication-grade 300 DPI ray-traced PNGs** (opaque white or transparent background) plus editable **`.pse` session files**;
  2. **Multi-angle or batch comparison figures** (e.g. 0°/90°/180° views, docked pose galleries, mutant vs. wild-type cutaways);
  3. **Binding-pocket cutaways** (semi-transparent cavities, bridging waters, PLIP-verified interaction dashes);
  4. **3D + 2D joint publication plates** combining a PyMOL 3D pocket view (Panel a) with a `ligplot-2d-interaction` 2D map (Panel b).

**Do NOT use when:**
- Running structure prediction (AlphaFold/OpenFold3/Boltz), molecular docking, or MD simulations.
- Only a sequence is available — fetch or predict the structure first.

## Sandbox Rules (Mandatory)

1. **Run directly with sandbox `python` (`/opt/conda/bin/python`)**: `pymol-open-source`, `matplotlib`, `pillow`, and `plip` are already installed. Do **not** run `uv run`, `pip install pymol-open-source-whl`, or `cmd.fetch()`.
2. **Load only local `/workspace` files** and verify `cmd.count_atoms(obj) > 0` immediately after `cmd.load()`.
3. **Mandatory headless init & cleanup**: Always initialize via `pymol_pub_kit.init_headless()` (or `pymol.pymol_argv = ["pymol", "-cq"]; pymol.finish_launching()` before `from pymol import cmd`) and **always call `cmd.quit()`** in a `finally:` block so the process never hangs.
4. **CPU ray-tracing only**: Use `cmd.png(..., ray=1)` (never `cmd.draw()`, which requires hardware OpenGL).
5. **Always deliver `.pse` alongside `.png`**: Save a reproducible PyMOL session (`cmd.save(".../session.pse")`) so the user can fine-tune camera angles locally.
6. **Auto-detect Cα-only traces**: If `cmd.count_atoms("name CA") == cmd.count_atoms("all")`, set `cmd.set("cartoon_trace", 1)`.

## Curated Publication Presets (Aligned with Tumbleweed Visual System)

Import helpers from `scripts/pymol_pub_kit.py` instead of retyping 40 lines of lighting boilerplate:

| Preset | Look & Best For | Key Characteristics |
| --- | --- | --- |
| **`matte_nature`** *(default)* | Nature / ChimeraX sculpted matte | Zero glossy plastic glare (`spec_reflect=0`), 2-light soft studio rig, subtle ambient occlusion (`ambient_occlusion_mode=1`), orthoscopic camera, rounded ribbons, calm low-saturation chain palette |
| **`illustrative_goodsell`** | Cell / Goodsell flat outlined art | Crisp black silhouette outlines (`ray_trace_mode=3`), flat diffuse shading, zero specular glare |
| **`pocket_medchem`** | J. Med. Chem. / CADD binding pockets | Warm neutral-gray cartoon + semi-transparent pocket surface (`transparency=0.60`), highlighted ligand carbons, non-polar hydrogens hidden, bridging waters as compact red spheres, PLIP-matched polar contact dashes |
| **`alphafold_plddt`** | AlphaFold / OpenFold3 confidence | Canonical 4-band pLDDT palette (`>90`, `70–90`, `50–70`, `<50`) with `matte_nature` lighting |
| **`superposition`** | Wild-type vs. mutant / apo vs. holo | Semi-transparent slate reference vs. high-contrast target, auto-fallback `align` → `super` → `cealign` with printed RMSD |

See [references/PRESETS.md](references/PRESETS.md) for exact parameter tables and [references/RECIPES.md](references/RECIPES.md) for copy-paste workflows.

## Two-Stage Render & Visual Self-Check Workflow (Mandatory)

Never jump straight to a slow 300 DPI render without checking the camera framing:

1. **Stage 1 — Fast Draft + Multi-Angle Scout (~1–2 s)**:
   - Isolate a single ligand copy (`isolate_single_ligand`) on multimers so `zoom` never pulls back across symmetry mates.
   - Render a fast `800×600` draft (or 2×2 multi-angle sheet via `render_draft_angles`) to `/workspace/figures/_draft.png`.
2. **Stage 2 — Vision Inspection**:
   - Inspect `_draft.png` with your vision capability. Check for:
     - Foreground helices/loops blocking the ligand or active site (fix with `cmd.clip("slab", ...)` or `cmd.turn("y", angle)` or partial cartoon transparency);
     - Ligand clipped at the frame edge (increase `zoom` buffer);
     - Cluttered overlapping PyMOL 3D text labels.
3. **Stage 3 — Final 300 DPI Publication Render + Vector Labels**:
   - Render the final image at `2400×1800, dpi=300, ray=1, antialias=2` (default transparent background `ray_opaque_background=0` unless user asks for white).
   - For large complexes (`> 20,000` atoms), `render_publication()` automatically steps down `surface_quality=0` and disables heavy ambient occlusion to prevent CPU timeouts.
   - **Label best practice**: Keep PyMOL's 3D viewport **clean and label-free** when rendering complex multi-panel plates; overlay crisp Helvetica/Liberation Sans panel letters (**a**, **b**), residue callouts, scale/RMSD badges, and colorbars via `matplotlib` / `compose_3d_2d_plate()`. If using in-scene PyMOL labels (≤ 5 key residues), use `label_font_id=7`, `label_outline_color=white`, and positive Z offset `label_position=(0, 0, 2.5)`.

## Quick Start Example

```python
import sys
from pathlib import Path

# Add this skill's scripts/ directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
import pymol_pub_kit as ppk

cmd = ppk.init_headless()
try:
    cmd.load("/workspace/1M17.pdb", "complex")
    assert cmd.count_atoms("complex") > 0, "Failed to load structure"

    ppk.apply_preset("matte_nature")
    lig_sel = ppk.isolate_single_ligand("complex", resname="AQ4", chain="A", resi="999")
    ppk.style_binding_pocket("complex", lig_sel, show_surface=True)

    # 1) Fast multi-angle draft -> inspect visually before final ray-trace
    ppk.render_draft_angles("/workspace/figures/_pocket_angles.png", focus_sel=lig_sel)

    # 2) Final 300 DPI publication PNG + editable .pse
    ppk.render_publication(
        "/workspace/figures/1M17_pocket_3d.png",
        pse_path="/workspace/figures/1M17_pocket_3d.pse",
        transparent=False,
    )
finally:
    cmd.quit()
```

## Pairing with `ligplot-2d-interaction` (3D + 2D Publication Plate)

1. Run `ligplot-2d-interaction/scripts/ligplot_render.py` on the complex with `--out-png panel_b_2d.png --out-json contacts.json`.
2. Pass `contacts_json="contacts.json"` to `ppk.style_binding_pocket(...)` so the 3D PyMOL pocket highlights the **exact** PLIP-verified residues and distances.
3. Combine `panel_a_3d.png` and `panel_b_2d.png` into a single Nature/ACS double-column plate with `ppk.compose_3d_2d_plate(...)`.
