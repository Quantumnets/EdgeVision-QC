.PHONY: up down test dataset train evaluate demo security
up:
	docker compose up --build
down:
	docker compose down
test:
	python -m pytest -q
dataset:
	python -m dataset.generate_dataset --output data/generated
train: dataset
	python -m ml.train_classifier
	python -m ml.train_autoencoder
	python -m ml.export_onnx
evaluate: train
	python -m ml.evaluate
demo: evaluate
	docker compose up --build
security:
	python -m security.local_security_tests --host 127.0.0.1

