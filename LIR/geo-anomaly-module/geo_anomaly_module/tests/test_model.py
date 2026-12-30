import pytest
import numpy as np
from src.models.predict_model import predict_with_score


def test_predict_with_score():
    # Sample data
    data = {
        "lat": 40.7128,
        "lng": -74.0060,
        "speed": 50.0
    }

    prediction, score = predict_with_score(data)

    # Check types (accept numpy types)
    assert isinstance(prediction, (int, float, np.integer, np.floating))
    assert isinstance(score, (int, float, np.integer, np.floating))

    # Prediction should be 0 or 1 (normal=0, anomaly=1)
    assert int(prediction) in [0, 1]

    print(f"Prediction: {prediction}, Score: {score}")


def test_evaluate_model_metrics():
    from src.models.evaluate_model import evaluate_model

    # This requires model/scaler already trained and labeled file available.
    metrics = evaluate_model()

    assert "accuracy" in metrics
    assert "precision" in metrics
    assert "recall" in metrics
    assert "f1" in metrics
    assert 0.0 <= metrics["accuracy"] <= 1.0


if __name__ == "__main__":
    test_predict_with_score()
    print("Model test passed!")