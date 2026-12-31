# PyMOL Publication Recipes (Tumbleweed Sandbox)

All recipes run directly with sandbox `python` (`/opt/conda/bin/python`) using `scripts/pymol_pub_kit.py`. Always verify `cmd.count_atoms(...) > 0` after loading and wrap in `try ... finally: cmd.quit()`.

## 1. Publication Binding Pocket + PLIP Sync + 3D/2D Plate

```python
import sys
from pathlib import Path

sys.path.insert(0, "/path/to/pymol/scripts")
import pymol_pub_kit as ppk

cmd = ppk.init_headless()
try:
    cmd.load("/workspace/1M17.pdb", "complex")
    assert cmd.count_atoms("complex") > 0

    ppk.apply_preset("matte_nature")
    lig = ppk.isolate_single_ligand("complex", resname="AQ4", chain="A", resi="999")
    info = ppk.style_binding_pocket(
        "complex",
        lig,
        contacts_json="/workspace/figures/1M17_contacts.json",  # from ligplot_render.py
        ligand_color="tw_ligand_plum",
        show_surface=True,
    )
    print("Pocket stats:", info)

    # Step 1: Scout angles and inspect visually
    ppk.render_draft_angles("/workspace/figures/_1M17_angles.png", focus_sel=lig)

    # Optional: pick best angle from draft (e.g. turn y 45)
    # cmd.turn("y", 45)

    # Step 2: 300 DPI publication render + editable .pse
    ppk.render_publication(
        "/workspace/figures/1M17_3d.png",
        pse_path="/workspace/figures/1M17_3d.pse",
        transparent=False,
    )
finally:
    cmd.quit()

# Step 3: Compose Nature double-column 3D + 2D plate
ppk.compose_3d_2d_plate(
    "/workspace/figures/1M17_3d.png",
    "/workspace/figures/1M17_ligplot.png",
    "/workspace/figures/1M17_figure1_plate.png",
)
```

## 2. Two-Structure Superposition with Auto-RMSD

```python
import pymol_pub_kit as ppk

cmd = ppk.init_headless()
try:
    cmd.load("/workspace/apo.pdb", "apo")
    cmd.load("/workspace/holo.pdb", "holo")
    ppk.apply_preset("superposition")

    metrics = ppk.superpose_auto("holo", "apo")
    print("Superposition:", metrics)

    cmd.hide("everything", "all")
    cmd.show("cartoon", "polymer.protein")
    cmd.color("tw_ref_slate", "apo and polymer.protein")
    cmd.set("cartoon_transparency", 0.45, "apo and polymer.protein")
    cmd.color("tw_coral", "holo and polymer.protein")

    if cmd.count_atoms("holo and organic") > 0:
        lig = ppk.isolate_single_ligand("holo")
        cmd.show("sticks", lig)
        cmd.color("tw_ligand_teal", f"{lig} and elem C")
        from pymol import util
        util.cnc(lig)

    cmd.orient("all")
    ppk.render_publication("/workspace/figures/superposition.png", "/workspace/figures/superposition.pse")
finally:
    cmd.quit()
```

## 3. AlphaFold / OpenFold3 pLDDT Confidence Figure

```python
import pymol_pub_kit as ppk

cmd = ppk.init_headless()
try:
    cmd.load("/workspace/predicted.cif", "model")
    ppk.apply_preset("alphafold_plddt")
    cmd.hide("everything", "all")
    cmd.show("cartoon", "polymer.protein")
    ppk.color_alphafold_plddt("polymer.protein")
    cmd.orient("model")
    ppk.render_publication("/workspace/figures/plddt.png", "/workspace/figures/plddt.pse")
finally:
    cmd.quit()
```

## 4. Multi-Chain Complex (Goodsell Illustrative Style)

```python
import pymol_pub_kit as ppk

cmd = ppk.init_headless()
try:
    cmd.load("/workspace/complex.cif", "assembly")
    cmd.remove("solvent")
    ppk.apply_preset("illustrative_goodsell")
    cmd.hide("everything", "all")
    cmd.show("surface", "polymer.protein")
    assigned = ppk.color_chains_publication("assembly")
    print("Chain colors:", assigned)
    cmd.orient("assembly")
    ppk.render_publication("/workspace/figures/assembly_goodsell.png", "/workspace/figures/assembly.pse")
finally:
    cmd.quit()
```

## 5. Vacuum Electrostatic Potential Surface

```python
import pymol_pub_kit as ppk

cmd = ppk.init_headless()
try:
    cmd.load("/workspace/protein.pdb", "prot")
    cmd.remove("solvent")
    ppk.apply_preset("matte_nature")
    from pymol import util
    util.protein_vacuum_esp("prot and polymer.protein", quiet=1)
    cmd.show("surface", "prot and polymer.protein")
    cmd.set("two_sided_lighting", 1)
    cmd.orient("prot")
    ppk.render_publication("/workspace/figures/esp.png", "/workspace/figures/esp.pse")
finally:
    cmd.quit()
```

## 6. Alpha-Carbon (Cα-Only) Trace Structures

```python
if cmd.count_atoms("name CA") == cmd.count_atoms("all"):
    cmd.set("cartoon_trace", 1)
cmd.show("cartoon", "all")
```

## 7. Reload and Refine an Existing `.pse` Session

```python
import pymol_pub_kit as ppk

cmd = ppk.init_headless()
try:
    cmd.load("/workspace/figures/1M17_3d.pse")
    cmd.turn("y", 30)
    cmd.clip("slab", 18)
    ppk.render_publication("/workspace/figures/1M17_3d_v2.png", "/workspace/figures/1M17_3d_v2.pse")
finally:
    cmd.quit()
```
