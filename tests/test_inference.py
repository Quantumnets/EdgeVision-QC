import pytest

def test_preprocessing_shape():
    cv2 = pytest.importorskip("cv2")
    import numpy as np
    from edge.preprocess import preprocess_bgr
    image = np.zeros((64, 80, 3), dtype=np.uint8)
    tensor = preprocess_bgr(image)
    assert tuple(tensor.shape) == (1, 3, 128, 128)
