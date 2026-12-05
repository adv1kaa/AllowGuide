"""
Train the Donor Availability Prediction Model.

Predicts `will_donate`: will this registered donor actually go ahead when
contacted? XGBoost is the main model, Random Forest is the baseline.

All data is SYNTHETIC, so the scores below show how well the model recovers the
pattern used to generate the data - NOT how it would perform on real donors.

Run from the project root:   python ml/train_model.py
"""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from xgboost import XGBClassifier

from explain import (FEATURES, global_importance, prepare_features,
                     predict_with_reasons, shap_by_feature)

ROOT = Path(__file__).resolve().parent.parent
ML_DIR = ROOT / "ml"
TARGET = "will_donate"
SEED = 42


def build_models() -> dict:
    # Shallow trees and a small learning rate reduce overfitting.
    return {
        "xgboost": XGBClassifier(
            n_estimators=200, max_depth=3, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0,
            eval_metric="logloss", random_state=SEED,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300, max_depth=10, min_samples_leaf=10,
            random_state=SEED, n_jobs=-1,
        ),
    }


def evaluate(model, X_test, y_test) -> dict:
    predicted = model.predict(X_test)
    probability = model.predict_proba(X_test)[:, 1]
    tn, fp, fn, tp = confusion_matrix(y_test, predicted).ravel()
    return {
        "accuracy": round(float(accuracy_score(y_test, predicted)), 4),
        "precision": round(float(precision_score(y_test, predicted)), 4),
        "recall": round(float(recall_score(y_test, predicted)), 4),
        "f1": round(float(f1_score(y_test, predicted)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, probability)), 4),
        # How close the probabilities are to reality (lower is better).
        "brier_score": round(float(brier_score_loss(y_test, probability)), 4),
        "confusion_matrix": {
            "true_negative": int(tn), "false_positive": int(fp),
            "false_negative": int(fn), "true_positive": int(tp),
        },
    }


def main():
    donors = pd.read_csv(ROOT / "data" / "donors.csv")
    X = prepare_features(donors)
    y = donors[TARGET]

    # Stratified: train and test keep the same share of will_donate = 1.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=SEED)

    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    results, models = {}, build_models()
    for name, model in models.items():
        cv_auc = cross_val_score(model, X_train, y_train, cv=folds, scoring="roc_auc")
        model.fit(X_train, y_train)
        results[name] = evaluate(model, X_test, y_test)
        results[name]["cv_roc_auc_mean"] = round(float(cv_auc.mean()), 4)
        results[name]["cv_roc_auc_std"] = round(float(cv_auc.std()), 4)
        results[name]["train_roc_auc"] = round(
            float(roc_auc_score(y_train, model.predict_proba(X_train)[:, 1])), 4)

    # XGBoost is the model the app uses.
    main_model = models["xgboost"]
    importance = global_importance(shap_by_feature(main_model, X_test))

    metrics = {
        "data_note": "Synthetic data. Not evidence of real-world performance.",
        "main_model": "xgboost",
        "n_train": len(X_train),
        "n_test": len(X_test),
        "features": FEATURES,
        # Accuracy of always guessing the more common class, for comparison.
        "majority_class_accuracy": round(float(max(y_test.mean(), 1 - y_test.mean())), 4),
        "models": results,
        "shap_global_importance": importance,
    }
    (ML_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    bundle = {"model": main_model, "columns": list(X.columns), "features": FEATURES}
    joblib.dump(bundle, ML_DIR / "donor_model.pkl")

    # ---- Print a summary ----
    print(f"Train: {len(X_train)}  Test: {len(X_test)}  (SYNTHETIC data)")
    print(f"Always-guess-majority accuracy: {metrics['majority_class_accuracy']:.3f}\n")
    table = pd.DataFrame(results).drop(index="confusion_matrix")
    print(table.to_string())
    for name, r in results.items():
        c = r["confusion_matrix"]
        print(f"\nConfusion matrix - {name} (rows = actual, columns = predicted)")
        print("              pred 0   pred 1")
        print(f"  actual 0    {c['true_negative']:6d}   {c['false_positive']:6d}")
        print(f"  actual 1    {c['false_negative']:6d}   {c['true_positive']:6d}")
    print("\nSHAP global importance (XGBoost, test set)")
    for item in importance:
        print(f"  {item['label']:28s} {item['mean_abs_shap']:.3f}")

    # Show explanations for the least and most likely donor in the test set.
    test_donors = donors.loc[X_test.index]
    scores = main_model.predict_proba(X_test)[:, 1]
    examples = test_donors.iloc[[scores.argmin(), scores.argmax()]]
    print("\nExample explanations")
    for result in predict_with_reasons(bundle, examples):
        print(f"  {result['donor_id']}: availability {result['availability']:.0%}")
        for reason in result["reasons"]:
            print(f"    - {reason['text']}")

    print("\nSaved ml/metrics.json and ml/donor_model.pkl")


if __name__ == "__main__":
    main()
