# Project report

## Chapter 1 — Introduction

Visual quality inspection is a common manufacturing task. This project studies a software architecture that processes image frames locally and reports defect events and periodic aggregates. The prototype uses generated images so the development workflow is reproducible and does not require proprietary factory data.

## Chapter 2 — Requirements and scope

The requested demonstrator includes a five-class dataset, supervised and normal-only models, ONNX inference, MQTT, REST persistence, a dashboard, measured evaluation, and basic security controls. The scope is a workstation simulation. There are no physical cameras, actuators, PLCs, Jetson devices, or safety functions.

## Chapter 3 — Design and implementation

Procedural image synthesis produces normal products and four defect styles. A compact CNN learns known classes while a convolutional autoencoder learns normal appearance. The exported models are loaded for local inference after OpenCV preprocessing. An event gate and camera cooldown limit redundant alerts. The edge worker publishes defect events and periodic summaries to a local broker. The API validates and stores event records and thumbnails in SQLite; Streamlit displays the stored feed.

## Chapter 4 — Verification

The test plan covers data shape and class counts, preprocessing, event filtering, API validation, model loading, broker authorization, and Compose integration. Record the test command, environment, pass/fail/skip counts, and the date after execution. Integration results are valid only for the environment actually used.

## Chapter 5 — Results

**Status: pending execution.** `reports/metrics.json` is the source of measured results. Until a run completes, accuracy, precision, recall, F1, ROC-AUC, false-positive/negative rates, latency, throughput, and bandwidth estimates are unreported. Do not fill these fields with expected or illustrative values. Once measured, include the dataset seed/split, software versions, CPU/device, run settings, and per-class metrics here.

## Chapter 6 — Limitations and future work

Synthetic data is not representative of factory conditions, lighting, surfaces, camera optics, or defect prevalence. A single held-out synthetic set does not establish external validity. CPU timings do not predict Jetson behavior. Future work should add a reviewed real dataset, calibration and drift monitoring, target-device benchmarks, adversarial and failure testing, signed artifacts, authenticated TLS transport, and operational quality-system review.

## Conclusion

The package provides an end-to-end software architecture and reproducible experiment harness for an educational edge-inspection demo. It must remain a research/portfolio prototype until measured and independently validated on representative production data and target equipment.
