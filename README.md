# EdgeVision-QC

Software-only edge-AI visual quality inspection simulation for smart manufacturing.

An independent academic portfolio project using synthetic image data, a CNN plus normal-only autoencoder, ONNX Runtime, OpenCV, MQTT, FastAPI/SQLite, and Streamlit. It is not an NVIDIA product or endorsement and does not use Jetson, Metropolis, CUDA, TensorRT, DeepStream, or TAO. No metrics are claimed until a training/evaluation run records them in `reports/metrics.json`.

The complete source and documentation are in this repository. Run the local Docker Compose demo after configuring `.env` as described in the project README. This is not a production or safety-rated inspection system.