import os
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from src.utils.geo_utils import calculate_distance

MODEL_PATH = "model/anomaly_model.pkl"
SCALER_PATH = "model/scaler.pkl"
METADATA_PATH = "model/model_metadata.pkl"
LABELED_DATA_PATH = "data/raw/labeled_driver_data.csv"


def bearing_difference(prev_bearing, next_bearing):
    diff = abs(next_bearing - prev_bearing) % 360
    return diff if diff <= 180 else 360 - diff


def engineer_features(df):
    df = df.copy().reset_index(drop=True)
    if "speed" not in df.columns or "lat" not in df.columns or "lng" not in df.columns:
        raise ValueError("Input dataframe must include lat,lng,speed columns")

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


def rule_based_override(df, speed_threshold=90, stop_threshold=5):
    return ((df["speed"] > speed_threshold) | (df["speed"] < stop_threshold)).astype(int)


def evaluate_model(labeled_path: str = LABELED_DATA_PATH):
    if not os.path.exists(MODEL_PATH) or not os.path.exists(SCALER_PATH):
        raise FileNotFoundError("Model/scaler not found. Run src.models.train_model first.")

    df = pd.read_csv(labeled_path)
    if "is_anomaly" not in df.columns:
        raise ValueError("labeled data must include is_anomaly column")

    features = engineer_features(df)
    scaler = joblib.load(SCALER_PATH)
    model = joblib.load(MODEL_PATH)

    X_scaled = scaler.transform(features)
    y_true = df["is_anomaly"].astype(int)

    y_prob = model.predict_proba(X_scaled)[:, 1]

    # apply stored threshold from training
    metadata = joblib.load(METADATA_PATH) if os.path.exists(METADATA_PATH) else {}
    threshold = metadata.get("threshold", 0.5)

    y_pred = (y_prob >= threshold).astype(int)

    from sklearn.model_selection import cross_val_score
    from sklearn.metrics import precision_recall_curve

    cv_scores = cross_val_score(model, X_scaled, y_true, cv=5, scoring="f1")
    cv_mean = cv_scores.mean()
    cv_std = cv_scores.std()

    precision, recall, thresholds = precision_recall_curve(y_true, y_prob)

    best_i = np.argmax(2 * precision[:-1] * recall[:-1] / (precision[:-1] + recall[:-1] + 1e-9))
    best_pr_threshold = thresholds[best_i] if len(thresholds) > 0 else threshold
    best_pr_precision = precision[best_i]
    best_pr_recall = recall[best_i]

    selected_threshold = metadata.get("threshold", best_pr_threshold)
    selected_prec = metadata.get("precision_at_threshold", best_pr_precision)
    selected_rec = metadata.get("recall_at_threshold", best_pr_recall)
    selected_f1 = metadata.get("f1_at_threshold", 2 * selected_prec * selected_rec / (selected_prec + selected_rec + 1e-9))
    fallback_type = metadata.get("fallback_type", "max_f1")

    print(f"Threshold selection mode: {fallback_type}")
    print(f"Best precision-recall curve threshold: {best_pr_threshold:.4f}")
    print(f"  precision: {best_pr_precision:.4f}")
    print(f"  recall: {best_pr_recall:.4f}")

    print(f"Selected threshold for prediction: {selected_threshold:.4f}")
    print(f"  precision (@ selected): {selected_prec:.4f}")
    print(f"  recall (@ selected): {selected_rec:.4f}")
    print(f"  f1 (@ selected): {selected_f1:.4f}")

    metrics = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "cross_val_f1_mean": float(cv_mean),
        "cross_val_f1_std": float(cv_std),
        "selected_threshold": float(selected_threshold),
        "selected_precision_at_threshold": float(selected_prec),
        "selected_recall_at_threshold": float(selected_rec),
        "selected_f1_at_threshold": float(selected_f1),
        "pr_best_threshold": float(best_pr_threshold),
        "pr_best_precision": float(best_pr_precision),
        "pr_best_recall": float(best_pr_recall),
    }

    return metrics


if __name__ == "__main__":
    print("Evaluating model using labeled data:", LABELED_DATA_PATH)
    result = evaluate_model()
    print("✅ Evaluation results")
    for k, v in result.items():
        print(f"  {k}: {v}")

