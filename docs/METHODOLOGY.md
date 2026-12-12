# Methodology

The UCI workbook contains ingredient masses, curing age, and measured compressive strength. Drop exact duplicate rows before evaluation, then group by the seven ingredient masses. The grouped partitions keep each formulation together across curing ages.

Alongside the raw inputs, derive water-to-binder, total cementitious binder, aggregate-to-binder, supplementary binder share and log-transformed age. Train a CPU Extra Trees regressor with 192 trees, leaf size of two and a fixed seed. The held-out baseline predicts the training target median for each observation.

Split conformal calibration uses the largest absolute residual per calibration formulation. The symmetric interval width is the finite-sample-corrected 90% empirical order statistic of those maxima. Clip the lower bound at zero MPa. Coverage on similar new groups depends on exchangeability. It can degrade under ingredient, age or measurement shifts and should be reviewed alongside training-range warnings.

For additive feature attribution, traverse the decision path of each tree and accumulate consecutive node-value changes to the parent's splitting feature. Averaged across trees, the sum of contributions plus average root value reconstructs the prediction. Attribution depends on tree structure and correlated descriptors. Perturbations separately replace a feature with the nearest training formulation's value while holding the other inputs fixed.

Report the scaled distance to the nearest training formulation. Plot recorded sample strengths only when the exact ingredient formulation appears in training. The model omits curing conditions and raw material provenance, and captured ingredient masses can represent rounded formulation values.
