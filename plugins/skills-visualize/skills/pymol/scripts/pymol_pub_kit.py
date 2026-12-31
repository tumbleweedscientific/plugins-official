#!/usr/bin/env python3
"""Tumbleweed PyMOL Publication Rendering Kit.

Self-contained helper module for headless PyMOL (pymol-open-source) running
inside the Tumbleweed sandbox (/opt/conda/bin/python). Provides:
  - Curated publication presets aligned with Tumbleweed's matte aesthetic
    (`matte_nature`, `illustrative_goodsell`, `pocket_medchem`,
    `alphafold_plddt`, `superposition`)
  - Safe single-ligand isolation and bridging-water filtering
  - Optional PLIP JSON contact synchronization (from `ligplot-2d-interaction`)
  - Multi-angle fast draft sheet for vision-guided camera selection
  - Adaptive 300 DPI CPU ray-tracing with large-complex timeout protection
  - Journal-ready 3D + 2D (PyMOL + LigPlot) double-column plate composer
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


# Calm ChimeraX/PyMOL-inspired publication chain palette (ADR 0073)
PUBLICATION_CHAIN_HEX: Tuple[Tuple[str, str], ...] = (
    ("tw_cornflower", "4E79A7"),
    ("tw_coral",      "E15759"),
    ("tw_sage",       "59A14F"),
    ("tw_ochre",      "F28E2B"),
    ("tw_lavender",   "B07AA1"),
    ("tw_teal",       "76B7B2"),
    ("tw_slate",      "64748B"),
    ("tw_plum",       "9C755F"),
)

POCKET_COLORS: Dict[str, str] = {
    "tw_protein_gray": "D8DCE3",
    "tw_pocket_c":     "64748B",
    "tw_ligand_teal":  "0F766E",
    "tw_ligand_amber": "D97706",
    "tw_ligand_plum":  "7E22CE",
    "tw_hbond_green":  "15803D",
    "tw_water_red":    "DC2626",
    "tw_metal_slate":  "475569",
    "tw_ref_slate":    "94A3B8",
}

SOLVENT_AND_BUFFER = {
    "HOH", "WAT", "DOD", "SO4", "PO4", "GOL", "EDO", "PEG", "DMS",
    "ACT", "CL", "NA", "K", "MG", "CA", "ZN", "MN", "FE", "CU",
}


def _hex_to_rgb(hex_str: str) -> List[float]:
    h = hex_str.lstrip("#")
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


def init_headless():
    """Initialize PyMOL in headless quiet CLI mode and return `pymol.cmd`."""
    os.environ.setdefault("PYOPENGL_PLATFORM", "osmesa")
    import pymol  # type: ignore

    pymol.pymol_argv = ["pymol", "-cq"]
    pymol.finish_launching()
    from pymol import cmd  # type: ignore

    register_palettes(cmd)
    return cmd


def register_palettes(cmd=None) -> None:
    if cmd is None:
        from pymol import cmd  # type: ignore
    for name, hx in PUBLICATION_CHAIN_HEX:
        cmd.set_color(name, _hex_to_rgb(hx))
    for name, hx in POCKET_COLORS.items():
        cmd.set_color(name, _hex_to_rgb(hx))
    # Canonical AlphaFold pLDDT colors
    cmd.set_color("af_very_low",  _hex_to_rgb("FF7D45"))
    cmd.set_color("af_low",       _hex_to_rgb("FFDB13"))
    cmd.set_color("af_confident", _hex_to_rgb("65CBF3"))
    cmd.set_color("af_very_high", _hex_to_rgb("0053D6"))


def apply_preset(preset: str = "matte_nature", cmd=None) -> None:
    """Apply a curated publication rendering preset."""
    if cmd is None:
        from pymol import cmd  # type: ignore
    register_palettes(cmd)

    # Shared clean baseline
    cmd.bg_color("white")
    cmd.set("orthoscopic", 1)
    cmd.set("antialias", 2)
    cmd.set("cartoon_fancy_helices", 1)
    cmd.set("cartoon_smooth_loops", 1)
    cmd.set("cartoon_oval_length", 1.25)
    cmd.set("cartoon_oval_width", 0.25)
    cmd.set("cartoon_loop_radius", 0.22)
    cmd.set("stick_radius", 0.16)
    cmd.set("stick_h_scale", 1.0)
    cmd.set("valence", 1)
    cmd.set("label_font_id", 7)
    cmd.set("label_size", 18)
    cmd.set("label_outline_color", "white")
    cmd.set("label_position", [0.0, 0.0, 2.5])

    if preset in ("matte_nature", "pocket_medchem", "alphafold_plddt", "superposition"):
        cmd.set("ray_trace_mode", 0)
        cmd.set("spec_reflect", 0.0)
        cmd.set("spec_power", 200)
        cmd.set("light_count", 2)
        cmd.set("ambient", 0.42)
        cmd.set("direct", 0.45)
        cmd.set("reflect", 0.35)
        cmd.set("ray_shadows", 1)
        cmd.set("ray_shadow_decay_factor", 0.12)
        cmd.set("ray_shadow_decay_range", 2.0)
        cmd.set("ambient_occlusion_mode", 1)
        cmd.set("ambient_occlusion_scale", 15.0)
        cmd.set("ambient_occlusion_smooth", 10)
        cmd.set("depth_cue", 1)
        cmd.set("fog_start", 0.45)
    elif preset == "illustrative_goodsell":
        cmd.set("ray_trace_mode", 3)
        cmd.set("ray_trace_gain", 0.12)
        cmd.set("ray_trace_color", "black")
        cmd.set("spec_reflect", 0.0)
        cmd.set("ambient", 0.72)
        cmd.set("direct", 0.20)
        cmd.set("reflect", 0.10)
        cmd.set("ray_shadows", 0)
        cmd.set("ambient_occlusion_mode", 0)
        cmd.set("depth_cue", 0)
    else:
        raise ValueError(
            f"Unknown preset '{preset}'. Choose from: matte_nature, illustrative_goodsell, "
            "pocket_medchem, alphafold_plddt, superposition."
        )


def color_chains_publication(obj: str = "all", cmd=None) -> List[Tuple[str, str]]:
    """Color polymer chains with Tumbleweed's calm publication palette."""
    if cmd is None:
        from pymol import cmd  # type: ignore
    chains = cmd.get_chains(f"({obj}) and polymer.protein")
    assigned = []
    for idx, ch in enumerate(chains):
        cname = PUBLICATION_CHAIN_HEX[idx % len(PUBLICATION_CHAIN_HEX)][0]
        cmd.color(cname, f"({obj}) and polymer.protein and chain '{ch}'")
        assigned.append((ch, cname))
    return assigned


def color_alphafold_plddt(selection: str = "polymer.protein", cmd=None) -> None:
    """Apply canonical AlphaFold/OpenFold3 pLDDT threshold coloring (0-100 scale)."""
    if cmd is None:
        from pymol import cmd  # type: ignore
    register_palettes(cmd)
    # Detect 0-1 vs 0-100 scale automatically
    bvals = [a.b for a in cmd.get_model(f"({selection}) and name CA").atom]
    scale = 100.0 if (bvals and max(bvals) <= 1.05) else 1.0
    t50, t70, t90 = 50.0 / scale, 70.0 / scale, 90.0 / scale
    cmd.color("af_very_low", selection)
    cmd.color("af_low", f"({selection}) and b > {t50}")
    cmd.color("af_confident", f"({selection}) and b > {t70}")
    cmd.color("af_very_high", f"({selection}) and b > {t90}")


def isolate_single_ligand(
    obj: str,
    resname: Optional[str] = None,
    chain: Optional[str] = None,
    resi: Optional[str] = None,
    sel_name: str = "target_ligand",
    cmd=None,
) -> str:
    """Isolate one ligand copy so zooms never pull out across multimers."""
    if cmd is None:
        from pymol import cmd  # type: ignore
    if resname and chain and resi:
        expr = f"({obj}) and resn '{resname}' and chain '{chain}' and resi '{resi}'"
        if cmd.count_atoms(expr) == 0:
            raise RuntimeError(f"Ligand selection matched 0 atoms: {expr}")
        cmd.select(sel_name, expr)
        return sel_name

    # Auto-pick the largest non-buffer organic HETATM group
    groups: Dict[Tuple[str, str, str], int] = {}
    for atom in cmd.get_model(f"({obj}) and organic").atom:
        if atom.resn.upper() in SOLVENT_AND_BUFFER:
            continue
        key = (atom.resn, atom.chain, atom.resi)
        groups[key] = groups.get(key, 0) + 1
    if not groups:
        raise RuntimeError(f"No organic small-molecule ligand found in '{obj}'.")
    best_resn, best_chain, best_resi = max(groups.items(), key=lambda kv: kv[1])[0]
    expr = f"({obj}) and resn '{best_resn}' and chain '{best_chain}' and resi '{best_resi}'"
    cmd.select(sel_name, expr)
    return sel_name


def select_bridging_waters(obj: str, ligand_sel: str, cutoff: float = 3.5, sel_name: str = "bridging_waters", cmd=None) -> int:
    """Select only water molecules within `cutoff` A of BOTH ligand and polar protein atoms."""
    if cmd is None:
        from pymol import cmd  # type: ignore
    expr = (
        f"byres ((({obj}) and solvent) within {cutoff} of ({ligand_sel})) "
        f"and byres ((({obj}) and solvent) within {cutoff} of (({obj}) and polymer.protein and (elem N+O)))"
    )
    cmd.select(sel_name, expr)
    return int(cmd.count_atoms(sel_name))


def style_binding_pocket(
    obj: str,
    ligand_sel: str = "target_ligand",
    contacts_json: Optional[str] = None,
    ligand_color: str = "tw_ligand_teal",
    show_surface: bool = True,
    surface_transparency: float = 0.62,
    cartoon_transparency: float = 0.30,
    pocket_cutoff: float = 4.2,
    show_labels: bool = False,
    cmd=None,
) -> dict:
    """Style a publication-ready protein-ligand binding pocket cutaway.

    If `contacts_json` (generated by `ligplot_render.py --out-json`) is provided,
    displays sidechains for the exact PLIP-identified interacting residues.
    """
    if cmd is None:
        from pymol import cmd, util  # type: ignore
    else:
        from pymol import util  # type: ignore

    cmd.hide("everything", obj)
    cmd.show("cartoon", f"({obj}) and polymer.protein")
    cmd.color("tw_protein_gray", f"({obj}) and polymer.protein")
    cmd.set("cartoon_transparency", cartoon_transparency, f"({obj}) and polymer.protein")

    # Determine pocket residues from PLIP JSON or geometric proximity
    plip_residues: List[Tuple[str, str]] = []
    if contacts_json and Path(contacts_json).exists():
        data = json.loads(Path(contacts_json).read_text(encoding="utf-8"))
        for rec in data.get("interactions", []):
            res_str = rec.get("residue", "")
            # Format: e.g. "Met769(A)"
            if "(" in res_str and res_str.endswith(")"):
                core, ch_part = res_str[:-1].split("(", 1)
                digits = "".join(c for c in core if c.isdigit() or c == "-")
                if digits:
                    plip_residues.append((ch_part, digits))

    if plip_residues:
        unique_res = sorted(set(plip_residues))
        terms = [f"(chain '{ch}' and resi '{rn}')" for ch, rn in unique_res]
        cmd.select("pocket_residues", f"({obj}) and polymer.protein and ({' or '.join(terms)})")
    else:
        cmd.select("pocket_residues", f"byres ((({obj}) and polymer.protein) within {pocket_cutoff} of ({ligand_sel}))")

    # Show pocket sidechains + backbone N/O, clean slate carbons + CPK heteroatoms
    cmd.show("sticks", "pocket_residues")
    cmd.color("tw_pocket_c", "pocket_residues and elem C")
    util.cnc("pocket_residues")
    cmd.set("stick_radius", 0.14, "pocket_residues")

    # Highlight ligand with vibrant non-gray carbons + CPK heteroatoms
    cmd.show("sticks", ligand_sel)
    cmd.color(ligand_color, f"({ligand_sel}) and elem C")
    util.cnc(ligand_sel)
    cmd.set("stick_radius", 0.21, ligand_sel)

    # Hide non-polar hydrogens (keep polar H only, matching ADR 0073)
    cmd.hide("sticks", f"({obj}) and hydro and (neighbor elem C)")

    # Show catalytic metals within 4.0 A of ligand
    cmd.select("pocket_metals", f"({obj}) and inorganic within 4.0 of ({ligand_sel})")
    n_metals = int(cmd.count_atoms("pocket_metals"))
    if n_metals > 0:
        cmd.show("spheres", "pocket_metals")
        cmd.color("tw_metal_slate", "pocket_metals")
        cmd.set("sphere_scale", 0.45, "pocket_metals")
        cmd.distance("metal_contacts", "pocket_metals", f"({ligand_sel}) or pocket_residues", cutoff=2.6)
        cmd.set("dash_color", "tw_ligand_plum", "metal_contacts")
        cmd.set("dash_gap", 0.15, "metal_contacts")
        cmd.set("dash_radius", 0.06, "metal_contacts")
        cmd.hide("labels", "metal_contacts")

    # Show bridging waters only
    n_waters = select_bridging_waters(obj, ligand_sel, cutoff=3.5, cmd=cmd)
    if n_waters > 0:
        cmd.show("spheres", "bridging_waters")
        cmd.color("tw_water_red", "bridging_waters")
        cmd.set("sphere_scale", 0.20, "bridging_waters")

    # Polar contacts (hydrogen bonds)
    hb_target = "pocket_residues or bridging_waters" if n_waters > 0 else "pocket_residues"
    cmd.distance("polar_contacts", ligand_sel, hb_target, cutoff=3.5, mode=2)
    cmd.set("dash_color", "tw_hbond_green", "polar_contacts")
    cmd.set("dash_gap", 0.35, "polar_contacts")
    cmd.set("dash_radius", 0.065, "polar_contacts")
    cmd.hide("labels", "polar_contacts")

    # Optional semi-transparent pocket surface
    if show_surface:
        cmd.show("surface", f"({obj}) and polymer.protein")
        cmd.set("surface_color", "white", f"({obj}) and polymer.protein")
        cmd.set("transparency", surface_transparency, f"({obj}) and polymer.protein")
        cmd.set("surface_cavity_mode", 2)
        cmd.set("two_sided_lighting", 1)

    if show_labels:
        cmd.label("pocket_residues and name CA", '"%s%s" % (resn.capitalize(), resi)')

    # Clean focus on ligand + pocket
    cmd.orient(f"({ligand_sel}) or pocket_residues")
    cmd.zoom(ligand_sel, buffer=5.5)
    return {
        "pocket_atoms": int(cmd.count_atoms("pocket_residues")),
        "bridging_waters": n_waters,
        "pocket_metals": n_metals,
    }


def superpose_auto(mobile: str, target: str, cmd=None) -> dict:
    """Superpose `mobile` onto `target` with align -> super -> cealign fallback."""
    if cmd is None:
        from pymol import cmd  # type: ignore
    try:
        res = cmd.align(f"({mobile}) and polymer.protein", f"({target}) and polymer.protein")
        if res[1] >= 20:
            return {"method": "align", "rmsd": round(float(res[0]), 3), "aligned_atoms": int(res[1])}
    except Exception:
        pass
    try:
        res = cmd.super(f"({mobile}) and polymer.protein", f"({target}) and polymer.protein")
        if res[1] >= 20:
            return {"method": "super", "rmsd": round(float(res[0]), 3), "aligned_atoms": int(res[1])}
    except Exception:
        pass
    res = cmd.cealign(f"({target}) and polymer.protein", f"({mobile}) and polymer.protein")
    return {
        "method": "cealign",
        "rmsd": round(float(res["RMSD"]), 3),
        "aligned_atoms": int(res["alignment_length"]),
    }


def render_draft_angles(
    out_sheet_path: str,
    focus_sel: str = "all",
    angles: Sequence[Tuple[str, float, float]] = (
        ("0: default", 0.0, 0.0),
        ("1: y+45", 45.0, 0.0),
        ("2: y-45", -45.0, 0.0),
        ("3: x+35", 0.0, 35.0),
    ),
    cmd=None,
) -> str:
    """Render a fast 2x2 contact sheet of camera angles for visual inspection before 300 DPI ray-trace."""
    if cmd is None:
        from pymol import cmd  # type: ignore
    from PIL import Image, ImageDraw

    out_path = Path(out_sheet_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    saved_view = cmd.get_view()

    # Fast draft settings
    prev_aa = cmd.get("antialias")
    prev_ao = cmd.get("ambient_occlusion_mode")
    cmd.set("antialias", 1)
    cmd.set("ambient_occlusion_mode", 0)
    cmd.set("ray_opaque_background", 1)

    tiles = []
    tmp_files = []
    try:
        for idx, (label, dy, dx) in enumerate(angles):
            cmd.set_view(saved_view)
            if dy:
                cmd.turn("y", dy)
            if dx:
                cmd.turn("x", dx)
            tmp = out_path.parent / f"_angle_{idx}.png"
            cmd.png(str(tmp), width=640, height=480, dpi=96, ray=1)
            tmp_files.append(tmp)
            im = Image.open(tmp).convert("RGB")
            draw = ImageDraw.Draw(im)
            draw.rectangle([8, 8, 170, 34], fill=(255, 255, 255))
            draw.text((14, 14), label, fill=(15, 23, 42))
            tiles.append(im)
    finally:
        cmd.set_view(saved_view)
        cmd.set("antialias", prev_aa)
        cmd.set("ambient_occlusion_mode", prev_ao)
        for tf in tmp_files:
            if tf.exists():
                tf.unlink()

    sheet = Image.new("RGB", (1280, 960), (245, 247, 250))
    coords = [(0, 0), (640, 0), (0, 480), (640, 480)]
    for im, xy in zip(tiles, coords):
        sheet.paste(im, xy)
    sheet.save(out_path)
    return str(out_path)


def render_publication(
    out_png: str,
    pse_path: Optional[str] = None,
    width: int = 2400,
    height: int = 1800,
    dpi: int = 300,
    transparent: bool = False,
    cmd=None,
) -> dict:
    """Ray-trace a 300 DPI publication PNG and save an editable .pse session."""
    if cmd is None:
        from pymol import cmd  # type: ignore

    png_p = Path(out_png)
    png_p.parent.mkdir(parents=True, exist_ok=True)

    # Large-complex CPU safety guard (>20k atoms)
    n_atoms = int(cmd.count_atoms("all"))
    if n_atoms > 20000:
        cmd.set("surface_quality", 0)
        cmd.set("ambient_occlusion_mode", 0)

    cmd.set("ray_opaque_background", 0 if transparent else 1)
    cmd.set("antialias", 2)
    cmd.png(str(png_p), width=width, height=height, dpi=dpi, ray=1)

    saved_pse = None
    if pse_path:
        pse_p = Path(pse_path)
        pse_p.parent.mkdir(parents=True, exist_ok=True)
        cmd.save(str(pse_p))
        saved_pse = str(pse_p)

    return {"png": str(png_p), "pse": saved_pse, "atoms": n_atoms, "size": [width, height], "dpi": dpi}


def compose_3d_2d_plate(
    panel_a_3d: str,
    panel_b_2d: str,
    out_path: str,
    title_a: str = "3D binding pocket (PyMOL)",
    title_b: str = "2D interaction map (PLIP / LigPlot-style)",
    dpi: int = 300,
) -> str:
    """Combine a 3D PyMOL render and 2D LigPlot diagram into one Nature-width plate (180 mm)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image

    im_a = Image.open(panel_a_3d).convert("RGB")
    im_b = Image.open(panel_b_2d).convert("RGB")

    # 180 mm ~= 7.09 in double-column Nature/ACS width
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.2), dpi=dpi, gridspec_kw={"width_ratios": [1.0, 1.08]})
    fig.patch.set_facecolor("white")

    for ax, im, letter, subtitle in [
        (axes[0], im_a, "a", title_a),
        (axes[1], im_b, "b", title_b),
    ]:
        ax.imshow(im)
        ax.axis("off")
        ax.set_title(f"{letter}   {subtitle}", loc="left", fontsize=11, fontweight="bold", pad=8, color="#0F172A")

    plt.tight_layout(w_pad=1.2)
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_p, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return str(out_p)
