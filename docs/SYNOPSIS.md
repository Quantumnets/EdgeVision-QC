# Project synopsis

## Problem

Manual inspection can be slow and inconsistent, while transmitting every camera frame can consume network and storage capacity. This prototype explores local inference and exception-only reporting for a controlled, synthetic inspection task.

## Objectives

1. Create a reproducible synthetic image dataset with five balanced-by-specification classes.
2. Train a compact CNN and a normal-only convolutional autoencoder.
3. Export to ONNX and run edge inference through OpenCV preprocessing and ONNX Runtime.
4. Filter duplicate/low-confidence events and publish defect events over MQTT.
5. Store events and one-minute summaries in SQLite and display them in a local dashboard.
6. Measure model quality, latency, throughput, and event-only payload savings without fabricating results.

## Scope and method

The scope is a workstation simulation with generated images and simulated camera IDs. It includes a reproducible dataset generator, training and export scripts, an inference worker, MQTT broker configuration, REST service, dashboard, and security boundary tests. It excludes real cameras, PLCs, production reject actuators, safety functions, real defect datasets, and NVIDIA hardware or proprietary SDKs.

## Expected deliverables

Source code, Compose configuration, synthetic data generator, train/evaluate/export pipeline, API and dashboard, threat model, tests, report, presentation outline, and measured metrics when the workflow is run in a sufficiently provisioned environment.

## Limitations

Procedural images are visually simple and may produce misleadingly easy test cases. Anomaly threshold selection is only a prototype method. Host CPU timings are not edge-device timings. Dataset-level accuracy does not demonstrate industrial fitness, and the system must not control safety or product-release decisions.
