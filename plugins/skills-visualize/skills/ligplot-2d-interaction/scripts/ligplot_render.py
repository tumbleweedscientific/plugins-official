#!/usr/bin/env python3
"""Publication-grade LigPlot-style 2D/2.5D protein-ligand interaction renderer.

Runs 100% offline inside the Tumbleweed scientific sandbox using pre-installed
packages only (PLIP, RDKit, OpenBabel, NumPy, PyMuPDF).

Features
--------
- Authoritative interaction detection via PLIP:
    * Hydrogen bonds (protein donor/acceptor)
    * Water bridges (explicit cyan water sphere + dual green H-bond dashes)
    * Metal coordination (tetrahedral/octahedral metal hub + ligand & residue bonds)
    * Salt bridges (red-orange dashed ionic links)
    * pi-pi stacking & pi-cation interactions (violet dashed links to ring centroids)
    * Halogen bonds (teal dashed links)
    * Hydrophobic contacts (brick-red spoked "eyelash" arcs + ligand atom spokes)
- Publication-grade 2D ligand geometry via RDKit CoordGen with horizontal
  principal-axis alignment and 3D->2D azimuthal projection.
- Explicit 2D chemical fragments for all polar/coordinating amino acid sidechains
  and peptide backbone N/O contacts (warm LigPlot orange-brown bonds).
- Two visual styles:
    * `2.5d` (default): subtle satin 3D-shaded cylindrical bonds & CPK spheres
      with soft ground shadows and large publication-legible typography.
    * `classic`: crisp flat LigPlot+ vector print style.
- Universal SVG 1.1 output (100% compatible with PyMuPDF, Illustrator, Inkscape,
  browsers, and LaTeX) plus optional high-DPI PNG and structured JSON report.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from openbabel import pybel
from plip.structure.preparation import PDBComplex
from rdkit import Chem
from rdkit.Chem import AllChem, rdDepictor


# ─── Color Palettes ──────────────────────────────────────────────────────────
# 3-tone cylindrical bond palettes: (dark_rim, mid_body, specular_ridge)
LIGAND_BOND_TONES = ("#581C87", "#7E22CE", "#D8B4FE")     # Royal purple
RESIDUE_BOND_TONES = ("#92400E", "#D97706", "#FDE68A")    # Warm orange-brown
METAL_BOND_TONES = ("#4C1D95", "#7C3AED", "#DDD6FE")      # Violet coordination

HBOND_COLOR = "#15803D"            # Olive/forest green dashed H-bond
SALT_COLOR = "#DC2626"             # Salt bridge crimson-red
PI_COLOR = "#7C3AED"               # pi-stacking / pi-cation violet
HALOGEN_COLOR = "#0D9488"          # Halogen bond teal
HYDROPHOBIC_DARK = "#991B1B"       # Deep crimson arc rim
HYDROPHOBIC_COLOR = "#C53030"      # Brick-red eyelash arcs & labels
HYDROPHOBIC_LIGHT = "#F87171"      # Subtle arc top highlight
WATER_STROKE = "#0E7490"
METAL_STROKE = "#475569"
TEXT_PRIMARY = "#0F172A"
TEXT_RESIDUE = "#1E293B"

# 4-tuple per element: (highlight, mid, shadow, label_color)
SPHERE_PALETTE: Dict[str, Tuple[str, str, str, str]] = {
    "C":     ("#64748B", "#334155", "#0F172A", "#1E293B"),
    "N":     ("#60A5FA", "#2563EB", "#1E3A8A", "#1D4ED8"),
    "O":     ("#FCA5A5", "#DC2626", "#7F1D1D", "#B91C1C"),
    "S":     ("#FDE047", "#CA8A04", "#713F12", "#A16207"),
    "P":     ("#FDBA74", "#EA580C", "#7C2D12", "#C2410C"),
    "F":     ("#86EFAC", "#16A34A", "#14532D", "#15803D"),
    "CL":    ("#86EFAC", "#16A34A", "#14532D", "#15803D"),
    "BR":    ("#F87171", "#991B1B", "#450A0A", "#991B1B"),
    "I":     ("#D8B4FE", "#7E22CE", "#3B0764", "#6B21A8"),
    "B":     ("#FBCFE8", "#DB2777", "#831843", "#BE185D"),
    "SE":    ("#FDBA74", "#EA580C", "#7C2D12", "#C2410C"),
    "WATER": ("#CFFAFE", "#22D3EE", "#0E7490", "#0E7490"),
    "METAL": ("#FFFFFF", "#CBD5E1", "#64748B", "#0F172A"),
}

AA_3_TO_TITLE = {
    "ALA": "Ala", "ARG": "Arg", "ASN": "Asn", "ASP": "Asp", "CYS": "Cys",
    "GLN": "Gln", "GLU": "Glu", "GLY": "Gly", "HIS": "His", "ILE": "Ile",
    "LEU": "Leu", "LYS": "Lys", "MET": "Met", "PHE": "Phe", "PRO": "Pro",
    "SER": "Ser", "THR": "Thr", "TRP": "Trp", "TYR": "Tyr", "VAL": "Val",
}

LIGHT_DIR = np.array([-0.68, -0.73])
SHADOW_OFFSET = np.array([2.4, 3.2])

SOLVENT_AND_BUFFER = {
    "HOH", "WAT", "DOD", "SO4", "PO4", "GOL", "EDO", "PEG", "PGE", "DMS",
    "ACT", "ACE", "CL", "NA", "K", "MG", "CA", "ZN", "MN", "FE", "CU", "NI",
    "CO", "MES", "TRS", "EPE", "CIT", "FMT", "MPD", "BME", "IPA", "EOH",
}


def fmt_res(resname: str, resnr: int, chain: str) -> str:
    pretty = AA_3_TO_TITLE.get(resname.upper(), resname.capitalize())
    return f"{pretty}{resnr}({chain})" if chain else f"{pretty}{resnr}"


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def svg_text_halo(
    x: float,
    y: float,
    text: str,
    size: float,
    fill: str,
    weight: str = "700",
    anchor: str = "middle",
    halo_pad: float = 3.0,
) -> List[str]:
    """Universal SVG 1.1 crisp text with subtle white pill knockout."""
    w = len(text) * size * 0.59 + halo_pad * 2
    h = size * 1.16 + halo_pad
    if anchor == "middle":
        rx = x - w / 2
    elif anchor == "end":
        rx = x - w
    else:
        rx = x
    ry = y - size * 0.88 - halo_pad * 0.3
    return [
        f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3.5" fill="#FFFFFF" fill-opacity="0.90"/>',
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size:.1f}" '
        f'font-weight="{weight}" fill="{fill}">{esc(text)}</text>',
    ]


def draw_sphere(
    p: np.ndarray,
    radius: float,
    palette_key: str,
    style: str = "2.5d",
    stroke_color: Optional[str] = None,
    with_shadow: bool = True,
) -> List[str]:
    """Render an atom/water/metal sphere in either 2.5D satin-shaded or flat classic mode."""
    key = palette_key if palette_key in SPHERE_PALETTE else "C"
    hi, mid, sh, _ = SPHERE_PALETTE[key]
    rim = stroke_color or sh

    if style == "classic":
        return [
            f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{radius * 0.88:.1f}" '
            f'fill="{mid}" stroke="#FFFFFF" stroke-width="1.0"/>'
        ]

    elems = []
    if with_shadow:
        sp = p + SHADOW_OFFSET * (0.7 + 0.03 * radius)
        elems.append(
            f'<circle cx="{sp[0]:.1f}" cy="{sp[1]:.1f}" r="{radius * 1.03:.1f}" '
            f'fill="#0F172A" fill-opacity="0.12"/>'
        )
    elems.append(
        f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{radius:.1f}" '
        f'fill="{sh}" stroke="{rim}" stroke-width="0.9"/>'
    )
    m_x, m_y = p[0] - radius * 0.08, p[1] - radius * 0.08
    elems.append(f'<circle cx="{m_x:.1f}" cy="{m_y:.1f}" r="{radius * 0.87:.1f}" fill="{mid}"/>')
    s_x, s_y = p[0] - radius * 0.22, p[1] - radius * 0.22
    elems.append(f'<circle cx="{s_x:.1f}" cy="{s_y:.1f}" r="{radius * 0.54:.1f}" fill="{hi}" fill-opacity="0.72"/>')
    hx, hy = p[0] - radius * 0.34, p[1] - radius * 0.34
    hr = max(radius * 0.21, 1.0)
    elems.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{hr:.1f}" fill="#FFFFFF" fill-opacity="0.65"/>')
    return elems


def draw_cylinder_rod(
    a: np.ndarray,
    b: np.ndarray,
    tones: Tuple[str, str, str],
    width: float,
    style: str = "2.5d",
    shadow_list: Optional[List[str]] = None,
) -> List[str]:
    """Render one bond segment as a subtle 3D cylinder (or crisp flat rod in classic mode)."""
    dark_rim, mid_body, hi_ridge = tones
    v = b - a
    L = float(np.linalg.norm(v))
    if L < 1e-4:
        return []
    if style == "classic":
        return [
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="{mid_body}" stroke-width="{width * 0.78:.1f}" stroke-linecap="round"/>'
        ]

    u = v / L
    perp = np.array([-u[1], u[0]])
    if float(np.dot(perp, LIGHT_DIR)) < 0:
        perp = -perp

    if shadow_list is not None:
        sa, sb = a + SHADOW_OFFSET, b + SHADOW_OFFSET
        shadow_list.append(
            f'<line x1="{sa[0]:.1f}" y1="{sa[1]:.1f}" x2="{sb[0]:.1f}" y2="{sb[1]:.1f}" '
            f'stroke="#0F172A" stroke-opacity="0.10" stroke-width="{width + 1.2:.1f}" stroke-linecap="round"/>'
        )

    elems = [
        f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
        f'stroke="{dark_rim}" stroke-width="{width:.1f}" stroke-linecap="round"/>'
    ]
    ma, mb = a + perp * (width * 0.08), b + perp * (width * 0.08)
    elems.append(
        f'<line x1="{ma[0]:.1f}" y1="{ma[1]:.1f}" x2="{mb[0]:.1f}" y2="{mb[1]:.1f}" '
        f'stroke="{mid_body}" stroke-width="{width * 0.72:.1f}" stroke-linecap="round"/>'
    )
    ha, hb = a + perp * (width * 0.24), b + perp * (width * 0.24)
    elems.append(
        f'<line x1="{ha[0]:.1f}" y1="{ha[1]:.1f}" x2="{hb[0]:.1f}" y2="{hb[1]:.1f}" '
        f'stroke="{hi_ridge}" stroke-opacity="0.70" stroke-width="{max(width * 0.25, 0.9):.1f}" stroke-linecap="round"/>'
    )
    return elems


def draw_bond(
    p1: np.ndarray,
    p2: np.ndarray,
    order: int,
    tones: Tuple[str, str, str],
    base_width: float,
    style: str = "2.5d",
    shadow_list: Optional[List[str]] = None,
) -> List[str]:
    v = p2 - p1
    L = float(np.linalg.norm(v))
    if L < 1e-4:
        return []
    u = v / L
    perp = np.array([-u[1], u[0]])
    elems: List[str] = []
    if order == 1:
        elems.extend(draw_cylinder_rod(p1, p2, tones, base_width, style, shadow_list))
    elif order == 2:
        w2 = base_width * 0.66
        off = perp * (base_width * 0.76)
        for sgn in (-1, 1):
            elems.extend(draw_cylinder_rod(p1 + sgn * off, p2 + sgn * off, tones, w2, style, shadow_list))
    elif order == 3:
        w3 = base_width * 0.54
        off = perp * (base_width * 1.12)
        for sgn in (-1, 0, 1):
            elems.extend(draw_cylinder_rod(p1 + sgn * off, p2 + sgn * off, tones, w3, style, shadow_list))
    return elems


def draw_dashed_segment(
    p1: np.ndarray,
    p2: np.ndarray,
    color: str,
    width: float = 2.4,
    dash_len: float = 6.5,
    gap_len: float = 4.5,
) -> List[str]:
    """Explicit dashed line segments for universal crisp SVG rendering."""
    v = p2 - p1
    L = float(np.linalg.norm(v))
    if L < 1e-3:
        return []
    u = v / L
    elems = []
    pos = 0.0
    while pos < L:
        end = min(pos + dash_len, L)
        a = p1 + u * pos
        b = p1 + u * end
        elems.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="{color}" stroke-width="{width:.1f}" stroke-linecap="round"/>'
        )
        pos += dash_len + gap_len
    return elems


def draw_eyelash_arc(
    center: np.ndarray,
    face_angle: float,
    style: str = "2.5d",
    radius: float = 19.5,
    n_spokes: int = 9,
    spoke_len: float = 9.0,
) -> List[str]:
    """LigPlot brick-red spoked eyelash arc opening toward `face_angle`."""
    elems = []
    half_span = math.radians(56)
    start_a = face_angle - half_span
    end_a = face_angle + half_span
    p_start = center + radius * np.array([math.cos(start_a), math.sin(start_a)])
    p_end = center + radius * np.array([math.cos(end_a), math.sin(end_a)])

    if style == "2.5d":
        s_off = SHADOW_OFFSET * 0.65
        ps_s, pe_s = p_start + s_off, p_end + s_off
        elems.append(
            f'<path d="M {ps_s[0]:.1f} {ps_s[1]:.1f} A {radius:.1f} {radius:.1f} 0 0 1 {pe_s[0]:.1f} {pe_s[1]:.1f}" '
            f'fill="none" stroke="#0F172A" stroke-opacity="0.10" stroke-width="3.4" stroke-linecap="round"/>'
        )

    for k in range(n_spokes):
        t = k / max(n_spokes - 1, 1)
        a = start_a + t * (end_a - start_a)
        dir_v = np.array([math.cos(a), math.sin(a)])
        q1 = center + radius * dir_v
        q2 = center + (radius + spoke_len) * dir_v
        elems.append(
            f'<line x1="{q1[0]:.1f}" y1="{q1[1]:.1f}" x2="{q2[0]:.1f}" y2="{q2[1]:.1f}" '
            f'stroke="{HYDROPHOBIC_COLOR}" stroke-width="1.6" stroke-linecap="round"/>'
        )

    if style == "2.5d":
        elems.append(
            f'<path d="M {p_start[0]:.1f} {p_start[1]:.1f} A {radius:.1f} {radius:.1f} 0 0 1 {p_end[0]:.1f} {p_end[1]:.1f}" '
            f'fill="none" stroke="{HYDROPHOBIC_DARK}" stroke-width="3.1" stroke-linecap="round"/>'
        )
        hl_shift = LIGHT_DIR * 0.45
        ph_s, ph_e = p_start + hl_shift, p_end + hl_shift
        elems.append(
            f'<path d="M {ph_s[0]:.1f} {ph_s[1]:.1f} A {radius:.1f} {radius:.1f} 0 0 1 {ph_e[0]:.1f} {ph_e[1]:.1f}" '
            f'fill="none" stroke="{HYDROPHOBIC_LIGHT}" stroke-opacity="0.65" stroke-width="1.1" stroke-linecap="round"/>'
        )
    else:
        elems.append(
            f'<path d="M {p_start[0]:.1f} {p_start[1]:.1f} A {radius:.1f} {radius:.1f} 0 0 1 {p_end[0]:.1f} {p_end[1]:.1f}" '
            f'fill="none" stroke="{HYDROPHOBIC_COLOR}" stroke-width="2.4" stroke-linecap="round"/>'
        )
    return elems


def draw_ligand_atom_spokes(atom_xy: np.ndarray, dir_angle: float, r0: float = 8.5, r1: float = 15.0) -> List[str]:
    elems = []
    for deg in (-36, -18, 0, 18, 36):
        a = dir_angle + math.radians(deg)
        dv = np.array([math.cos(a), math.sin(a)])
        q1 = atom_xy + r0 * dv
        q2 = atom_xy + r1 * dv
        elems.append(
            f'<line x1="{q1[0]:.1f}" y1="{q1[1]:.1f}" x2="{q2[0]:.1f}" y2="{q2[1]:.1f}" '
            f'stroke="{HYDROPHOBIC_COLOR}" stroke-width="1.35" stroke-linecap="round"/>'
        )
    return elems


@dataclass
class PDBAtom:
    serial: int
    name: str
    resname: str
    chain: str
    resseq: int
    elem: str
    coords: np.ndarray
    record: str


def parse_pdb_atoms(pdb_path: Path) -> Dict[int, PDBAtom]:
    atoms: Dict[int, PDBAtom] = {}
    with open(pdb_path) as f:
        for line in f:
            if line.startswith(("ATOM  ", "HETATM")):
                serial = int(line[6:11])
                name = line[12:16].strip()
                resname = line[17:20].strip()
                chain = line[21].strip()
                resseq = int(line[22:26])
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
                elem = line[76:78].strip().upper()
                if not elem:
                    elem = "".join(c for c in name if c.isalpha())[:1].upper()
                atoms[serial] = PDBAtom(
                    serial=serial, name=name, resname=resname, chain=chain,
                    resseq=resseq, elem=elem, coords=np.array([x, y, z]),
                    record=line[:6].strip(),
                )
    return atoms


def ensure_pdb_path(struct_path: Path, tmp_dir: Path) -> Path:
    """Convert mmCIF/CIF to PDB automatically via OpenBabel when needed for PLIP."""
    if struct_path.suffix.lower() in {".cif", ".mmcif"}:
        out_pdb = tmp_dir / f"{struct_path.stem}_converted.pdb"
        obmol = next(pybel.readfile("mmcif", str(struct_path)))
        obmol.write("pdb", str(out_pdb), overwrite=True)
        return out_pdb
    return struct_path


def extract_ligand_rdkit(pdb_path: Path, resname: str, chain: str, resseq: int):
    lig_lines = []
    lig_serial_coords: Dict[int, Tuple[np.ndarray, str]] = {}
    with open(pdb_path) as f:
        for line in f:
            if line.startswith(("HETATM", "ATOM  ")):
                rn = line[17:20].strip()
                ch = line[21].strip()
                rq = int(line[22:26])
                if rn == resname and ch == chain and rq == resseq:
                    lig_lines.append(line)
                    ser = int(line[6:11])
                    aname = line[12:16].strip()
                    coords = np.array([
                        float(line[30:38]), float(line[38:46]), float(line[46:54])
                    ])
                    lig_serial_coords[ser] = (coords, aname)

    if not lig_lines:
        raise RuntimeError(f"No ligand atoms found for {resname}:{chain}:{resseq} in {pdb_path}")

    obmol = pybel.readstring("pdb", "".join(lig_lines))
    sdf = obmol.write("sdf")
    mol = Chem.MolFromMolBlock(sdf, removeHs=True)
    if mol is None:
        mol = Chem.MolFromPDBBlock("".join(lig_lines), removeHs=True, sanitize=False)
        if mol is None:
            raise RuntimeError(f"RDKit could not parse ligand {resname}:{chain}:{resseq}")
        Chem.SanitizeMol(mol, Chem.SanitizeFlags.SANITIZE_ALL ^ Chem.SanitizeFlags.SANITIZE_PROPERTIES)
    try:
        Chem.Kekulize(mol, clearAromaticFlags=False)
    except Exception:
        pass

    conf3d = mol.GetConformer()
    rd_to_3d: Dict[int, np.ndarray] = {}
    rd_to_pdbname: Dict[int, str] = {}
    serial_to_rd: Dict[int, int] = {}
    for i in range(mol.GetNumAtoms()):
        p = conf3d.GetAtomPosition(i)
        v = np.array([p.x, p.y, p.z])
        rd_to_3d[i] = v
        best_s, best_d, best_nm = None, 999.0, mol.GetAtomWithIdx(i).GetSymbol()
        for ser, (c3, nm) in lig_serial_coords.items():
            d = float(np.linalg.norm(v - c3))
            if d < best_d:
                best_d, best_s, best_nm = d, ser, nm
        if best_s is not None and best_d < 0.30:
            serial_to_rd[best_s] = i
            rd_to_pdbname[i] = best_nm
        else:
            rd_to_pdbname[i] = mol.GetAtomWithIdx(i).GetSymbol()

    rdDepictor.SetPreferCoordGen(True)
    AllChem.Compute2DCoords(mol)
    conf2d = mol.GetConformer()
    raw2d = np.array([[conf2d.GetAtomPosition(i).x, -conf2d.GetAtomPosition(i).y]
                      for i in range(mol.GetNumAtoms())])

    centered = raw2d - raw2d.mean(axis=0)
    if len(centered) >= 3:
        cov = np.cov(centered.T)
        eigvals, eigvecs = np.linalg.eigh(cov)
        major = eigvecs[:, np.argmax(eigvals)]
        angle = math.atan2(major[1], major[0])
        c, s = math.cos(-angle), math.sin(-angle)
        rot = np.array([[c, -s], [s, c]])
        aligned = centered @ rot.T
    else:
        aligned = centered

    return mol, aligned, rd_to_3d, rd_to_pdbname, serial_to_rd


def fit_3d_to_2d_projector(rd_to_3d: Dict[int, np.ndarray], xy_2d: np.ndarray):
    idxs = sorted(rd_to_3d.keys())
    X3 = np.array([rd_to_3d[i] for i in idxs])
    Y2 = np.array([xy_2d[i] for i in idxs])
    X_aug = np.hstack([X3, np.ones((len(X3), 1))])
    W, *_ = np.linalg.lstsq(X_aug, Y2, rcond=None)
    return lambda pt3: np.append(pt3, 1.0) @ W


# ─── Complete 20-Amino-Acid Explicit 2D Chemical Fragment Library ──────────────
def get_residue_fragment(resname: str, atom_name: str, interaction_kind: str = "hbond"):
    """Explicit 2D chemical stick fragments anchored at contacting atom/ring (0, 0), +x outward."""
    rn = resname.upper()
    an = (atom_name or "").upper()

    # Aromatic ring templates for pi-stacking / pi-cation
    if interaction_kind in ("pistacking", "pication") and rn in {"PHE", "TYR", "TRP", "HIS"}:
        if rn == "HIS":
            return (
                [("CG", "C", 0, 0), ("ND1", "N", 20, -14), ("CE1", "C", 42, -7),
                 ("NE2", "N", 42, 13), ("CD2", "C", 20, 18), ("CB", "C", 62, 20)],
                [(0, 1, 1), (1, 2, 2), (2, 3, 1), (3, 4, 1), (4, 0, 2), (3, 5, 1)],
            )
        if rn == "TYR":
            return (
                [("CZ", "C", 0, 0), ("CE1", "C", 18, -15), ("CD1", "C", 42, -15),
                 ("CG", "C", 54, 0), ("CD2", "C", 42, 15), ("CE2", "C", 18, 15), ("OH", "O", -22, 0)],
                [(0, 1, 2), (1, 2, 1), (2, 3, 2), (3, 4, 1), (4, 5, 2), (5, 0, 1), (0, 6, 1)],
            )
        if rn == "TRP":
            return (
                [("CE2", "C", 0, 0), ("CD2", "C", 18, -15), ("CE3", "C", 42, -15),
                 ("CZ3", "C", 54, 0), ("CH2", "C", 42, 15), ("CZ2", "C", 18, 15), ("NE1", "N", -16, 16)],
                [(0, 1, 2), (1, 2, 1), (2, 3, 2), (3, 4, 1), (4, 5, 2), (5, 0, 1), (0, 6, 1)],
            )
        # PHE phenyl ring
        return (
            [("CZ", "C", 0, 0), ("CE1", "C", 18, -15), ("CD1", "C", 42, -15),
             ("CG", "C", 54, 0), ("CD2", "C", 42, 15), ("CE2", "C", 18, 15), ("CB", "C", 76, 0)],
            [(0, 1, 2), (1, 2, 1), (2, 3, 2), (3, 4, 1), (4, 5, 2), (5, 0, 1), (3, 6, 1)],
        )

    # Peptide backbone amide N or carbonyl O
    if an in {"N", "O", "C"}:
        if an == "N":
            return (
                [("N", "N", 0, 0), ("CA", "C", 28, -12), ("C", "C", 54, 2), ("O", "O", 54, 28)],
                [(0, 1, 1), (1, 2, 1), (2, 3, 2)],
            )
        return (
            [("O", "O", 0, 0), ("C", "C", 26, 0), ("CA", "C", 44, -18), ("N", "N", 44, 18)],
            [(0, 1, 2), (1, 2, 1), (1, 3, 1)],
        )

    if rn == "HIS":
        an_use = an if an in {"NE2", "ND1"} else "NE2"
        other_n = "ND1" if an_use == "NE2" else "NE2"
        return (
            [(an_use, "N", 0, 0), ("CE1", "C", 22, -16), (other_n, "N", 46, -7),
             ("CG", "C", 46, 17), ("CD2", "C", 22, 22), ("CB", "C", 69, 26)],
            [(0, 1, 2), (1, 2, 1), (2, 3, 1), (3, 4, 2), (4, 0, 1), (3, 5, 1)],
        )
    if rn == "ARG":
        an_use = an if an in {"NH1", "NH2", "NE"} else "NH1"
        return (
            [(an_use, "N", 0, 0), ("CZ", "C", 26, 0), ("NH2" if an_use != "NH2" else "NH1", "N", 42, -18),
             ("NE", "N", 44, 16), ("CD", "C", 68, 16)],
            [(0, 1, 2), (1, 2, 1), (1, 3, 1), (3, 4, 1)],
        )
    if rn == "LYS":
        return (
            [("NZ", "N", 0, 0), ("CE", "C", 28, 0), ("CD", "C", 50, -14), ("CG", "C", 72, -4)],
            [(0, 1, 1), (1, 2, 1), (2, 3, 1)],
        )
    if rn == "THR":
        return (
            [("OG1", "O", 0, 0), ("CB", "C", 28, 0), ("CG2", "C", 45, -19), ("CA", "C", 45, 19)],
            [(0, 1, 1), (1, 2, 1), (1, 3, 1)],
        )
    if rn == "SER":
        return (
            [("OG", "O", 0, 0), ("CB", "C", 28, 0), ("CA", "C", 49, -14)],
            [(0, 1, 1), (1, 2, 1)],
        )
    if rn in {"ASP", "GLU"}:
        o1 = an if an.startswith("O") else ("OD1" if rn == "ASP" else "OE1")
        o2 = ("OD2" if o1 == "OD1" else "OD1") if rn == "ASP" else ("OE2" if o1 == "OE1" else "OE1")
        return (
            [(o1, "O", 0, 0), ("CG" if rn == "ASP" else "CD", "C", 26, 0),
             (o2, "O", 40, 21), ("CB" if rn == "ASP" else "CG", "C", 45, -16)],
            [(0, 1, 1), (1, 2, 2), (1, 3, 1)],
        )
    if rn in {"ASN", "GLN"}:
        elem = "O" if an.startswith("O") else "N"
        a1 = an or (("OD1" if elem == "O" else "ND2") if rn == "ASN" else ("OE1" if elem == "O" else "NE2"))
        other = ("ND2", "N") if (rn == "ASN" and elem == "O") else (
            ("OD1", "O") if rn == "ASN" else (("NE2", "N") if elem == "O" else ("OE1", "O"))
        )
        return (
            [(a1, elem, 0, 0), ("CG" if rn == "ASN" else "CD", "C", 26, 0),
             (other[0], other[1], 40, 21), ("CB" if rn == "ASN" else "CG", "C", 45, -16)],
            [(0, 1, 2 if elem == "O" else 1), (1, 2, 1 if elem == "O" else 2), (1, 3, 1)],
        )
    if rn == "TYR":
        return (
            [("OH", "O", 0, 0), ("CZ", "C", 24, 0), ("CE1", "C", 38, -16), ("CD1", "C", 60, -16),
             ("CG", "C", 72, 0), ("CD2", "C", 60, 16), ("CE2", "C", 38, 16)],
            [(0, 1, 1), (1, 2, 2), (2, 3, 1), (3, 4, 2), (4, 5, 1), (5, 6, 2), (6, 1, 1)],
        )
    if rn == "TRP":
        return (
            [("NE1", "N", 0, 0), ("CD1", "C", 22, -16), ("CG", "C", 44, -8),
             ("CD2", "C", 44, 14), ("CE2", "C", 22, 20)],
            [(0, 1, 1), (1, 2, 2), (2, 3, 1), (3, 4, 2), (4, 0, 1)],
        )
    if rn == "CYS":
        return (
            [("SG", "S", 0, 0), ("CB", "C", 28, 0), ("CA", "C", 49, -14)],
            [(0, 1, 1), (1, 2, 1)],
        )
    if rn == "MET":
        return (
            [("SD", "S", 0, 0), ("CE", "C", 22, -18), ("CG", "C", 26, 14), ("CB", "C", 50, 14)],
            [(0, 1, 1), (0, 2, 1), (2, 3, 1)],
        )
    elem = an[0] if an and an[0] in SPHERE_PALETTE else "N"
    return (
        [(an or elem, elem, 0, 0), ("C1", "C", 28, 0), ("C2", "C", 49, -14)],
        [(0, 1, 1), (1, 2, 1)],
    )


def point_to_segment_vec(pt: np.ndarray, a: np.ndarray, b: np.ndarray) -> Tuple[float, np.ndarray]:
    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom < 1e-6:
        diff = pt - a
        return float(np.linalg.norm(diff)), diff
    t = float(np.clip(np.dot(pt - a, ab) / denom, 0.0, 1.0))
    closest = a + t * ab
    diff = pt - closest
    return float(np.linalg.norm(diff)), diff


def segments_intersect(a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray) -> bool:
    def ccw(p1: np.ndarray, p2: np.ndarray, p3: np.ndarray) -> float:
        return float((p3[1] - p1[1]) * (p2[0] - p1[0]) - (p2[1] - p1[1]) * (p3[0] - p1[0]))
    return (ccw(a, c, d) * ccw(b, c, d) < 0) and (ccw(a, b, c) * ccw(a, b, d) < 0)


def uncross_direct_links(nodes: List[dict]) -> None:
    direct = [
        n for n in nodes
        if n["kind"] in ("hbond", "saltbridge", "pistacking", "pication", "halogen")
        and "via_water" not in n and "via_metal" not in n
    ]
    for _ in range(12):
        swapped = False
        for i in range(len(direct)):
            for j in range(i + 1, len(direct)):
                a, b = direct[i], direct[j]
                if segments_intersect(a["anchor_xy"], a["pos"], b["anchor_xy"], b["pos"]):
                    a["pos"], b["pos"] = b["pos"].copy(), a["pos"].copy()
                    swapped = True
        if not swapped:
            break


def resolve_positions(nodes: List[dict], lig_points: np.ndarray, W: float, H: float) -> None:
    lig_center = lig_points.mean(axis=0)
    margin_x, margin_y = 115.0, 82.0

    for _ in range(160):
        segments: List[Tuple[np.ndarray, np.ndarray]] = []
        for nd in nodes:
            if nd["kind"] in ("hbond", "saltbridge", "pistacking", "pication", "halogen"):
                src = nd["via_water"]["pos"] if "via_water" in nd else (
                    nd["via_metal"]["pos"] if "via_metal" in nd else nd["anchor_xy"]
                )
                segments.append((src, nd["pos"]))
            elif nd["kind"] in ("water", "metal"):
                segments.append((nd["anchor_xy"], nd["pos"]))

        for nd in nodes:
            pos = nd["pos"]
            dists = np.linalg.norm(lig_points - pos, axis=1)
            j = int(np.argmin(dists))
            if dists[j] < nd["lig_clear"]:
                diff = pos - lig_points[j]
                norm = float(np.linalg.norm(diff))
                if norm < 1e-3:
                    diff = pos - lig_center
                    norm = float(np.linalg.norm(diff)) + 1e-3
                pos += (diff / norm) * (nd["lig_clear"] - dists[j]) * 0.55

            target = nd["anchor_xy"]
            dvec = pos - target
            d = float(np.linalg.norm(dvec))
            ideal = nd["ideal_dist"]
            if d > ideal * 1.18:
                pos -= (dvec / d) * (d - ideal * 1.18) * 0.14
            elif d < ideal * 0.86 and d > 1e-3:
                pos += (dvec / d) * (ideal * 0.86 - d) * 0.18

            if nd["kind"] == "hydrophobic":
                for sa, sb in segments:
                    sd, sdiff = point_to_segment_vec(pos, sa, sb)
                    if sd < 52.0:
                        su = sdiff / (sd + 1e-6) if sd > 1e-3 else np.array([1.0, 0.0])
                        pos += su * (52.0 - sd) * 0.45

        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                a, b = nodes[i], nodes[j]
                diff = b["pos"] - a["pos"]
                d = float(np.linalg.norm(diff))
                req = a["radius"] + b["radius"]
                if d < req:
                    u = diff / d if d > 1e-3 else np.array([math.cos(i * 1.7 + j), math.sin(i * 1.7 + j)])
                    push = (req - d) * 0.52
                    wa = 0.28 if a["kind"] != "hydrophobic" and b["kind"] == "hydrophobic" else 0.5
                    wb = 1.0 - wa
                    a["pos"] -= u * push * wa
                    b["pos"] += u * push * wb

        for nd in nodes:
            nd["pos"][0] = float(np.clip(nd["pos"][0], margin_x, W - margin_x))
            nd["pos"][1] = float(np.clip(nd["pos"][1], margin_y + 18, H - margin_y - 42))


def _ligand_atom_count(interaction_set) -> int:
    lig = interaction_set.ligand
    if hasattr(lig, "heavy_atoms") and isinstance(lig.heavy_atoms, int):
        return lig.heavy_atoms
    mol = getattr(lig, "mol", None)
    if mol is not None and hasattr(mol, "atoms"):
        return len(mol.atoms)
    return len(getattr(lig, "members", []))


def choose_site(plip_mol: PDBComplex, site: Optional[str], ligand_name: Optional[str]) -> str:
    sites = list(plip_mol.interaction_sets.keys())
    if not sites:
        raise RuntimeError("PLIP detected no protein-ligand binding sites in this structure.")
    if site:
        if site in plip_mol.interaction_sets:
            return site
        raise KeyError(f"Requested site '{site}' not found. Available sites: {sites}")
    if ligand_name:
        matches = [k for k in sites if k.split(":")[0].upper() == ligand_name.upper()]
        if matches:
            return matches[0]
        raise KeyError(f"Ligand '{ligand_name}' not found. Available sites: {sites}")
    # Auto-select the largest non-buffer/non-ion ligand site
    non_buf = [k for k in sites if k.split(":")[0].upper() not in SOLVENT_AND_BUFFER]
    candidates = non_buf or sites
    return max(candidates, key=lambda k: _ligand_atom_count(plip_mol.interaction_sets[k]))


def render_ligplot(
    structure_path: Path,
    out_svg: Path,
    out_png: Optional[Path] = None,
    out_json: Optional[Path] = None,
    site: Optional[str] = None,
    ligand_name: Optional[str] = None,
    style: str = "2.5d",
    hydrophobic_mode: str = "ligplot",
    vdw_cutoff: float = 3.9,
    max_hydrophobic: int = 12,
    hbond_cutoff: Optional[float] = None,
    dpi_scale: float = 2.6,
    title: Optional[str] = None,
) -> dict:
    """Analyze a protein-ligand complex with PLIP and render a LigPlot-style SVG/PNG."""
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    pdb_path = ensure_pdb_path(structure_path, out_svg.parent)
    pdb_atoms = parse_pdb_atoms(pdb_path)

    plip_mol = PDBComplex()
    plip_mol.load_pdb(str(pdb_path))
    plip_mol.analyze()
    site_id = choose_site(plip_mol, site, ligand_name)
    resname, chain, resseq_s = site_id.split(":")
    resseq = int(resseq_s)
    s = plip_mol.interaction_sets[site_id]

    mol, aligned2d, rd_to_3d, rd_to_pdbname, serial_to_rd = extract_ligand_rdkit(
        pdb_path, resname, chain, resseq
    )

    W, H = 1140.0, 860.0
    span_x = max(float(aligned2d[:, 0].max() - aligned2d[:, 0].min()), 1.0)
    span_y = max(float(aligned2d[:, 1].max() - aligned2d[:, 1].min()), 1.0)
    scale = max(min(370.0 / span_x, 245.0 / span_y, 58.0), 32.0)
    center_canvas = np.array([W * 0.49, H * 0.50])
    xy = aligned2d * scale + center_canvas

    project_3d = fit_3d_to_2d_projector(rd_to_3d, xy)
    lig_center = xy.mean(axis=0)

    def rd_idx_from_orig(orig_idx: int, fallback_coords=None) -> int:
        if orig_idx in serial_to_rd:
            return serial_to_rd[orig_idx]
        if fallback_coords is not None:
            c = np.array(fallback_coords)
            return min(rd_to_3d.keys(), key=lambda i: float(np.linalg.norm(rd_to_3d[i] - c)))
        return 0

    def outward_unit(target_xy: np.ndarray, pcoords: Optional[np.ndarray], lig_idx: Optional[int] = None) -> np.ndarray:
        if lig_idx is not None:
            nbrs = [n.GetIdx() for n in mol.GetAtomWithIdx(lig_idx).GetNeighbors()]
            out_bis = (
                -np.mean([xy[n] - target_xy for n in nbrs], axis=0)
                if nbrs else (target_xy - lig_center)
            )
            out_bis = out_bis / (np.linalg.norm(out_bis) + 1e-6)
        else:
            out_bis = (target_xy - lig_center) / (np.linalg.norm(target_xy - lig_center) + 1e-6)
        if pcoords is not None:
            proj = project_3d(np.array(pcoords))
            pvec = proj - target_xy
            if np.linalg.norm(pvec) > 5.0:
                pu = pvec / np.linalg.norm(pvec)
                if float(np.dot(pu, out_bis)) > -0.2:
                    v = pu * 0.6 + out_bis * 0.6
                    return v / (np.linalg.norm(v) + 1e-6)
        return out_bis

    directional_res_keys = set()
    nodes: List[dict] = []
    water_nodes: List[dict] = []
    metal_hubs: Dict[int, dict] = {}
    report_records: List[dict] = []

    # 1. Direct Hydrogen Bonds
    seen_hb = set()
    for hb in list(s.hbonds_pdon) + list(s.hbonds_ldon):
        if hbond_cutoff is not None and hb.distance_ad > hbond_cutoff:
            continue
        lig_orig = hb.a_orig_idx if hb.protisdon else hb.d_orig_idx
        prot_orig = hb.d_orig_idx if hb.protisdon else hb.a_orig_idx
        lig_idx = rd_idx_from_orig(lig_orig, hb.a.coords if hb.protisdon else hb.d.coords)
        patom = pdb_atoms.get(prot_orig)
        atom_name = patom.name if patom else ("N" if hb.protisdon else "O")
        res_key = (hb.restype, hb.resnr, hb.reschain)
        sig = (res_key, atom_name, lig_idx)
        if sig in seen_hb:
            continue
        seen_hb.add(sig)
        directional_res_keys.add(res_key)

        target_xy = xy[lig_idx]
        out_u = outward_unit(target_xy, patom.coords if patom else None, lig_idx)
        nodes.append({
            "kind": "hbond", "resname": hb.restype, "resnr": hb.resnr, "chain": hb.reschain,
            "atom_name": atom_name, "lig_idx": lig_idx, "anchor_xy": target_xy,
            "dist": float(hb.distance_ad), "pos": target_xy + out_u * 126.0,
            "ideal_dist": 126.0, "lig_clear": 92.0, "radius": 76.0,
        })
        report_records.append({
            "type": "hydrogen_bond", "residue": fmt_res(hb.restype, hb.resnr, hb.reschain),
            "protein_atom": atom_name, "ligand_atom": rd_to_pdbname.get(lig_idx, ""),
            "distance_A": round(float(hb.distance_ad), 2), "protein_is_donor": bool(hb.protisdon),
        })

    # 2. Water Bridges
    for wb in s.water_bridges:
        lig_orig = wb.a_orig_idx if wb.protisdon else wb.d_orig_idx
        prot_orig = wb.d_orig_idx if wb.protisdon else wb.a_orig_idx
        lig_idx = rd_idx_from_orig(lig_orig, wb.a.coords if wb.protisdon else wb.d.coords)
        patom = pdb_atoms.get(prot_orig)
        watom = pdb_atoms.get(wb.water_orig_idx)
        atom_name = patom.name if patom else "O"
        water_label = f"HOH{watom.resseq}" if watom else "HOH"
        res_key = (wb.restype, wb.resnr, wb.reschain)
        directional_res_keys.add(res_key)

        target_xy = xy[lig_idx]
        out_u = outward_unit(target_xy, watom.coords if watom else None, lig_idx)
        w_dist_lig = float(wb.distance_aw if wb.protisdon else wb.distance_dw)
        w_dist_prot = float(wb.distance_dw if wb.protisdon else wb.distance_aw)

        w_node = {
            "kind": "water", "label": water_label, "lig_idx": lig_idx, "anchor_xy": target_xy,
            "dist_lig": w_dist_lig, "dist_prot": w_dist_prot, "pos": target_xy + out_u * 98.0,
            "ideal_dist": 98.0, "lig_clear": 78.0, "radius": 48.0,
        }
        p_node = {
            "kind": "hbond", "via_water": w_node, "resname": wb.restype, "resnr": wb.resnr,
            "chain": wb.reschain, "atom_name": atom_name, "lig_idx": lig_idx,
            "anchor_xy": target_xy + out_u * 98.0, "dist": w_dist_prot,
            "pos": target_xy + out_u * 202.0, "ideal_dist": 108.0, "lig_clear": 144.0, "radius": 76.0,
        }
        w_node["prot_node"] = p_node
        nodes.extend([w_node, p_node])
        water_nodes.append(w_node)
        report_records.append({
            "type": "water_bridge", "residue": fmt_res(wb.restype, wb.resnr, wb.reschain),
            "protein_atom": atom_name, "water": water_label, "ligand_atom": rd_to_pdbname.get(lig_idx, ""),
            "distance_lig_water_A": round(w_dist_lig, 2), "distance_prot_water_A": round(w_dist_prot, 2),
        })

    # 3. Metal Complexes
    for mc in s.metal_complexes:
        m_orig = mc.metal_orig_idx
        matom = pdb_atoms.get(m_orig)
        tatom = pdb_atoms.get(mc.target_orig_idx)
        if m_orig not in metal_hubs:
            mcoords = np.array(mc.metal.coords)
            best_i, best_d = 0, 999.0
            for idx, c3 in rd_to_3d.items():
                if mol.GetAtomWithIdx(idx).GetSymbol() in {"N", "O", "S"}:
                    d = float(np.linalg.norm(c3 - mcoords))
                    if d < best_d:
                        best_d, best_i = d, idx
            target_xy = xy[best_i]
            out_u = outward_unit(target_xy, mcoords, best_i)
            m_label = f"{mc.metal_type}{matom.resseq}" if matom else mc.metal_type
            hub = {
                "kind": "metal", "metal_type": mc.metal_type, "label": m_label,
                "lig_idx": best_i, "anchor_xy": target_xy, "dist_lig": best_d,
                "pos": target_xy + out_u * 98.0, "ideal_dist": 98.0,
                "lig_clear": 76.0, "radius": 48.0, "coord_nodes": [],
            }
            metal_hubs[m_orig] = hub
            nodes.append(hub)

        hub = metal_hubs[m_orig]
        res_key = (mc.restype, mc.resnr, mc.reschain)
        directional_res_keys.add(res_key)
        atom_name = tatom.name if tatom else mc.target_type
        spread_idx = len(hub["coord_nodes"])
        base_u = hub["pos"] - hub["anchor_xy"]
        base_ang = math.atan2(base_u[1], base_u[0])
        fan_offsets = [0.0, -0.84, 0.84, -1.42, 1.42]
        ang = base_ang + fan_offsets[spread_idx % len(fan_offsets)]
        c_node = {
            "kind": "hbond", "via_metal": hub, "resname": mc.restype, "resnr": mc.resnr,
            "chain": mc.reschain, "atom_name": atom_name, "lig_idx": hub["lig_idx"],
            "anchor_xy": hub["pos"], "dist": float(mc.distance),
            "pos": hub["pos"] + np.array([math.cos(ang), math.sin(ang)]) * 116.0,
            "ideal_dist": 116.0, "lig_clear": 146.0, "radius": 76.0,
        }
        hub["coord_nodes"].append(c_node)
        nodes.append(c_node)
        report_records.append({
            "type": "metal_coordination", "metal": hub["label"],
            "residue": fmt_res(mc.restype, mc.resnr, mc.reschain),
            "protein_atom": atom_name, "distance_A": round(float(mc.distance), 2),
        })

    # 4. Salt Bridges
    for sb in list(s.saltbridge_lneg) + list(s.saltbridge_pneg):
        res_key = (sb.restype, sb.resnr, sb.reschain)
        if res_key in directional_res_keys:
            continue
        directional_res_keys.add(res_key)
        lig_idx = rd_idx_from_orig(-1, sb.lig.center)
        target_xy = xy[lig_idx]
        p_center = np.array(sb.positive.center if sb.protispos else sb.negative.center)
        out_u = outward_unit(target_xy, p_center, lig_idx)
        aname = "NZ" if sb.restype == "LYS" else ("NH1" if sb.restype == "ARG" else "OD1")
        nodes.append({
            "kind": "saltbridge", "resname": sb.restype, "resnr": sb.resnr, "chain": sb.reschain,
            "atom_name": aname, "lig_idx": lig_idx, "anchor_xy": target_xy,
            "dist": float(sb.distance), "pos": target_xy + out_u * 130.0,
            "ideal_dist": 130.0, "lig_clear": 94.0, "radius": 76.0,
        })
        report_records.append({
            "type": "salt_bridge", "residue": fmt_res(sb.restype, sb.resnr, sb.reschain),
            "distance_A": round(float(sb.distance), 2),
        })

    # 5. pi-pi Stacking & pi-Cation
    for pi in s.pistacking:
        res_key = (pi.restype, pi.resnr, pi.reschain)
        if res_key in directional_res_keys:
            continue
        directional_res_keys.add(res_key)
        # Anchor at 2D centroid of ligand ring atoms
        ring_rd = [rd_idx_from_orig(idx) for idx in getattr(pi.ligandring, "atoms_orig_idx", [])]
        target_xy = np.mean([xy[i] for i in ring_rd], axis=0) if ring_rd else xy[rd_idx_from_orig(-1, pi.ligandring.center)]
        out_u = outward_unit(target_xy, pi.proteinring.center)
        nodes.append({
            "kind": "pistacking", "resname": pi.restype, "resnr": pi.resnr, "chain": pi.reschain,
            "atom_name": "CG", "lig_idx": ring_rd[0] if ring_rd else 0, "anchor_xy": target_xy,
            "dist": float(pi.distance), "pos": target_xy + out_u * 132.0,
            "ideal_dist": 132.0, "lig_clear": 96.0, "radius": 78.0,
        })
        report_records.append({
            "type": "pi_stacking", "residue": fmt_res(pi.restype, pi.resnr, pi.reschain),
            "stacking_type": getattr(pi, "type", ""), "distance_A": round(float(pi.distance), 2),
        })

    for pc in list(s.pication_laro) + list(s.pication_paro):
        res_key = (pc.restype, pc.resnr, pc.reschain)
        if res_key in directional_res_keys:
            continue
        directional_res_keys.add(res_key)
        lig_center_3d = pc.ring.center if pc.protcharged else pc.charge.center
        prot_center_3d = pc.charge.center if pc.protcharged else pc.ring.center
        lig_idx = rd_idx_from_orig(-1, lig_center_3d)
        target_xy = xy[lig_idx]
        out_u = outward_unit(target_xy, prot_center_3d, lig_idx)
        aname = "NZ" if pc.restype == "LYS" else ("NH1" if pc.restype == "ARG" else "CG")
        nodes.append({
            "kind": "pication", "resname": pc.restype, "resnr": pc.resnr, "chain": pc.reschain,
            "atom_name": aname, "lig_idx": lig_idx, "anchor_xy": target_xy,
            "dist": float(pc.distance), "pos": target_xy + out_u * 132.0,
            "ideal_dist": 132.0, "lig_clear": 96.0, "radius": 78.0,
        })
        report_records.append({
            "type": "pi_cation", "residue": fmt_res(pc.restype, pc.resnr, pc.reschain),
            "distance_A": round(float(pc.distance), 2),
        })

    # 6. Halogen Bonds
    for xb in s.halogen_bonds:
        res_key = (xb.restype, xb.resnr, xb.reschain)
        if res_key in directional_res_keys:
            continue
        directional_res_keys.add(res_key)
        lig_idx = rd_idx_from_orig(xb.don_orig_idx, xb.don.x.coords)
        patom = pdb_atoms.get(xb.acc_orig_idx)
        target_xy = xy[lig_idx]
        out_u = outward_unit(target_xy, patom.coords if patom else None, lig_idx)
        nodes.append({
            "kind": "halogen", "resname": xb.restype, "resnr": xb.resnr, "chain": xb.reschain,
            "atom_name": patom.name if patom else "O", "lig_idx": lig_idx, "anchor_xy": target_xy,
            "dist": float(xb.distance), "pos": target_xy + out_u * 126.0,
            "ideal_dist": 126.0, "lig_clear": 92.0, "radius": 76.0,
        })
        report_records.append({
            "type": "halogen_bond", "residue": fmt_res(xb.restype, xb.resnr, xb.reschain),
            "distance_A": round(float(xb.distance), 2),
        })

    # 7. Hydrophobic Contacts (PLIP + optional LigPlot-standard <= 3.9 A VdW non-bonded)
    hydro_res_map: Dict[Tuple[str, int, str], Tuple[float, int, np.ndarray]] = {}
    for hc in s.hydrophobic_contacts:
        rk = (hc.restype, hc.resnr, hc.reschain)
        if rk in directional_res_keys:
            continue
        lig_idx = rd_idx_from_orig(hc.ligatom_orig_idx, hc.ligatom.coords)
        patom = pdb_atoms.get(hc.bsatom_orig_idx)
        pcoords = patom.coords if patom else np.array(hc.bsatom.coords)
        if rk not in hydro_res_map or hc.distance < hydro_res_map[rk][0]:
            hydro_res_map[rk] = (float(hc.distance), lig_idx, pcoords)

    if hydrophobic_mode == "ligplot":
        lig_coords_arr = np.array([rd_to_3d[i] for i in range(mol.GetNumAtoms())])
        for pa in pdb_atoms.values():
            if pa.record != "ATOM" or pa.elem == "H":
                continue
            rk = (pa.resname, pa.resseq, pa.chain)
            if rk in directional_res_keys:
                continue
            dists = np.linalg.norm(lig_coords_arr - pa.coords, axis=1)
            j = int(np.argmin(dists))
            dmin = float(dists[j])
            if dmin <= vdw_cutoff:
                if rk not in hydro_res_map or dmin < hydro_res_map[rk][0]:
                    hydro_res_map[rk] = (dmin, j, pa.coords)

    for rk, (dist_v, lig_idx, pcoords) in sorted(hydro_res_map.items(), key=lambda kv: kv[1][0])[:max_hydrophobic]:
        res_t, res_n, res_c = rk
        target_xy = xy[lig_idx]
        out_u = outward_unit(target_xy, pcoords)
        nodes.append({
            "kind": "hydrophobic", "resname": res_t, "resnr": res_n, "chain": res_c,
            "lig_idx": lig_idx, "anchor_xy": target_xy, "dist": dist_v,
            "pos": target_xy + out_u * 124.0, "ideal_dist": 124.0, "lig_clear": 98.0, "radius": 62.0,
        })
        report_records.append({
            "type": "hydrophobic", "residue": fmt_res(res_t, res_n, res_c),
            "ligand_atom": rd_to_pdbname.get(lig_idx, ""), "distance_A": round(dist_v, 2),
        })

    # Uncross direct links + two-stage collision solver
    uncross_direct_links(nodes)
    resolve_positions(nodes, xy, W, H)
    for wn in water_nodes:
        wn["prot_node"]["anchor_xy"] = wn["pos"]
    for hub in metal_hubs.values():
        for cn in hub["coord_nodes"]:
            cn["anchor_xy"] = hub["pos"]
    uncross_direct_links(nodes)
    resolve_positions(nodes, xy, W, H)

    # ─── Assemble Universal SVG 1.1 ──────────────────────────────────────────
    svg: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(W)}" height="{int(H)}" '
        f'viewBox="0 0 {int(W)} {int(H)}" font-family="Helvetica, Arial, Liberation Sans, DejaVu Sans, sans-serif">',
        '<rect width="100%" height="100%" fill="#FFFFFF"/>',
    ]

    heading = title or f"{structure_path.stem} · {resname} {resseq} ({chain})"
    svg.append(f'<text x="32" y="40" font-size="20" font-weight="700" fill="{TEXT_PRIMARY}">{esc(heading)}</text>')
    subtitle = "PLIP + RDKit · LigPlot-style 2.5D Diagram" if style == "2.5d" else "PLIP + RDKit · LigPlot-style 2D Diagram"
    svg.append(f'<text x="{int(W)-32}" y="40" text-anchor="end" font-size="13" fill="#64748B">{esc(subtitle)}</text>')

    bond_shadows: List[str] = []
    ligand_bond_svg: List[str] = []
    for bond in mol.GetBonds():
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        bt = bond.GetBondType()
        order = 3 if bt == Chem.BondType.TRIPLE else (2 if bt == Chem.BondType.DOUBLE else 1)
        ligand_bond_svg.extend(draw_bond(xy[i], xy[j], order, LIGAND_BOND_TONES, 4.6, style, bond_shadows))

    res_bond_svg: List[str] = []
    res_atom_svg: List[str] = []
    res_label_svg: List[str] = []
    for nd in nodes:
        if nd["kind"] not in ("hbond", "saltbridge", "pistacking", "pication", "halogen"):
            continue
        anchor = nd["pos"]
        src = nd["via_water"]["pos"] if "via_water" in nd else (
            nd["via_metal"]["pos"] if "via_metal" in nd else nd["anchor_xy"]
        )
        out_v = anchor - src
        out_ang = math.atan2(out_v[1], out_v[0])
        ca, sa = math.cos(out_ang), math.sin(out_ang)
        R = np.array([[ca, -sa], [sa, ca]])

        frag_atoms, frag_bonds = get_residue_fragment(nd["resname"], nd["atom_name"], nd["kind"])
        pts = [anchor + R @ np.array([ax, ay], dtype=float) for (_, _, ax, ay) in frag_atoms]

        for bi, bj, bo in frag_bonds:
            res_bond_svg.extend(draw_bond(pts[bi], pts[bj], bo, RESIDUE_BOND_TONES, 3.8, style, bond_shadows))

        for k, (aname, elem, _, _) in enumerate(frag_atoms):
            ekey = elem.upper() if elem.upper() in SPHERE_PALETTE else "C"
            pt = pts[k]
            rad = 6.2 if k == 0 else (5.6 if ekey != "C" else 4.2)
            res_atom_svg.extend(draw_sphere(pt, rad, ekey, style=style))
            if k == 0 and nd["kind"] != "pistacking":
                off_d = np.array([math.cos(out_ang + 1.32), math.sin(out_ang + 1.32)]) * 18.0
                lp = pt + off_d
                res_label_svg.extend(
                    svg_text_halo(lp[0], lp[1] + 4.0, aname, size=11.5, fill=SPHERE_PALETTE[ekey][3], weight="700", halo_pad=2.0)
                )

        frag_center = np.mean(pts, axis=0)
        far_pt = max(pts, key=lambda q: float(np.dot(q - anchor, np.array([ca, sa]))))
        lbl_pos = frag_center + np.array([ca, sa]) * (float(np.linalg.norm(far_pt - frag_center)) + 26.0)
        lbl_pos[0] = float(np.clip(lbl_pos[0], 68, W - 68))
        lbl_pos[1] = float(np.clip(lbl_pos[1], 64, H - 68))
        res_text = fmt_res(nd["resname"], nd["resnr"], nd["chain"])
        res_label_svg.extend(
            svg_text_halo(lbl_pos[0], lbl_pos[1] + 5.0, res_text, size=15.0, fill=TEXT_RESIDUE, weight="700", halo_pad=3.0)
        )

    # Layer 0: Soft Ground Shadows
    if style == "2.5d":
        svg.append('<g id="ambient-shadows">')
        svg.extend(bond_shadows)
        svg.append("</g>")

    # Layer 1: Hydrophobic radial spokes on contacting ligand atoms
    svg.append('<g id="ligand-hydrophobic-spokes">')
    spoken_atoms = set()
    for nd in nodes:
        if nd["kind"] == "hydrophobic":
            li = nd["lig_idx"]
            if li not in spoken_atoms:
                spoken_atoms.add(li)
                dv = nd["pos"] - xy[li]
                svg.extend(draw_ligand_atom_spokes(xy[li], math.atan2(dv[1], dv[0])))
    svg.append("</g>")

    # Layer 2: Interaction Lines
    svg.append('<g id="interaction-lines">')

    def draw_edge(p1: np.ndarray, p2: np.ndarray, dist_val: float,
                  color: str, dashed: bool = True, trim1: float = 11.0, trim2: float = 11.0):
        v = p2 - p1
        L = float(np.linalg.norm(v))
        if L < trim1 + trim2 + 4:
            a, b = p1, p2
        else:
            u = v / L
            a, b = p1 + u * trim1, p2 - u * trim2
        if dashed:
            svg.extend(draw_dashed_segment(a, b, color, width=2.4, dash_len=6.5, gap_len=4.5))
        else:
            svg.extend(draw_cylinder_rod(a, b, METAL_BOND_TONES, width=3.2, style=style))
        mid = (a + b) * 0.5
        svg.extend(svg_text_halo(mid[0], mid[1] + 4.5, f"{dist_val:.2f}", size=13.0, fill=color, weight="700", halo_pad=2.8))

    used_kinds = set()
    for nd in nodes:
        k = nd["kind"]
        if k == "hbond":
            if "via_water" in nd:
                draw_edge(nd["via_water"]["pos"], nd["pos"], nd["dist"], HBOND_COLOR, True, 14.0, 10.0)
            elif "via_metal" in nd:
                draw_edge(nd["via_metal"]["pos"], nd["pos"], nd["dist"], METAL_BOND_TONES[1], False, 18.0, 10.0)
            else:
                draw_edge(nd["anchor_xy"], nd["pos"], nd["dist"], HBOND_COLOR, True, 11.0, 10.0)
            used_kinds.add("hbond")
        elif k == "water":
            draw_edge(nd["anchor_xy"], nd["pos"], nd["dist_lig"], HBOND_COLOR, True, 11.0, 14.0)
            used_kinds.add("water")
        elif k == "metal":
            draw_edge(nd["anchor_xy"], nd["pos"], nd["dist_lig"], METAL_BOND_TONES[1], False, 11.0, 18.0)
            used_kinds.add("metal")
        elif k == "saltbridge":
            draw_edge(nd["anchor_xy"], nd["pos"], nd["dist"], SALT_COLOR, True, 11.0, 10.0)
            used_kinds.add("saltbridge")
        elif k in ("pistacking", "pication"):
            draw_edge(nd["anchor_xy"], nd["pos"], nd["dist"], PI_COLOR, True, 6.0, 10.0)
            used_kinds.add("pi")
        elif k == "halogen":
            draw_edge(nd["anchor_xy"], nd["pos"], nd["dist"], HALOGEN_COLOR, True, 11.0, 10.0)
            used_kinds.add("halogen")
    svg.append("</g>")

    # Layer 3: Central Ligand
    svg.append('<g id="ligand-structure">')
    svg.extend(ligand_bond_svg)
    lig_labels: List[str] = []
    for i in range(mol.GetNumAtoms()):
        atom = mol.GetAtomWithIdx(i)
        sym = atom.GetSymbol().upper()
        ekey = sym if sym in SPHERE_PALETTE else "C"
        p = xy[i]
        rad = 6.8 if ekey != "C" else 4.6
        svg.extend(draw_sphere(p, rad, ekey, style=style))
        if ekey != "C":
            nbrs = [n.GetIdx() for n in atom.GetNeighbors()]
            if nbrs:
                avg_v = np.mean([xy[n] - p for n in nbrs], axis=0)
                nrm = float(np.linalg.norm(avg_v))
                off = (-avg_v / nrm) * 18.5 if nrm > 1e-3 else np.array([0.0, -18.5])
            else:
                off = np.array([0.0, -18.5])
            lp = p + off
            lbl = rd_to_pdbname.get(i, atom.GetSymbol())
            lig_labels.extend(
                svg_text_halo(lp[0], lp[1] + 4.0, lbl, size=11.8, fill=SPHERE_PALETTE[ekey][3], weight="700", halo_pad=2.0)
            )
    svg.extend(lig_labels)
    svg.append("</g>")

    # Layer 4: Waters & Metals
    svg.append('<g id="waters-and-metals">')
    for wn in water_nodes:
        p = wn["pos"]
        wv = p - xy[wn["lig_idx"]]
        wnorm = float(np.linalg.norm(wv)) + 1e-6
        wperp = np.array([-wv[1], wv[0]]) / wnorm
        if float(np.linalg.norm((p + wperp * 26) - lig_center)) < float(np.linalg.norm((p - wperp * 26) - lig_center)):
            wperp = -wperp
        if wperp[0] < -0.35:
            w_anchor = "end"
            wlp = p + wperp * 18.0
        elif wperp[0] > 0.35:
            w_anchor = "start"
            wlp = p + wperp * 18.0
        else:
            w_anchor = "middle"
            wlp = p + wperp * 24.0
        svg.extend(svg_text_halo(wlp[0], wlp[1] + 4.5, wn["label"], size=12.5, fill=WATER_STROKE, weight="700", anchor=w_anchor, halo_pad=2.4))
        svg.extend(draw_sphere(p, 11.5, "WATER", style=style, stroke_color=WATER_STROKE))
    for hub in metal_hubs.values():
        p = hub["pos"]
        svg.extend(draw_sphere(p, 17.5, "METAL", style=style, stroke_color=METAL_STROKE))
        svg.append(
            f'<text x="{p[0]:.1f}" y="{p[1]+5:.1f}" text-anchor="middle" font-size="14" font-weight="700" '
            f'fill="{TEXT_PRIMARY}">{esc(hub["metal_type"])}</text>'
        )
    svg.append("</g>")

    # Layer 5: Residue Stick Fragments
    svg.append('<g id="residue-fragments">')
    svg.extend(res_bond_svg)
    svg.extend(res_atom_svg)
    svg.extend(res_label_svg)
    svg.append("</g>")

    # Layer 6: Hydrophobic Eyelashes
    svg.append('<g id="hydrophobic-eyelashes">')
    for nd in nodes:
        if nd["kind"] != "hydrophobic":
            continue
        pos = nd["pos"]
        to_lig = xy[nd["lig_idx"]] - pos
        face_ang = math.atan2(to_lig[1], to_lig[0])
        svg.extend(draw_eyelash_arc(pos, face_ang, style=style))
        back_u = -to_lig / (np.linalg.norm(to_lig) + 1e-6)
        lbl_pos = pos + back_u * 18.0
        if abs(back_u[1]) < 0.45:
            lbl_pos[0] += back_u[0] * 28.0
        else:
            lbl_pos[1] += back_u[1] * 8.0
        lbl_pos[0] = float(np.clip(lbl_pos[0], 64, W - 64))
        lbl_pos[1] = float(np.clip(lbl_pos[1], 62, H - 64))
        res_text = fmt_res(nd["resname"], nd["resnr"], nd["chain"])
        svg.extend(svg_text_halo(lbl_pos[0], lbl_pos[1] + 5.0, res_text, size=14.2, fill=HYDROPHOBIC_COLOR, weight="700", halo_pad=2.8))
    svg.append("</g>")

    # Layer 7: Compact LigPlot Legend Bar
    ly = H - 24
    svg.append('<g id="legend" font-size="12.5" fill="#334155">')
    svg.append(f'<line x1="32" y1="{ly-22}" x2="{int(W)-32}" y2="{ly-22}" stroke="#E2E8F0" stroke-width="1.2"/>')
    lx = 36.0
    svg.extend(draw_cylinder_rod(np.array([lx, ly - 4]), np.array([lx + 26, ly - 4]), LIGAND_BOND_TONES, 4.2, style))
    svg.append(f'<text x="{lx+34}" y="{ly}">Ligand</text>')
    lx += 96
    svg.extend(draw_cylinder_rod(np.array([lx, ly - 4]), np.array([lx + 26, ly - 4]), RESIDUE_BOND_TONES, 3.6, style))
    svg.append(f'<text x="{lx+34}" y="{ly}">Residue</text>')
    lx += 106
    svg.extend(draw_dashed_segment(np.array([lx, ly - 4]), np.array([lx + 26, ly - 4]), HBOND_COLOR, 2.3, 6.0, 4.0))
    svg.append(f'<text x="{lx+34}" y="{ly}">H-bond (Å)</text>')
    lx += 126
    svg.extend(draw_eyelash_arc(np.array([lx + 10, ly - 4]), 0.0, style=style, radius=8.2, n_spokes=5, spoke_len=4.2))
    svg.append(f'<text x="{lx+28}" y="{ly}">Hydrophobic</text>')
    lx += 128
    if "water" in used_kinds:
        svg.extend(draw_sphere(np.array([lx + 8, ly - 4]), 6.8, "WATER", style=style, stroke_color=WATER_STROKE, with_shadow=False))
        svg.append(f'<text x="{lx+22}" y="{ly}">Water</text>')
        lx += 78
    if "metal" in used_kinds:
        svg.extend(draw_sphere(np.array([lx + 8, ly - 4]), 7.6, "METAL", style=style, stroke_color=METAL_STROKE, with_shadow=False))
        svg.append(f'<text x="{lx+22}" y="{ly}">Metal</text>')
        lx += 78
    if "saltbridge" in used_kinds:
        svg.extend(draw_dashed_segment(np.array([lx, ly - 4]), np.array([lx + 22, ly - 4]), SALT_COLOR, 2.2, 5.0, 3.5))
        svg.append(f'<text x="{lx+28}" y="{ly}">Salt bridge</text>')
        lx += 106
    if "pi" in used_kinds:
        svg.extend(draw_dashed_segment(np.array([lx, ly - 4]), np.array([lx + 22, ly - 4]), PI_COLOR, 2.2, 5.0, 3.5))
        svg.append(f'<text x="{lx+28}" y="{ly}">π-interaction</text>')
        lx += 118
    if "halogen" in used_kinds:
        svg.extend(draw_dashed_segment(np.array([lx, ly - 4]), np.array([lx + 22, ly - 4]), HALOGEN_COLOR, 2.2, 5.0, 3.5))
        svg.append(f'<text x="{lx+28}" y="{ly}">Halogen</text>')
    svg.append("</g>")
    svg.append("</svg>")

    out_svg.write_text("\n".join(svg), encoding="utf-8")

    if out_png is not None:
        import pymupdf
        out_png.parent.mkdir(parents=True, exist_ok=True)
        doc = pymupdf.open(str(out_svg))
        pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(dpi_scale, dpi_scale), alpha=False)
        pix.save(str(out_png))
        doc.close()

    summary = {
        "structure": str(structure_path),
        "site": site_id,
        "ligand": {"resname": resname, "chain": chain, "resseq": resseq},
        "style": style,
        "hydrophobic_mode": hydrophobic_mode,
        "counts": {
            "hydrogen_bonds": sum(1 for r in report_records if r["type"] == "hydrogen_bond"),
            "water_bridges": sum(1 for r in report_records if r["type"] == "water_bridge"),
            "metal_coordination": sum(1 for r in report_records if r["type"] == "metal_coordination"),
            "salt_bridges": sum(1 for r in report_records if r["type"] == "salt_bridge"),
            "pi_stacking": sum(1 for r in report_records if r["type"] == "pi_stacking"),
            "pi_cation": sum(1 for r in report_records if r["type"] == "pi_cation"),
            "halogen_bonds": sum(1 for r in report_records if r["type"] == "halogen_bond"),
            "hydrophobic": sum(1 for r in report_records if r["type"] == "hydrophobic"),
        },
        "interactions": report_records,
        "outputs": {
            "svg": str(out_svg),
            "png": str(out_png) if out_png else None,
        },
    }
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Render LigPlot-style 2D/2.5D protein-ligand interaction diagrams.")
    parser.add_argument("structure", type=Path, help="Input PDB or mmCIF complex file")
    parser.add_argument("--site", default=None, help="Exact PLIP site ID (e.g. AQ4:A:999)")
    parser.add_argument("--ligand", default=None, help="Ligand 3-letter residue name (e.g. AQ4)")
    parser.add_argument("--list-sites", action="store_true", help="List detected PLIP ligand sites and exit")
    parser.add_argument("--out-svg", type=Path, default=None, help="Output editable vector SVG path")
    parser.add_argument("--out-png", type=Path, default=None, help="Output high-DPI PNG path")
    parser.add_argument("--out-json", type=Path, default=None, help="Optional JSON interaction report path")
    parser.add_argument("--style", choices=["2.5d", "classic"], default="2.5d",
                        help="Visual style: 2.5d (subtle 3D rods/spheres, default) or classic (flat LigPlot+)")
    parser.add_argument("--hydrophobic-mode", choices=["ligplot", "plip"], default="ligplot",
                        help="ligplot (PLIP + <=3.9 A non-bonded contacts, default) or plip (strict PLIP only)")
    parser.add_argument("--vdw-cutoff", type=float, default=3.9, help="Cutoff (A) for ligplot hydrophobic mode")
    parser.add_argument("--max-hydrophobic", type=int, default=12, help="Max hydrophobic eyelash arcs")
    parser.add_argument("--hbond-cutoff", type=float, default=None, help="Optional max D-A distance (A) for H-bonds")
    parser.add_argument("--dpi-scale", type=float, default=2.6, help="PNG rasterization scale (2.6 ~= 300 DPI)")
    parser.add_argument("--title", default=None, help="Optional custom title")
    args = parser.parse_args()

    if not args.structure.exists():
        print(f"Error: structure file not found: {args.structure}", file=sys.stderr)
        return 1

    if args.list_sites:
        pdb_path = ensure_pdb_path(args.structure, args.structure.parent)
        pm = PDBComplex()
        pm.load_pdb(str(pdb_path))
        pm.analyze()
        for k, s in pm.interaction_sets.items():
            print(f"{k}\theavy_atoms={_ligand_atom_count(s)}\thbonds={len(s.hbonds_pdon)+len(s.hbonds_ldon)}\t"
                  f"waters={len(s.water_bridges)}\tmetals={len(s.metal_complexes)}")
        return 0

    out_svg = args.out_svg or args.structure.with_suffix(".ligplot.svg")
    out_png = args.out_png or out_svg.with_suffix(".png")
    summary = render_ligplot(
        structure_path=args.structure,
        out_svg=out_svg,
        out_png=out_png,
        out_json=args.out_json,
        site=args.site,
        ligand_name=args.ligand,
        style=args.style,
        hydrophobic_mode=args.hydrophobic_mode,
        vdw_cutoff=args.vdw_cutoff,
        max_hydrophobic=args.max_hydrophobic,
        hbond_cutoff=args.hbond_cutoff,
        dpi_scale=args.dpi_scale,
        title=args.title,
    )
    print(json.dumps(summary["counts"], indent=2))
    print(f"Saved SVG: {out_svg}")
    if out_png:
        print(f"Saved PNG: {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
