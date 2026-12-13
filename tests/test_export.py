import pytest

def test_onnx_artifacts_smoke():
    pytest.importorskip("onnxruntime")
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "models"
    if not (root / "classifier.onnx").exists(): pytest.skip("trained ONNX artifacts not generated")
    assert (root / "classifier.onnx").stat().st_size > 0
