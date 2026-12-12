# Originality audit

- **Problem.** Design teams need to compare experimental concrete blends using recipe and age while understanding how far the estimates travel from measured training data.
- **Existing approaches.** [Yeh's original study](https://doi.org/10.1016/S0008-8846(98)00165-3) investigates nonlinear strength prediction. [Matminer](https://github.com/hackingmaterials/matminer) provides materials descriptors and workflow tooling. A concrete proportioning standard covers practical mixture design and trial batches.
- **Contribution.** The workflow combines formulation-held-out testing, group-level uncertainty, tree path evidence, nearest-training support, curated references, and snapshots for composition comparisons.
- **Domain fit.** The editor uses mass-per-volume ingredient quantities and curing days. The strength display separates measurements and estimates visually and identifies missing matches.
- **Evaluation and limits.** Timings, errors and interval coverage are measured independently. Curing environment and new ingredient chemistry need independent validation.
