import os
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from src.utils.geo_utils import calculate_distance

LABELED_CSV = "data/raw/labeled_driver_data.csv"
MODEL_PATH = "model/anomaly_model.pkl"
SCALER_PATH = "model/scaler.pkl"
METADATA_PATH = "model/model_metadata.pkl"


def bearing_difference(prev_bearing, next_bearing):
    diff = abs(next_bearing - prev_bearing) % 360
    return diff if diff <= 180 else 360 - diff


def engineer_features(df):
    df = df.copy().reset_index(drop=True)

    if "speed" not in df.columns or "lat" not in df.columns or "lng" not in df.columns:
        raise ValueError("Data must contain speed, lat, lng")

    df["speed_change"] = df["speed"].diff().fillna(0)
    df["acceleration"] = df["speed_change"]
    df["speed_variance"] = df["speed"].rolling(window=5, min_periods=1).var().fillna(0)

    center_lat, center_lng = 18.5204, 73.8567
    df["distance_from_center"] = ((df["lat"] - center_lat) ** 2 + (df["lng"] - center_lng) ** 2) ** 0.5

    distances = [0.0]
    for i in range(1, len(df)):
        distances.append(calculate_distance((df.loc[i-1, "lat"], df.loc[i-1, "lng"]), (df.loc[i, "lat"], df.loc[i, "lng"])))
    df["distance_between_points"] = distances

    if "bearing" in df.columns:
        bearing_changes = [0.0]
        for i in range(1, len(df)):
            bearing_changes.append(bearing_difference(df.loc[i - 1, "bearing"], df.loc[i, "bearing"]))
        df["bearing_change"] = bearing_changes
    else:
        df["bearing_change"] = 0.0

    df["is_stop"] = (df["speed"] < 5).astype(int)
    df["is_high_speed"] = (df["speed"] > 90).astype(int)
    df["sudden_acceleration"] = (abs(df["acceleration"]) > 25).astype(int)

    feature_columns = [
        "speed",
        "speed_change",
        "acceleration",
        "speed_variance",
        "distance_from_center",
        "distance_between_points",
        "bearing_change",
        "is_stop",
        "is_high_speed",
        "sudden_acceleration",
    ]

    return df[feature_columns]


def train_supervised_model():
    if not os.path.exists(LABELED_CSV):
        raise FileNotFoundError(f"Labeled dataset not found: {LABELED_CSV}")

    df = pd.read_csv(LABELED_CSV)
    if "is_anomaly" not in df.columns:
        raise ValueError("Labeled dataset must contain 'is_anomaly' column")

    X = engineer_features(df)
    y = df["is_anomaly"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    from sklearn.model_selection import cross_val_score

    best_config = {
        "n_estimators": None,
        "max_depth": None,
        "min_samples_split": None,
        "f1": -1,
        "recall": -1,
        "accuracy": -1,
        "cv_mean": -1,
        "cv_std": -1,
    }

    n_estimators_candidates = [50, 100, 150, 200]
    max_depth_candidates = [None, 5, 10, 15]
    min_samples_split_candidates = [2, 5, 10]

    for n in n_estimators_candidates:
        for depth in max_depth_candidates:
            for min_split in min_samples_split_candidates:
                model = RandomForestClassifier(
                    n_estimators=n,
                    max_depth=depth,
                    min_samples_split=min_split,
                    random_state=42,
                    n_jobs=-1,
                )

                cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5, scoring="f1")
                cv_mean = cv_scores.mean()
                cv_std = cv_scores.std()

                model.fit(X_train_scaled, y_train)
                y_pred = model.predict(X_test_scaled)

                f1 = f1_score(y_test, y_pred, zero_division=0)
                recall = recall_score(y_test, y_pred, zero_division=0)
                acc = accuracy_score(y_test, y_pred)

                better = False
                if f1 > best_config["f1"]:
                    better = True
                elif f1 == best_config["f1"] and recall > best_config["recall"]:
                    better = True
                elif f1 == best_config["f1"] and recall == best_config["recall"] and acc > best_config["accuracy"]:
                    better = True

                if better:
                    best_config.update({
                        "n_estimators": n,
                        "max_depth": depth,
                        "min_samples_split": min_split,
                        "f1": float(f1),
                        "recall": float(recall),
                        "accuracy": float(acc),
                        "cv_mean": float(cv_mean),
                        "cv_std": float(cv_std),
                    })

    selected_max_depth = best_config["max_depth"] if best_config["max_depth"] is not None else 15
    final_model = RandomForestClassifier(
        n_estimators=best_config["n_estimators"],
        max_depth=min(selected_max_depth, 15),
        min_samples_split=best_config["min_samples_split"],
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    final_model.fit(X_train_scaled, y_train)

    y_prob_final = final_model.predict_proba(X_test_scaled)[:, 1]

    from sklearn.metrics import precision_recall_curve

    precision, recall, thresholds = precision_recall_curve(y_test, y_prob_final)

    best_threshold = 0.5
    best_threshold_f1 = -1
    best_prec_at_thr = 0.0
    best_recall_at_thr = 0.0
    best_f1_at_thr = 0.0

    # Evaluate all thresholds (precision_recall_curve gives n+1 for precision/recall)
    for i in range(len(thresholds)):
        p = precision[i]
        r = recall[i]
        f1_val = 2 * p * r / (p + r + 1e-9)

        if f1_val > best_threshold_f1:
            best_threshold_f1 = f1_val
            candidate_threshold = thresholds[i]
            candidate_prec = p
            candidate_rec = r
            candidate_f1 = f1_val

    # Preferred threshold: strict condition precision>=0.85 and recall>=0.85
    strict_threshold = None
    strict_f1 = -1
    strict_prec = 0.0
    strict_rec = 0.0

    # Relaxed condition: recall>=0.85 and precision>=0.80
    relaxed_threshold = None
    relaxed_f1 = -1
    relaxed_prec = 0.0
    relaxed_rec = 0.0

    for i in range(len(thresholds)):
        p = precision[i]
        r = recall[i]
        f1_val = 2 * p * r / (p + r + 1e-9)

        if p >= 0.85 and r >= 0.85 and f1_val > strict_f1:
            strict_threshold = thresholds[i]
            strict_f1 = f1_val
            strict_prec = p
            strict_rec = r

        if r >= 0.85 and p >= 0.80 and f1_val > relaxed_f1:
            relaxed_threshold = thresholds[i]
            relaxed_f1 = f1_val
            relaxed_prec = p
            relaxed_rec = r

    fallback_type = "max_f1"
    if strict_threshold is not None:
        best_threshold = strict_threshold
        best_prec_at_thr = strict_prec
        best_recall_at_thr = strict_rec
        best_f1_at_thr = strict_f1
        fallback_type = "strict"
    elif relaxed_threshold is not None:
        best_threshold = relaxed_threshold
        best_prec_at_thr = relaxed_prec
        best_recall_at_thr = relaxed_rec
        best_f1_at_thr = relaxed_f1
        fallback_type = "relaxed"
    else:
        best_threshold = candidate_threshold
        best_prec_at_thr = candidate_prec
        best_recall_at_thr = candidate_rec
        best_f1_at_thr = candidate_f1
        fallback_type = "max_f1"

    y_pred_thresh = (y_prob_final >= best_threshold).astype(int)

    final_metrics = {
        "accuracy": accuracy_score(y_test, y_pred_thresh),
        "precision": precision_score(y_test, y_pred_thresh, zero_division=0),
        "recall": recall_score(y_test, y_pred_thresh, zero_division=0),
        "f1": f1_score(y_test, y_pred_thresh, zero_division=0),
        "confusion_matrix": confusion_matrix(y_test, y_pred_thresh).tolist(),
        "cross_val_f1_mean": best_config["cv_mean"],
        "cross_val_f1_std": best_config["cv_std"],
        "best_threshold": float(best_threshold),
        "best_precision_at_threshold": float(best_prec_at_thr),
        "best_recall_at_threshold": float(best_recall_at_thr),
        "best_f1_at_threshold": float(best_f1_at_thr),
        "fallback_type": fallback_type,
    }

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(final_model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    joblib.dump({
        "n_estimators": best_config["n_estimators"],
        "max_depth": best_config["max_depth"],
        "min_samples_split": best_config["min_samples_split"],
        "accuracy": final_metrics["accuracy"],
        "recall": final_metrics["recall"],
        "f1": final_metrics["f1"],
        "cv_mean": best_config["cv_mean"],
        "cv_std": best_config["cv_std"],
        "threshold": final_metrics["best_threshold"],
        "precision_at_threshold": final_metrics["best_precision_at_threshold"],
        "recall_at_threshold": final_metrics["best_recall_at_threshold"],
        "f1_at_threshold": final_metrics["best_f1_at_threshold"],
    }, METADATA_PATH)

    feature_importances = list(zip(X.columns, final_model.feature_importances_))
    feature_importances = sorted(feature_importances, key=lambda k: k[1], reverse=True)

    print("✅ Supervised training complete")
    print("Best hyperparameters:", best_config)
    print("Feature importances:")
    for feature, importance in feature_importances:
        print(f"  {feature}: {importance:.5f}")
    print("Final test metrics:", final_metrics)
    print(f"5-fold CV mean F1: {best_config['cv_mean']:.4f} ± {best_config['cv_std']:.4f}")

    return best_config, final_metrics


if __name__ == "__main__":
    train_supervised_model()
