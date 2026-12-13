"""Evaluate ONNX models on the fixed test split and write actual metrics."""
from __future__ import annotations

import base64
import io
import json
import platform
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score)

from ml.data import CLASSES, LABEL_TO_ID, PartDataset

def main() -> None:
    root = Path("data/generated"); model_dir = Path("models")
    dataset = PartDataset(root, "test")
    val_normal = PartDataset(root, "val", only_normal=True)
    class_session = ort.InferenceSession(str(model_dir / "classifier.onnx"), providers=["CPUExecutionProvider"])
    ae_session = ort.InferenceSession(str(model_dir / "autoencoder.onnx"), providers=["CPUExecutionProvider"])
    cal = json.loads((model_dir / "autoencoder_calibration.json").read_text(encoding="utf-8"))
    ae_threshold = float(cal["threshold"])
    # Calibrate an intensity-variation baseline using normal validation images only.
    baseline_normal = []
    for x, _ in val_normal:
        baseline_normal.append(float(x.numpy().std()))
    baseline_threshold = float(np.quantile(baseline_normal, .95))
    y_true: list[int] = []; y_pred: list[int] = []; probabilities: list[list[float]] = []
    anomaly_scores: list[float] = []; baseline_scores: list[float] = []
    latencies: list[float] = []; frame_bytes = 0; event_bytes = 0; warm = 0
    for x, label in dataset:
        arr = x.numpy()[None, ...].astype(np.float32)
        t0 = time.perf_counter()
        logits = class_session.run(["logits"], {"image": arr})[0][0]
        reconstruction = ae_session.run(["reconstruction"], {"image": arr})[0]
        elapsed = (time.perf_counter() - t0) * 1000
        if warm >= 5: latencies.append(elapsed)
        else: warm += 1
        exp = np.exp(logits - np.max(logits)); prob = exp / exp.sum()
        pred = int(np.argmax(prob)); score = float(np.mean(np.square(reconstruction - arr)))
        y_true.append(int(label)); y_pred.append(pred); probabilities.append(prob.tolist())
        anomaly_scores.append(score); baseline_scores.append(float(x.numpy().std()))
        source_path = root / dataset.rows[len(y_true)-1]["path"]
        image_nbytes = source_path.stat().st_size; frame_bytes += image_nbytes
        if pred != LABEL_TO_ID["normal"] or score > ae_threshold:
            thumb = Image.fromarray(np.asarray(x.numpy().transpose(1, 2, 0) * 255, dtype=np.uint8))
            buff = io.BytesIO(); thumb.save(buff, format="JPEG", quality=70, optimize=True)
            event = {"class": CLASSES[pred], "confidence": float(np.max(prob)), "anomaly_score": score,
                     "thumbnail_b64": base64.b64encode(buff.getvalue()).decode("ascii")}
            event_bytes += len(json.dumps(event, separators=(",", ":")).encode("utf-8"))
    y_arr = np.asarray(y_true); p_arr = np.asarray(y_pred); probs = np.asarray(probabilities)
    is_defect = (y_arr != LABEL_TO_ID["normal"]).astype(int)
    predicted_defect = (p_arr != LABEL_TO_ID["normal"]).astype(int)
    anomaly_fpr = float(((np.asarray(anomaly_scores) > ae_threshold) & (is_defect == 0)).sum() / max((is_defect == 0).sum(), 1))
    anomaly_fnr = float(((np.asarray(anomaly_scores) <= ae_threshold) & (is_defect == 1)).sum() / max((is_defect == 1).sum(), 1))
    auc = float(roc_auc_score(is_defect, anomaly_scores))
    per_class = {}
    for i, name in enumerate(CLASSES):
        truth = (y_arr == i).astype(int); pred = (p_arr == i).astype(int)
        per_class[name] = {"precision": float(precision_score(truth, pred, zero_division=0)),
                           "recall": float(recall_score(truth, pred, zero_division=0)),
                           "f1": float(f1_score(truth, pred, zero_division=0))}
    m = {
        "status": "completed",
        "environment": {"python": platform.python_version(), "onnxruntime": ort.__version__, "provider": "CPUExecutionProvider", "device_note": "Host CPU simulation; not NVIDIA Jetson benchmark"},
        "dataset": {"samples": len(y_arr), "classes": list(CLASSES), "split": "test", "normal_samples": int((is_defect == 0).sum()), "defect_samples": int((is_defect == 1).sum())},
        "classifier": {"accuracy": float(accuracy_score(y_arr, p_arr)), "precision_macro": float(precision_score(y_arr, p_arr, average="macro", zero_division=0)),
            "recall_macro": float(recall_score(y_arr, p_arr, average="macro", zero_division=0)), "f1_macro": float(f1_score(y_arr, p_arr, average="macro", zero_division=0)),
            "confusion_matrix_labels": list(CLASSES), "confusion_matrix": confusion_matrix(y_arr, p_arr, labels=list(range(len(CLASSES)))).tolist(),
            "per_class": per_class, "defect_false_positive_rate": float(((predicted_defect == 1) & (is_defect == 0)).sum() / max((is_defect == 0).sum(), 1)),
            "defect_false_negative_rate": float(((predicted_defect == 0) & (is_defect == 1)).sum() / max((is_defect == 1).sum(), 1))},
        "autoencoder": {"roc_auc": auc, "normal_validation_threshold_mse": ae_threshold, "false_positive_rate": anomaly_fpr, "false_negative_rate": anomaly_fnr},
        "baseline": {"name": "normal-validation 95th-percentile image-intensity standard deviation", "threshold": baseline_threshold,
            "false_positive_rate": float(((np.asarray(baseline_scores) > baseline_threshold) & (is_defect == 0)).sum() / max((is_defect == 0).sum(), 1)),
            "false_negative_rate": float(((np.asarray(baseline_scores) <= baseline_threshold) & (is_defect == 1)).sum() / max((is_defect == 1).sum(), 1))},
        "edge_runtime": {"mean_inference_latency_ms": float(np.mean(latencies)), "p95_inference_latency_ms": float(np.percentile(latencies, 95)),
            "frames_per_second": float(1000 / max(np.mean(latencies), 1e-9)), "measured_frames": len(latencies), "artificial_delay_included": False},
        "bandwidth": {"raw_test_frame_bytes": frame_bytes, "defect_event_payload_bytes_estimate": event_bytes,
            "estimated_saving_percent": float(100 * (1 - event_bytes / max(frame_bytes, 1))),
            "note": "Measured source image and JSON/base64 JPEG event sizes; excludes MQTT/TCP/IP headers, summaries, retransmissions, and broker overhead."},
        "limitations": ["Synthetic images only", "CPU measurements do not predict Jetson latency", "No factory line or physical camera was tested", "Thresholds require validation on representative production data"],
    }
    Path("reports").mkdir(exist_ok=True)
    Path("reports/metrics.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print(json.dumps(m, indent=2))

if __name__ == "__main__": main()

