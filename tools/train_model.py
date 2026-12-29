"""Module 2: compare classifiers and save the best one.
Run:  python -m tools.train_model

Every score comes from people the model has never seen (leave-one-person-out)."""
from datetime import date

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, confusion_matrix,
                             f1_score, precision_score, recall_score)
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from blinktalk import config
from blinktalk.blink_events import FEATURES

RESULTS = config.ROOT / "results"
MIN_PEOPLE = 3               # volunteers needed before any score means something


def candidates() -> dict:
    return {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000)),
        "Random Forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=3, class_weight="balanced", random_state=0),
        "SVM": make_pipeline(StandardScaler(), SVC(class_weight="balanced")),
    }


def load_data(recordings=config.RECORDING_DIR, public=config.NATURAL_BLINKS_CSV) -> pd.DataFrame:
    files = sorted(recordings.glob("*.csv"))
    tables = [pd.read_csv(f) for f in files] + ([pd.read_csv(public)] if public.exists() else [])
    if not files:
        raise SystemExit(f"No volunteer recordings in {recordings}.\nRun: python -m tools.record_blinks")
    data = pd.concat(tables, ignore_index=True)
    data = data.dropna(subset=FEATURES)
    data["y"] = (data["label"] == "deliberate").astype(int)
    return data


def scores(y, predicted) -> dict:
    (tn, fp), (fn, tp) = confusion_matrix(y, predicted, labels=[0, 1])
    return {"accuracy": accuracy_score(y, predicted),
            "precision": precision_score(y, predicted, zero_division=0),
            "recall": recall_score(y, predicted, zero_division=0),
            "f1": f1_score(y, predicted, zero_division=0),
            "false_selections": int(fp), "missed": int(fn)}


def compare(data: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    X, y, people = data[FEATURES].to_numpy(), data["y"].to_numpy(), data["person"].to_numpy()
    volunteer = (data["source"] == "volunteer").to_numpy()
    predictions = {f"Timing rule ({config.DELIBERATE_MIN_S} s)": (data["duration"] >= config.DELIBERATE_MIN_S).astype(int).to_numpy()}
    for name, model in candidates().items():
        predictions[name] = cross_val_predict(model, X, y, groups=people, cv=LeaveOneGroupOut())
    # Scored on volunteers only: public videos help training, but they hold a
    # single class, so including them would make every score look better.
    table = pd.DataFrame({n: scores(y[volunteer], p[volunteer]) for n, p in predictions.items()}).T
    return table, {n: (y[volunteer], p[volunteer]) for n, p in predictions.items()}


def main():
    data = load_data()
    people = data.loc[data["source"] == "volunteer", "person"].nunique()
    print(data.groupby(["source", "label"]).agg(blinks=("y", "size"), people=("person", "nunique"),
                                                 median_seconds=("duration", "median")).round(2))
    if people < MIN_PEOPLE:
        raise SystemExit(f"\nOnly {people} volunteer(s). Record at least {MIN_PEOPLE}; 10 is the target.")
    table, predictions = compare(data)
    print("\nScores on people the model never saw:\n", table.round(3), sep="")

    RESULTS.mkdir(exist_ok=True)
    table.round(4).to_csv(RESULTS / "model_comparison.csv")
    fig, axes = plt.subplots(1, len(predictions), figsize=(4 * len(predictions), 4))
    for ax, (name, (y, p)) in zip(np.atleast_1d(axes), predictions.items()):
        ConfusionMatrixDisplay(confusion_matrix(y, p, labels=[0, 1]), display_labels=["natural", "deliberate"]).plot(ax=ax, colorbar=False)
        ax.set_title(name)
    fig.tight_layout()
    fig.savefig(RESULTS / "confusion_matrices.png", dpi=150)

    rule_f1 = table["f1"].iloc[0]
    models = table.iloc[1:].astype(float)
    best = models.sort_values(["f1", "precision"], ascending=False).index[0]
    if models.loc[best, "f1"] < rule_f1:
        config.BLINK_MODEL.unlink(missing_ok=True)
        print(f"\nThe timing rule (F1 {rule_f1:.3f}) beat every model, so the app will use the rule. "
              "That is a valid result to report.")
        return
    model = candidates()[best].fit(data[FEATURES].to_numpy(), data["y"].to_numpy())
    joblib.dump({"model": model, "name": best, "features": FEATURES, "people": int(people),
                 "trained": date.today().isoformat()}, config.BLINK_MODEL)
    print(f"\nBest model: {best}. Saved; the app will use it from the next start.\nTables and charts: {RESULTS}")


if __name__ == "__main__":
    main()
