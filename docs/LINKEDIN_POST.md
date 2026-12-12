# MaterialMind · Exploring concrete mix strength with formulation-level uncertainty

I built MaterialMind for comparing concrete formulations before lab trials. The mix editor predicts compressive strength from ingredient masses and curing age, shows where the model has direct experimental support, and lets the user compare a candidate with a measured reference mix.

The model is a CPU Extra Trees regressor with separate fit, calibration and test sets grouped by formulation. The interface shows additive tree path contributions and a split-conformal uncertainty interval. Literature search retrieves curated notes with links to their original sources.

On 158 held-out measurements from 86 ingredient groups in UCI's Concrete Compressive Strength dataset, the model achieved 4.184 MPa MAE versus 12.380 MPa for a training-median baseline. The interval covered all observed ages in 90.7% of held-out formulations.

GitHub destination · https://github.com/balav100/MaterialMind

Public application · Pending hosting and verification.

#MaterialsInformatics #Concrete #AppliedMachineLearning #UncertaintyQuantification #DataScience
