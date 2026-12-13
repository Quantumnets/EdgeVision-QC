# Viva questions and answers

1. **What is the goal?** Demonstrate a local visual-inspection pipeline on generated images.
2. **Why edge inference?** It can reduce raw-frame transport and support local response; this demo measures only a simplified estimate.
3. **What are the classes?** Normal, scratch, stain, crack, and missing component.
4. **Why synthetic data?** It makes the project reproducible without factory images; it does not prove real-world generalization.
5. **What does the CNN do?** Classifies each image among the known labels.
6. **Why an autoencoder?** Trained only on normal images, reconstruction error can flag unusual appearance.
7. **What is ONNX?** A portable model exchange format used here for inference deployment.
8. **Why OpenCV?** Image decoding, color conversion, and resizing before inference.
9. **Why publish defect events only?** To avoid sending each full frame in this prototype.
10. **What is MQTT?** A lightweight publish/subscribe messaging protocol.
11. **What does FastAPI provide?** Validated HTTP endpoints for events, summaries, metrics, and health.
12. **Why SQLite?** Simple local persistence for a single-workstation demo.
13. **What does the dashboard show?** Stored event labels, thumbnails, and operating summaries.
14. **What is a false positive?** A normal example incorrectly reported as defective.
15. **What is a false negative?** A defective example predicted as normal.
16. **Why use a confusion matrix?** It shows which classes are confused with each other.
17. **What is F1?** The harmonic mean of precision and recall.
18. **Why separate validation and test data?** Validation supports model choices; test data estimates performance on held-out examples.
19. **How are splits made?** Stratified and seeded to preserve class proportions reproducibly.
20. **What does cooldown do?** Suppresses repeated alerts from one camera within a configured interval.
21. **Is the latency a Jetson benchmark?** No; it is host CPU timing and any edge delay is simulated.
22. **Is this a safety-rated inspection system?** No; it has no safety certification or production validation.
23. **Is it an NVIDIA project?** No; it is independent and only conceptually aligned to edge vision.
24. **How could it be extended?** Test representative real images, validate calibration and thresholds, then benchmark on target hardware.
25. **What must be done before deployment?** Data governance, industrial validation, cybersecurity review, failure analysis, human oversight, and qualified production integration.
