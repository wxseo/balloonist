from pathlib import Path
from urllib.error import URLError

import pytest
from PIL import Image

from app.models import OcrOptions
from app.ocr_cache import ocr_cache_key
from app.ocr_providers import (
    AliyunOcrProvider,
    BaiduOcrProvider,
    PaddleOcrProvider,
    aliyun_configure,
    cloud_ocr_image_payload,
    get_ocr_provider,
    location_to_bbox,
    normalize_aliyun_result,
    normalize_baidu_result,
    normalize_paddle_result,
    rescale_text_boxes,
    should_fallback_to_aliyun,
)


def test_get_ocr_provider_returns_mock_provider(tmp_path: Path) -> None:
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (20, 20), "white").save(image_path)

    provider = get_ocr_provider("mock")
    items = provider.recognize(image_path, 1, OcrOptions(provider="mock"))

    assert provider.name == "mock"
    assert [item.text for item in items] == ["18.3±0.03", "7.95±0.04"]


def test_get_ocr_provider_rejects_unknown_provider() -> None:
    with pytest.raises(ValueError, match="Unsupported OCR provider"):
        get_ocr_provider("cloud_missing")


def test_get_ocr_provider_returns_baidu_provider() -> None:
    provider = get_ocr_provider("cloud_baidu")

    assert provider.name == "cloud_baidu"


def test_get_ocr_provider_returns_aliyun_provider() -> None:
    provider = get_ocr_provider("cloud_aliyun")

    assert provider.name == "cloud_aliyun"


def test_paddle_cpu_uses_mobile_v5_models() -> None:
    kwargs = PaddleOcrProvider._model_kwargs(
        OcrOptions(provider="local_paddle", ocr_version="PP-OCRv5", device="cpu")
    )

    assert kwargs["text_detection_model_name"] == "PP-OCRv5_mobile_det"
    assert kwargs["text_recognition_model_name"] == "PP-OCRv5_mobile_rec"


def test_paddle_gpu_keeps_version_selected_models() -> None:
    kwargs = PaddleOcrProvider._model_kwargs(
        OcrOptions(provider="local_paddle", ocr_version="PP-OCRv5", device="gpu")
    )

    assert "text_detection_model_name" not in kwargs


def test_normalize_paddle_result_handles_predict_dict_shape() -> None:
    result = [
        {
            "rec_texts": ["18.3"],
            "rec_scores": [0.98],
            "rec_polys": [[[1, 2], [9, 2], [9, 8], [1, 8]]],
        }
    ]

    items = normalize_paddle_result(result, 2)

    assert len(items) == 1
    assert items[0].page == 2
    assert items[0].text == "18.3"
    assert items[0].confidence == 0.98
    assert items[0].bbox == [1, 2, 9, 8]


def test_normalize_baidu_result_maps_location_to_text_box() -> None:
    result = {
        "words_result": [
            {
                "words": "18.3±0.03",
                "location": {"left": 10, "top": 20, "width": 80, "height": 16},
                "probability": {"average": 0.96},
            }
        ]
    }

    items = normalize_baidu_result(result, 1)

    assert len(items) == 1
    assert items[0].page == 1
    assert items[0].text == "18.3±0.03"
    assert items[0].confidence == 0.96
    assert items[0].bbox == [10, 20, 90, 36]


def test_normalize_aliyun_result_maps_prism_words_info() -> None:
    result = {
        "prism_wordsInfo": [
            {
                "word": "R1.28±0.03",
                "pos": [{"x": 10, "y": 20}, {"x": 90, "y": 20}, {"x": 90, "y": 42}, {"x": 10, "y": 42}],
                "prob": 0.93,
            }
        ]
    }

    items = normalize_aliyun_result(result, 2)

    assert len(items) == 1
    assert items[0].page == 2
    assert items[0].text == "R1.28±0.03"
    assert items[0].confidence == 0.93
    assert items[0].bbox == [10, 20, 90, 42]


def test_normalize_aliyun_result_unwraps_nested_json_result() -> None:
    result = {
        "data": '{"words_result":[{"words":"18.3","location":{"left":1,"top":2,"width":30,"height":8}}]}'
    }

    items = normalize_aliyun_result(result, 1)

    assert len(items) == 1
    assert items[0].text == "18.3"
    assert items[0].bbox == [1, 2, 31, 10]


def test_aliyun_request_body_matches_market_example() -> None:
    body = AliyunOcrProvider._request_body("image", "base64-image")

    assert body["image"] == "base64-image"
    assert body["configure"] == {
        "min_size": 16,
        "output_prob": True,
        "output_keypoints": False,
        "skip_detection": False,
        "dir_assure": False,
    }


def test_aliyun_configure_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALIYUN_OCR_CONFIGURE", '{"output_keypoints": true, "dir_assure": true}')

    configure = aliyun_configure(AliyunOcrProvider.default_configure)

    assert configure["output_keypoints"] is True
    assert configure["dir_assure"] is True
    assert configure["output_prob"] is True


def test_baidu_post_form_retries_transient_url_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BAIDU_OCR_TRANSPORT", "urllib")
    calls = {"count": 0}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self) -> bytes:
            return b'{"words_result":[]}'

    def fake_urlopen(request, timeout):
        calls["count"] += 1
        if calls["count"] == 1:
            raise URLError("Connection reset by peer")
        return Response()

    monkeypatch.setattr("app.ocr_providers.urlopen", fake_urlopen)
    monkeypatch.setattr("app.ocr_providers.sleep", lambda _: None)

    result = BaiduOcrProvider._post_form("https://example.test", b"a=1", 1)

    assert result == {"words_result": []}
    assert calls["count"] == 2


def test_baidu_post_form_uses_curl_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    class Result:
        returncode = 0
        stdout = b'{"words_result":[]}\n200'
        stderr = b""

    calls: list[list[str]] = []
    monkeypatch.delenv("BAIDU_OCR_TRANSPORT", raising=False)
    monkeypatch.setattr("app.ocr_providers.shutil.which", lambda command: "/usr/bin/curl")
    monkeypatch.setattr(
        "app.ocr_providers.subprocess.run",
        lambda command, **kwargs: calls.append(command) or Result(),
    )

    result = BaiduOcrProvider._post_form("https://example.test", b"a=1", 1)

    assert result == {"words_result": []}
    assert calls[0][0] == "curl"


def test_baidu_fallback_requires_transient_error_and_aliyun_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALIYUN_OCR_APPCODE", "appcode")

    assert not should_fallback_to_aliyun(RuntimeError("百度 OCR 请求失败: Connection reset by peer"))
    monkeypatch.setenv("BAIDU_OCR_FALLBACK_PROVIDER", "cloud_aliyun")
    assert should_fallback_to_aliyun(RuntimeError("百度 OCR 请求失败: Connection reset by peer"))
    assert not should_fallback_to_aliyun(RuntimeError("百度 OCR 返回错误: invalid token"))


def test_cloud_ocr_image_payload_resizes_large_images(tmp_path: Path) -> None:
    image_path = tmp_path / "large.png"
    Image.new("RGB", (120, 80), "white").save(image_path)

    payload, scale = cloud_ocr_image_payload(image_path, max_edge=60, max_form_bytes=100_000)

    assert payload
    assert scale == 0.5


def test_rescale_text_boxes_maps_cloud_coordinates_back() -> None:
    items = normalize_baidu_result(
        {"words_result": [{"words": "18.3", "location": {"left": 10, "top": 20, "width": 30, "height": 10}}]},
        1,
    )

    rescaled = rescale_text_boxes(items, 0.5)

    assert rescaled[0].bbox == [20, 40, 80, 60]


def test_location_to_bbox_rejects_missing_location() -> None:
    assert location_to_bbox({"left": 1, "top": 2}) == []


def test_ocr_cache_key_includes_provider(tmp_path: Path) -> None:
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (20, 20), "white").save(image_path)

    paddle_key = ocr_cache_key(image_path, OcrOptions(provider="local_paddle"))
    mock_key = ocr_cache_key(image_path, OcrOptions(provider="mock"))
    baidu_key = ocr_cache_key(image_path, OcrOptions(provider="cloud_baidu"))
    aliyun_key = ocr_cache_key(image_path, OcrOptions(provider="cloud_aliyun"))

    assert paddle_key != mock_key
    assert baidu_key not in {paddle_key, mock_key}
    assert aliyun_key not in {paddle_key, mock_key, baidu_key}
