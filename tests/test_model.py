import numpy as np
import pandas as pd
import pytest

from material.model import DATA, FEATURES, StrengthStudy, grouped_splits, groups


@pytest.fixture(scope="module")
def study():
    return StrengthStudy.fit()


def test_source_and_exclusive_formulation_splits():
    data = pd.read_csv(DATA)
    assert data.shape == (1030, 9)
    unique = data.drop_duplicates(ignore_index=True)
    train, calibration, test = grouped_splits(unique)
    labels = groups(unique)
    assert not set(labels[train]) & set(labels[calibration])
    assert not set(labels[train]) & set(labels[test])
    assert not set(labels[calibration]) & set(labels[test])
    assert len(np.unique(np.concatenate([train, calibration, test]))) == len(unique)


def test_holdout_performance(study):
    measured = study.evaluation
    assert measured["holdout_mae_mpa"] < measured["baseline_mae_mpa"]
    assert 0.8 <= measured["formulation_coverage"] <= 1
    assert measured["holdout_formulations"] > 50


def test_prediction_intervals_and_observations(study):
    sample = study.mixtures.iloc[0]
    result = study.predict(sample[FEATURES].to_dict())
    assert result["nearest_formulation_distance"] == 0
    assert result["interval_mpa"][0] <= result["estimate_mpa"] <= result["interval_mpa"][1]
    assert result["nearest_observations"]
    attribution = result["attribution"]
    total = attribution["root_mpa"] + sum(row["contribution_mpa"] for row in attribution["contributions"])
    assert total == pytest.approx(result["estimate_mpa"], abs=0.005)
    assert set(row["feature"] for row in result["perturbations"]) == set(FEATURES)
    assert study.predict(sample[FEATURES].to_dict()) == result


def test_extrapolation_warning(study):
    mix = study.mixtures.iloc[0][FEATURES].to_dict()
    mix["coarse"] = 1800
    assert "coarse" in study.predict(mix)["outside_training_ranges"]
