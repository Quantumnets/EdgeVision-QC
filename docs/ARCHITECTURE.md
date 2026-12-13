# Architecture

```mermaid
flowchart LR
  G[Procedural dataset] --> T[CNN and normal-only autoencoder training]
  T --> O[ONNX export]
  C[Simulated camera frames] --> P[OpenCV preprocessing]
  O --> I[Local ONNX Runtime inference]
  P --> I
  I --> F[Confidence/anomaly gate and cooldown]
  F -->|defect only| M[Local MQTT broker]
  M --> A[FastAPI MQTT consumer]
  A --> D[(SQLite and JPEG thumbnails)]
  D --> S[Streamlit dashboard]
  I -->|periodic aggregates| M
```

## Components and trust boundaries

- Dataset generation, training, export, and evaluation are offline development stages.
- The edge process receives simulated frames, runs inference locally, and emits validated, bounded defect messages and periodic aggregates. Raw images are not published.
- Mosquitto uses separate edge/API/viewer credentials and ACLs; Docker ports bind to loopback.
- The API validates event schemas, base64 image size, and duplicate event IDs before persistence. The dashboard reads the API and renders summaries and thumbnails.
- The workstation, containers, generated images, and SQLite volume are a local lab trust zone. No external network exposure is intended.

## Data flow

Generated labels feed training and stratified evaluation. The edge worker preprocesses each synthetic frame, gets class probabilities and an autoencoder reconstruction score, applies the configured event gate, and publishes only defect events. Periodic summaries carry frame count, defect count, byte counts, and average inference duration. The API persists these for display. The bandwidth indicator is a simplified comparison of raw JPEG bytes with event payload bytes; it excludes MQTT/TCP/IP overhead and should be labeled as an estimate.
