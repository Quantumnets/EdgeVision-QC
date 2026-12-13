# 12-slide presentation outline

1. **Title:** EdgeVision-QC, software-only edge visual inspection simulation.
2. **Problem:** Image inspection and raw-frame transport challenges.
3. **Scope:** Synthetic camera and workstation prototype; explicit exclusions.
4. **Workflow:** Data → train → export → local inference → defect event.
5. **Synthetic dataset:** Five classes, 128×128, 2,000 target images, seeded splits.
6. **Models:** CNN for known classes and normal-only autoencoder for anomaly score.
7. **Edge software:** OpenCV preprocessing, ONNX Runtime, event filter/cooldown.
8. **Messaging and storage:** MQTT ACLs, FastAPI validation, SQLite.
9. **Dashboard:** Show the live local event view and summary metrics after running.
10. **Evaluation:** Insert only values produced in `reports/metrics.json`; include environment and classwise results.
11. **Security and limitations:** Loopback deployment, synthetic-data limits, no safety rating.
12. **NVIDIA alignment and next steps:** Independent project; possible future Jetson/TensorRT benchmark, no NVIDIA affiliation or claim.
