# Test plan

| Area | Checks | Evidence |
|---|---|---|
| Dataset | Reproducibility, image dimensions, labels, requested class counts, split separation | Unit tests and generator metadata |
| Preprocessing | RGB shape/range and deterministic resizing | Unit tests; OpenCV dependency required |
| Event filter | Confidence/anomaly gates, cooldown, rate limit, oversized payload rejection | Dependency-light unit tests |
| API | Health, schema validation, duplicate event IDs, normal-frame rejection, summary and metrics endpoints | FastAPI TestClient + isolated SQLite |
| Model | ONNX input/output shapes, class ordering, CPU inference | Integration tests; trained ONNX artifacts and runtime required |
| Security | MQTT credentials/ACLs, bounded payload, local-only target guard | Pure unit tests plus opt-in broker integration on loopback |
| Deployment | Compose services healthy, model initialization, end-to-end event and dashboard | Docker Compose integration on a host with Docker available |

## Acceptance criteria

All dependency-light tests pass. Dataset has the specified 2,000 images, dimensions, and class proportions. Evaluation writes actual measured results and classwise metrics. ONNX runtime smoke test passes. Broker/API/dashboard integrate on loopback. Security checks demonstrate rejected invalid credentials and unauthorized publish/read behavior. Any skipped test or unavailable component is reported explicitly; synthetic metrics are not presented as production performance.

## Execution

Run `python -m pytest -q` for the available suite. Run `python -m scripts.run_demo` after installing the full ML requirements to generate data, train/export, and measure. Run `docker compose up --build` for the integration demo after configuring `.env`.
