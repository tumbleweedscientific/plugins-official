---
name: binding-affinity-prediction-prodigy
description: 'Protein complex binding affinity prediction. Use this skill when: (1) Predict the binding affinity score, (2) Using protein complex structure.'
metadata:
  tumbleweed:
    display:
      en:
        summary: "Estimate protein complex binding affinity (ΔG / Kd) with PRODIGY."
        description: "Compute contact-based interfacial descriptors on a protein-protein or protein-ligand PDB structure using PRODIGY to predict binding free energy (ΔG) and dissociation constant (Kd)."
      zh:
        summary: "基于蛋白复合物 3D 结构用 PRODIGY 估算结合自由能 ΔG 与 Kd"
        description: "输入蛋白-蛋白复合物 PDB 结构，通过 PRODIGY 统计结合界面残基接触网络与非界面表面特征，快速估算结合自由能（ΔG）与解离常数（Kd）。"
    domains:
    - structural-biology
    tags:
    - binding-affinity-prediction-prodigy
    - computational-biology
    - binding affinity
    - protein complex
    maturity: stable
    citations: []
    starterPrompts:
    - 'Use binding-affinity-prediction-prodigy: Protein complex binding affinity prediction.'
    requires:
      environment: sandbox
      gpu: false
      tools:
      - biopython
      - prodigy-prot
      dataSources: []
      models: []
      scienceModels:
      - prodigy
      credentials: []
      longRunning: false
      image: bioinfo
      resourceClass: standard
      network: []
    inputs:
    - pdb
    outputs:
    - pdb
    title: Binding Affinity Prediction PRODIGY
license: Apache-2.0
---

# Prodigy Binding Affinity Prediction for Protein Complex

## Prerequisites

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| Python | 3.10+ | 3.10 |
| RAM | 32GB | 64GB |
## How to run

### Local installation
```bash
pip install prodigy-prot
```

### Predict binding affinity of a protein complex structure
```python
import os 

def pred_binding_affinity(complex_pdb_file, distance_cutoff=5.5):
    """
    :param complex_pdb_file: path to the protein complex structure file
    :param distance_cutoff: distance cutoff to calculate ICs
    :return binding affinity score for protein complex
    """

    command = [
        'prodigy', pdb_file,
        '--distance-cutoff', distance_cutoff
    ]

    try:
        output = subprocess.run(command, capture_output=True, text=True).stdout.split("##########################################")[1]
        score = output.split("[++] Predicted binding affinity (kcal.mol-1):")[1].split("\n")[0] 
    except:
        output = "No contacts found for selection"
        score = "0.0"

    return float(score.strip())

# Predict binding affinity score for protein complex (PDB file)
binding_affinity_score = pred_binding_affinity(complex_pdb_file)
```

## Decision tree

```
Should I use Prodigy?
│
└─ What type of complex are evaluated?
   ├─ Protein complex → binding-affinity-prediction-prodigy ✓
   └─ Protein-ligand complex → structure-prediction-boltz-2
```
