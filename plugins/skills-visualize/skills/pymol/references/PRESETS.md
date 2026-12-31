# PyMOL Publication Style Presets Reference

All presets are defined in `scripts/pymol_pub_kit.py` and calibrated to harmonize with Tumbleweed Scientific's Mol\* viewer (ADR 0073) — zero plastic glare, calm low-saturation chain colors, clean ribbons, and crisp 300 DPI CPU ray-tracing.

## 1. `matte_nature` (Default — ChimeraX / Nature Matte Sculpture)

Eliminates PyMOL's default glossy specular highlights while sculpting pockets with subtle ambient occlusion and soft two-light illumination.

```python
ppk.apply_preset("matte_nature")
```

Key settings applied:
- `spec_reflect = 0.0`, `spec_power = 200` (removes plastic glare)
- `light_count = 2`, `ambient = 0.42`, `direct = 0.45`, `reflect = 0.35`
- `ray_shadows = 1`, `ray_shadow_decay_factor = 0.12`
- `ambient_occlusion_mode = 1`, `ambient_occlusion_scale = 15.0`, `ambient_occlusion_smooth = 10`
- `orthoscopic = 1`, `antialias = 2`, `depth_cue = 1`, `fog_start = 0.45`
- `cartoon_fancy_helices = 1`, `cartoon_smooth_loops = 1`, `cartoon_oval_length = 1.25`, `cartoon_oval_width = 0.25`

## 2. `illustrative_goodsell` (Cell / Goodsell Flat Outlined Style)

Ideal for graphical abstracts, review schematics, and multi-domain architecture diagrams.

```python
ppk.apply_preset("illustrative_goodsell")
```

Key settings applied:
- `ray_trace_mode = 3` (quantized colors + crisp black ink outlines)
- `ray_trace_gain = 0.12`, `ray_trace_color = "black"`
- `ambient = 0.72`, `direct = 0.20`, `spec_reflect = 0.0`, `ray_shadows = 0`, `depth_cue = 0`

## 3. `pocket_medchem` (Binding Pocket Cutaway)

Combines `matte_nature` lighting with medicinal-chemistry clarity via `ppk.style_binding_pocket(...)`:
- Protein backbone: warm neutral gray `#D8DCE3` (`cartoon_transparency = 0.30`)
- Semi-transparent pocket surface: white, `transparency = 0.62`, `surface_cavity_mode = 2`, `two_sided_lighting = 1`
- Interacting residue sidechains: muted slate carbon `#64748B` + CPK heteroatoms (`stick_radius = 0.14`)
- Ligand: vibrant teal `#0F766E` (or amber `#D97706` / royal purple `#7E22CE`) carbon + CPK heteroatoms (`stick_radius = 0.21`)
- Non-polar hydrogens hidden (`hydro and (neighbor elem C)`), bridging waters as compact red spheres (`sphere_scale = 0.20`), green polar H-bond dashes (`#15803D`)

## 4. Publication Chain Color Palette

Always prefer these calibrated colors over PyMOL's neon `green` / `magenta` / `yellow`:

| Color Name | Hex | Role |
| --- | --- | --- |
| `tw_cornflower` | `#4E79A7` | Primary chain A |
| `tw_coral` | `#E15759` | Chain B / mutant / active target |
| `tw_sage` | `#59A14F` | Chain C / partner |
| `tw_ochre` | `#F28E2B` | Chain D / accent domain |
| `tw_lavender` | `#B07AA1` | Chain E / nucleic acid |
| `tw_teal` | `#76B7B2` | Chain F / cofactor |
| `tw_protein_gray` | `#D8DCE3` | Context receptor behind highlighted pocket |

## 5. Performance Guardrails (CPU Sandbox)

- Draft angle scouting: `640×480`, `antialias = 1`, `ambient_occlusion_mode = 0` (~0.5–1.5 s per view).
- Publication final: `2400×1800`, `dpi = 300`, `ray = 1`, `antialias = 2`.
- Large assemblies (`> 20,000` atoms): automatically disables `ambient_occlusion_mode` and sets `surface_quality = 0` to keep CPU ray-tracing well within sandbox timeouts.
