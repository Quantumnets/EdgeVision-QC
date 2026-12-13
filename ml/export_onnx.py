"""Export classifier and reconstruction model to fixed-shape ONNX graphs."""
from pathlib import Path

import torch

from ml.models import ConvAutoencoder, SmallCNN

def main() -> None:
    model_dir = Path("models")
    classifier = SmallCNN(5)
    state = torch.load(model_dir / "classifier.pt", map_location="cpu", weights_only=True)
    classifier.load_state_dict(state["state_dict"]); classifier.eval()
    dummy = torch.zeros(1, 3, 128, 128)
    torch.onnx.export(classifier, dummy, model_dir / "classifier.onnx", input_names=["image"], output_names=["logits"], opset_version=17, dynamo=False)
    autoencoder = ConvAutoencoder()
    state = torch.load(model_dir / "autoencoder.pt", map_location="cpu", weights_only=True)
    autoencoder.load_state_dict(state["state_dict"]); autoencoder.eval()
    torch.onnx.export(autoencoder, dummy, model_dir / "autoencoder.onnx", input_names=["image"], output_names=["reconstruction"], opset_version=17, dynamo=False)
    print("Exported models/classifier.onnx and models/autoencoder.onnx")

if __name__ == "__main__": main()

