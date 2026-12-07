---
name: spatial-transcriptomics-foundation-model-stofm
description: Use this skill when a task involves the local SToFM project in /workspace/SToFM, especially preprocessing spatial transcriptomics data for SToFM, generating cell embeddings with the cell encoder plus SE(2) Transformer pipeline, handling spatial coordinates, or preparing SToFM embeddings for downstream region segmentation or cell type annotation.
metadata:
  tumbleweed:
    display:
      en:
        summary: "Generate tissue-aware spatial cell embeddings with SToFM."
        description: "Preprocess spatial transcriptomics coordinates and expression matrices for SToFM, compute SE(2)-Transformer spatial embeddings, and support tissue niche segmentation."
      zh:
        summary: "用空间转录组基座模型 SToFM 提取融合坐标关系的细胞空间嵌入"
        description: "对空间转录组数据进行基因映射与空间超节点预处理，运行 SToFM 细胞编码器与 SE(2) Transformer 管线提取组织微环境表征用于空间区域划分。"
    domains:
    - spatial
    - single-cell
    tags:
    - spatial-transcriptomics-foundation-model
    - model-use
    maturity: beta
    citations: []
    starterPrompts:
    - 'Use spatial-transcriptomics-foundation-model-stofm: Use this skill when a task involves the local SToFM project in /workspace/SToFM, especially preprocessing spatial transcriptomics data for SToFM, generating cell embeddings with the cell encoder plus SE(2) Transformer pipeline,.'
    requires:
      environment: sandbox
      gpu: true
      tools:
      - anndata
      - scanpy
      - torch
      dataSources: []
      models: []
      scienceModels:
      - stofm
      credentials: []
      longRunning: true
      image: bioinfo
      resourceClass: large
      network: []
    inputs:
    - h5ad
    outputs:
    - h5ad
    title: Spatial Transcriptomics Foundation Model SToFM
license: Apache-2.0
---

# SToFM

## Use This Skill When

Use this skill for the local SToFM repository at `/workspace/SToFM`.
It is the right choice when the task involves:

- preprocessing spatial transcriptomics data into the format expected by SToFM
- converting mouse genes to the human Geneformer vocabulary when needed
- generating cell embeddings with the official `get_embeddings.py` pipeline
- working with spatial coordinates, sub-slice splitting, or hypernode construction
- using SToFM embeddings for downstream region segmentation or cell type annotation
- understanding the repo's two-stage architecture: cell encoder plus SE(2) Transformer

Do not use this skill for ordinary scRNA-seq analysis without spatial coordinates.

## Start Here

1. Confirm the data has usable spatial coordinates.
2. Check whether the input has already been preprocessed into both `data.h5ad` and `hf.dataset`.
3. Check that the required checkpoints exist for both the cell encoder and the SE(2) Transformer.
4. Prefer the official embedding pipeline before building downstream heads.

## Choose A Path

### Preprocessing

Use `preprocessing/preprocess.py` first unless the dataset is already in the
expected SToFM format.

The repo's preprocessing flow:

- starts from `AnnData`
- expects Geneformer-style transcriptome tokenization
- adds `obs["n_counts"]`
- uses `var["ensembl_id"]`
- maps mouse gene ids to human ids when needed
- saves both:
  - `hf.dataset` for the cell encoder
  - `data.h5ad` for later spatial loading

### Embedding generation

The main official workflow is `get_embeddings.py`.

This path:

- loads the pretrained cell encoder
- loads the SToFM SE(2) Transformer
- encodes cells from `hf.dataset` if `ce_emb.npy` is missing
- loads spatial coordinates from `data.h5ad`
- splits large slices into sub-slices
- builds hypernodes and attention biases
- runs the SE(2) Transformer
- saves final embeddings such as `stofm_emb.npy`

### Downstream tasks

The repo's recommended downstream pattern is simple:

1. generate SToFM embeddings first
2. train a task-specific head on top of those embeddings

The README specifically highlights:

- tissue region semantic segmentation
- cell type annotation

## Guardrails

- Do not skip spatial information; SToFM is not just a transcriptome encoder.
- Do not treat `hf.dataset` alone as sufficient input for the full model; the SE(2) stage also needs spatial structure.
- Do not assume mouse genes can be used directly; the repo explicitly maps them into the human vocabulary.
- Do not run downstream heads on raw expression if the intended workflow is SToFM; generate official embeddings first.
- Do not assume the repo ships checkpoints; they are external downloads.

## Read More Only If Needed

- Read `references/local-usage.md` for paths, required files, and practical checks.
- Read `references/model-notes.md` for the paper-level positioning and the multi-scale workflow.
