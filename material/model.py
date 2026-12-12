"""Mixture-grouped evaluation and composition-based concrete strength predictions."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import GroupShuffleSplit
from threadpoolctl import threadpool_limits

INGREDIENTS = ["cement", "slag", "fly_ash", "water", "superplasticizer", "coarse", "fine"]
FEATURES = [*INGREDIENTS, "age"]
DATA = Path(__file__).parent / "data" / "concrete.csv"


def descriptors(frame):
    binder = frame[["cement", "slag", "fly_ash"]].sum(axis=1)
    aggregate = frame["coarse"] + frame["fine"]
    return frame.assign(
        water_binder=frame["water"] / binder,
        binder_total=binder,
        aggregate_binder=aggregate / binder,
        supplementary_share=(frame["slag"] + frame["fly_ash"]) / binder,
        log_age=np.log1p(frame["age"]),
    )


def groups(frame):
    return pd.util.hash_pandas_object(frame[INGREDIENTS], index=False).to_numpy()


def grouped_splits(frame):
    labels = groups(frame)
    dev, test = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=31).split(frame, groups=labels))
    refit, calibration = next(
        GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=32).split(frame.iloc[dev], groups=labels[dev])
    )
    return dev[refit], dev[calibration], test


@dataclass
class StrengthStudy:
    model: ExtraTreesRegressor
    mixtures: pd.DataFrame
    calibration_width: float
    evaluation: dict

    @classmethod
    def fit(cls, path=DATA):
        frame = pd.read_csv(path).drop_duplicates(ignore_index=True)
        train, calibration, test = grouped_splits(frame)
        x = descriptors(frame[FEATURES])
        y = frame["strength"]
        with threadpool_limits(limits=1):
            forest = ExtraTreesRegressor(n_estimators=192, min_samples_leaf=2, random_state=31, n_jobs=1)
            forest.fit(x.iloc[train], y.iloc[train])
            errors = np.abs(y.iloc[calibration].to_numpy() - forest.predict(x.iloc[calibration]))
            # Use one maximum error per independent calibration formulation.
            score = pd.DataFrame({"group": groups(frame.iloc[calibration]), "error": errors}).groupby("group").error.max()
            rank = min(len(score), int(np.ceil(0.90 * (len(score) + 1))))
            width = float(np.sort(score.to_numpy())[rank - 1])
            prediction = forest.predict(x.iloc[test])
        truth = y.iloc[test].to_numpy()
        covered = np.abs(truth - prediction) <= width
        holdout_groups = groups(frame.iloc[test])
        group_coverage = pd.DataFrame({"group": holdout_groups, "covered": covered}).groupby("group").covered.all()
        evaluation = {
            "holdout_mae_mpa": round(mean_absolute_error(truth, prediction), 3),
            "holdout_rmse_mpa": round(root_mean_squared_error(truth, prediction), 3),
            "baseline_mae_mpa": round(mean_absolute_error(truth, np.full(len(test), y.iloc[train].median())), 3),
            "row_coverage": round(float(np.mean(covered)), 3),
            "formulation_coverage": round(float(group_coverage.mean()), 3),
            "holdout_rows": int(len(test)), "holdout_formulations": int(len(group_coverage)),
            "calibration_formulations": int(len(score)), "training_rows": int(len(train)),
        }
        return cls(forest, frame.iloc[train].reset_index(drop=True), width, evaluation)

    def attribute(self, descriptors_row):
        values = descriptors_row.to_numpy()
        attribution = np.zeros(values.shape[1])
        root = 0.0
        for estimator in self.model.estimators_:
            nodes = estimator.decision_path(values).indices
            tree = estimator.tree_
            node_values = tree.value[nodes, 0, 0]
            root += node_values[0]
            np.add.at(attribution, tree.feature[nodes[:-1]], np.diff(node_values))
        count = len(self.model.estimators_)
        return {
            "root_mpa": root / count,
            "contributions": [
                {"feature": key, "contribution_mpa": float(value / count)}
                for key, value in sorted(zip(descriptors_row.columns, attribution), key=lambda item: -abs(item[1]))
            ],
        }

    def predict(self, mix):
        query = pd.DataFrame([mix], columns=FEATURES)
        x = descriptors(query)
        point = float(self.model.predict(x)[0])
        minmax = self.mixtures[FEATURES].agg(["min", "max"])
        out_of_range = [
            key for key in FEATURES if not minmax.loc["min", key] <= mix[key] <= minmax.loc["max", key]
        ]
        spread = (minmax.loc["max", INGREDIENTS] - minmax.loc["min", INGREDIENTS]).replace(0, 1)
        dist = np.sqrt(self.mixtures[INGREDIENTS].sub(query.iloc[0][INGREDIENTS]).div(spread).pow(2).sum(axis=1))
        nearest = int(dist.idxmin())
        alternatives = pd.DataFrame(
            [{**mix, key: float(self.mixtures.loc[nearest, key])} for key in FEATURES], columns=FEATURES
        )
        alternative_preds = self.model.predict(descriptors(alternatives))
        ages = sorted({int(mix["age"]), 3, 7, 14, 28, 56, 90})
        curve = self.model.predict(descriptors(pd.DataFrame([{**mix, "age": age} for age in ages])))
        exact = self.mixtures.loc[dist < 1e-10].sort_values("age")
        return {
            "estimate_mpa": round(point, 2),
            "attribution": self.attribute(x),
            "interval_mpa": [round(max(0, point - self.calibration_width), 2), round(point + self.calibration_width, 2)],
            "water_binder": round(float(x["water_binder"].iloc[0]), 3),
            "outside_training_ranges": out_of_range,
            "nearest_formulation_distance": round(float(dist.iloc[nearest]), 3),
            "nearest_observations": [
                {"age": int(row.age), "strength": float(row.strength)} for row in exact.itertuples()
            ],
            "age_curve": [{"age": age, "estimate": round(float(strength), 2)} for age, strength in zip(ages, curve)],
            "perturbations": sorted(
                [{"feature": key, "reference": float(self.mixtures.loc[nearest, key]), "change": round(float(value - point), 2)}
                 for key, value in zip(FEATURES, alternative_preds)],
                key=lambda row: -abs(row["change"]),
            ),
        }
