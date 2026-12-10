import base64
import json
import os
import shutil
import subprocess
from io import BytesIO
from pathlib import Path
from time import sleep, time
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image

from app.models import OcrOptions, TextBox


CLOUD_OCR_MAX_EDGE = 8192
CLOUD_OCR_MAX_FORM_BYTES = 9_500_000


class OcrProvider(Protocol):
    name: str

    def recognize(self, image_path: Path, page: int, options: OcrOptions) -> list[TextBox]:
        ...


class PaddleOcrProvider:
    name = "local_paddle"

    def __init__(self) -> None:
        self._ocr: Any | None = None
        self._options: OcrOptions | None = None

    def recognize(self, image_path: Path, page: int, options: OcrOptions) -> list[TextBox]:
        ocr = self._load(options)
        result = self._run_ocr(ocr, image_path)
        return normalize_paddle_result(result, page)

    def _load(self, options: OcrOptions) -> Any:
        paddle_options = options.model_copy(update={"provider": "local_paddle"})
        if self._ocr is None or self._options != paddle_options:
            try:
                from paddleocr import PaddleOCR
            except Exception as exc:  # pragma: no cover - depends on local native deps
                raise RuntimeError(
                    "PaddleOCR is not installed or cannot be imported. "
                    "Install requirements in a Python 3.10/3.11 environment."
                ) from exc

            kwargs = self._model_kwargs(paddle_options)
            self._ocr = self._build_ocr(PaddleOCR, kwargs)
            self._options = paddle_options
        return self._ocr

    @staticmethod
    def _model_kwargs(options: OcrOptions) -> dict[str, Any]:
        kwargs = {
            "lang": options.lang,
            "ocr_version": options.ocr_version,
            "device": options.device,
            "use_doc_orientation_classify": options.use_doc_orientation_classify,
            "use_doc_unwarping": options.use_doc_unwarping,
            "use_textline_orientation": options.use_textline_orientation,
        }
        if options.ocr_version == "PP-OCRv5":
            profile = options.model_profile
            if profile != "auto" or options.device == "cpu":
                profile = "mobile" if profile == "auto" else profile
                kwargs.update(
                    {
                        "text_detection_model_name": f"PP-OCRv5_{profile}_det",
                        "text_recognition_model_name": f"PP-OCRv5_{profile}_rec",
                    }
                )
        return kwargs

    @staticmethod
    def _build_ocr(paddle_ocr: Any, kwargs: dict[str, Any]) -> Any:
        try:
            return paddle_ocr(**kwargs)
        except TypeError:
            fallback = {"lang": kwargs["lang"], "use_angle_cls": kwargs["use_textline_orientation"]}
            return paddle_ocr(**fallback)

    @staticmethod
    def _run_ocr(ocr: Any, image_path: Path) -> Any:
        if hasattr(ocr, "predict"):
            return ocr.predict(str(image_path))
        return ocr.ocr(str(image_path), cls=True)


class MockOcrProvider:
    name = "mock"

    def recognize(self, image_path: Path, page: int, options: OcrOptions) -> list[TextBox]:
        return [
            TextBox(page=page, text="18.3±0.03", confidence=1.0, bbox=[100, 100, 180, 130]),
            TextBox(page=page, text="7.95±0.04", confidence=1.0, bbox=[220, 100, 310, 130]),
        ]


class BaiduOcrProvider:
    name = "cloud_baidu"
    token_url = "https://aip.baidubce.com/oauth/2.0/token"
    default_endpoint = "https://aip.baidubce.com/rest/2.0/ocr/v1/accurate"

    def __init__(self) -> None:
        self._access_token: str | None = None
        self._access_token_expires_at = 0.0

    def recognize(self, image_path: Path, page: int, options: OcrOptions) -> list[TextBox]:
        try:
            response, scale = self._request_ocr(image_path)
        except RuntimeError as exc:
            if should_fallback_to_aliyun(exc):
                return AliyunOcrProvider().recognize(image_path, page, options)
            raise
        return rescale_text_boxes(normalize_baidu_result(response, page), scale)

    def _request_ocr(self, image_path: Path) -> tuple[dict[str, Any], float]:
        endpoint = os.getenv("BAIDU_OCR_ENDPOINT", self.default_endpoint)
        token = os.getenv("BAIDU_OCR_ACCESS_TOKEN") or self._get_access_token()
        url = f"{endpoint}?access_token={token}"
        image_payload, scale = cloud_ocr_image_payload(image_path)
        data = urlencode(
            {
                "image": image_payload,
                "language_type": os.getenv("BAIDU_OCR_LANGUAGE_TYPE", "CHN_ENG"),
                "detect_direction": "false",
                "paragraph": "false",
                "probability": "true",
            }
        ).encode("utf-8")
        timeout = min(30.0, max(5.0, float(os.getenv("BAIDU_OCR_TIMEOUT_SECONDS", "18"))))
        return self._post_form(url, data, timeout=timeout), scale

    def _get_access_token(self) -> str:
        now = time()
        if self._access_token and now < self._access_token_expires_at - 60:
            return self._access_token

        api_key = os.getenv("BAIDU_OCR_API_KEY")
        secret_key = os.getenv("BAIDU_OCR_SECRET_KEY")
        if not api_key or not secret_key:
            raise RuntimeError(
                "百度 OCR 未配置。请设置环境变量 BAIDU_OCR_API_KEY 和 BAIDU_OCR_SECRET_KEY 后重启服务。"
            )

        token_payload = urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": api_key,
                "client_secret": secret_key,
            }
        ).encode("utf-8")
        response = self._post_form(self.token_url, token_payload, timeout=20)
        access_token = response.get("access_token")
        if not access_token:
            raise RuntimeError(f"百度 OCR 获取 access_token 失败: {response}")

        expires_in = float(response.get("expires_in") or 0)
        self._access_token = str(access_token)
        self._access_token_expires_at = now + expires_in
        return self._access_token

    @staticmethod
    def _post_form(url: str, data: bytes, timeout: float) -> dict[str, Any]:
        transport = os.getenv("BAIDU_OCR_TRANSPORT", "auto").strip().lower()
        if transport != "urllib" and shutil.which("curl"):
            return curl_post_form(url, data, timeout, "百度 OCR")

        request = Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "drawing-ocr/0.1",
                "Connection": "close",
            },
            method="POST",
        )
        attempts = max(1, int(os.getenv("BAIDU_OCR_RETRIES", "2")))
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                with urlopen(request, timeout=timeout) as response:
                    body = response.read().decode("utf-8")
                break
            except HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                if exc.code < 500 or attempt == attempts - 1:
                    raise RuntimeError(f"百度 OCR 请求失败 HTTP {exc.code}: {detail}") from exc
                last_error = exc
            except URLError as exc:
                last_error = exc
                if attempt == attempts - 1:
                    raise RuntimeError(f"百度 OCR 请求失败: {exc.reason}") from exc
            if attempt < attempts - 1:
                sleep(0.6 * (attempt + 1))
        else:  # pragma: no cover - defensive only
            raise RuntimeError(f"百度 OCR 请求失败: {last_error}")

        try:
            result = json.loads(body)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"百度 OCR 返回非 JSON 响应: {body[:200]}") from exc

        if result.get("error_code") or result.get("error"):
            raise RuntimeError(f"百度 OCR 返回错误: {result}")
        return result


class AliyunOcrProvider:
    name = "cloud_aliyun"
    default_endpoint = "https://tysbgpu.market.alicloudapi.com/api/predict/ocr_general"
    default_configure = {
        "min_size": 16,
        "output_prob": True,
        "output_keypoints": False,
        "skip_detection": False,
        "dir_assure": False,
    }

    def recognize(self, image_path: Path, page: int, options: OcrOptions) -> list[TextBox]:
        response, scale = self._request_ocr(image_path)
        return rescale_text_boxes(normalize_aliyun_result(response, page), scale)

    def _request_ocr(self, image_path: Path) -> tuple[dict[str, Any], float]:
        endpoint = os.getenv("ALIYUN_OCR_ENDPOINT", self.default_endpoint)
        appcode = os.getenv("ALIYUN_OCR_APPCODE")
        if not appcode:
            raise RuntimeError(
                "阿里云 OCR 未配置。请设置环境变量 ALIYUN_OCR_APPCODE 后重启服务。"
            )

        image_payload, scale = cloud_ocr_image_payload(image_path)
        image_field = os.getenv("ALIYUN_OCR_IMAGE_FIELD", "image")
        request_format = os.getenv("ALIYUN_OCR_REQUEST_FORMAT", "json").lower()
        timeout = min(35.0, max(5.0, float(os.getenv("ALIYUN_OCR_TIMEOUT_SECONDS", "30"))))
        headers = {"Authorization": f"APPCODE {appcode}"}
        body = self._request_body(image_field, image_payload)

        if request_format == "form":
            data = urlencode(body).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        else:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=UTF-8"

        return post_json(endpoint, data, headers, timeout, "阿里云 OCR"), scale

    @classmethod
    def _request_body(cls, image_field: str, image_payload: str) -> dict[str, Any]:
        return {
            image_field: image_payload,
            "configure": aliyun_configure(cls.default_configure),
        }


class RapidOcrProvider:
    """Lightweight offline ONNX OCR provider (default Open-Core visual engine)."""

    name = "rapidocr"

    def __init__(self) -> None:
        self._engine: Any | None = None

    def _load(self) -> Any:
        if self._engine is None:
            try:
                from rapidocr_onnxruntime import RapidOCR
            except Exception as exc:  # pragma: no cover - optional dependency
                raise RuntimeError(
                    "RapidOCR is not installed. Install with: pip install rapidocr-onnxruntime"
                ) from exc
            self._engine = RapidOCR()
        return self._engine

    def recognize(self, image_path: Path, page: int, options: OcrOptions) -> list[TextBox]:
        engine = self._load()
        result, _ = engine(str(image_path))
        return normalize_rapidocr_result(result, page)

    def recognize_array(self, image_array: Any, page: int) -> list[TextBox]:
        """Fast in-memory numpy array OCR without disk I/O (used for <= 0.5s Mode 2 ROI)."""
        engine = self._load()
        result, _ = engine(image_array)
        return normalize_rapidocr_result(result, page)


def normalize_rapidocr_result(result: Any, page: int) -> list[TextBox]:
    boxes: list[TextBox] = []
    if not result:
        return boxes
    for item in result:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        poly = item[0]
        text = str(item[1] or "").strip()
        if not text:
            continue
        score = float(item[2]) if len(item) > 2 and item[2] is not None else None
        bbox = polygon_to_bbox(poly)
        if len(bbox) == 4:
            boxes.append(TextBox(page=page, text=text, confidence=score, bbox=bbox))
    return boxes


_PROVIDERS: dict[str, OcrProvider] = {
    RapidOcrProvider.name: RapidOcrProvider(),
    PaddleOcrProvider.name: PaddleOcrProvider(),
    BaiduOcrProvider.name: BaiduOcrProvider(),
    AliyunOcrProvider.name: AliyunOcrProvider(),
    MockOcrProvider.name: MockOcrProvider(),
}


def get_ocr_provider(name: str) -> OcrProvider:
    try:
        return _PROVIDERS[name]
    except KeyError as exc:
        supported = ", ".join(sorted(_PROVIDERS))
        raise ValueError(f"Unsupported OCR provider: {name}. Supported providers: {supported}") from exc


def normalize_paddle_result(result: Any, page: int) -> list[TextBox]:
    boxes: list[TextBox] = []

    if not result:
        return boxes

    if isinstance(result, list) and result and isinstance(result[0], dict):
        for page_result in result:
            texts = page_result.get("rec_texts", [])
            scores = page_result.get("rec_scores", [])
            polys = page_result.get("rec_polys") or page_result.get("dt_polys") or []
            for index, text in enumerate(texts):
                bbox = polygon_to_bbox(polys[index]) if index < len(polys) else []
                score = float(scores[index]) if index < len(scores) else None
                boxes.append(TextBox(page=page, text=str(text), confidence=score, bbox=bbox))
        return boxes

    page_results = result
    if isinstance(result, list) and result and isinstance(result[0], list):
        page_results = result[0] if result and result[0] and isinstance(result[0][0], (list, tuple)) else result

    for item in page_results or []:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        text_info = item[1]
        if not isinstance(text_info, (list, tuple)) or not text_info:
            continue
        text = str(text_info[0])
        score = float(text_info[1]) if len(text_info) > 1 and text_info[1] is not None else None
        boxes.append(TextBox(page=page, text=text, confidence=score, bbox=polygon_to_bbox(item[0])))
    return boxes


def normalize_baidu_result(result: dict[str, Any], page: int) -> list[TextBox]:
    boxes: list[TextBox] = []
    for item in result.get("words_result", []) or []:
        text = str(item.get("words") or "")
        location = item.get("location") or {}
        bbox = location_to_bbox(location)
        confidence = baidu_confidence(item)
        if text:
            boxes.append(TextBox(page=page, text=text, confidence=confidence, bbox=bbox))
    return boxes


def normalize_aliyun_result(result: dict[str, Any], page: int) -> list[TextBox]:
    return extract_aliyun_text_boxes(unwrap_aliyun_payload(result), page)


def aliyun_configure(default_configure: dict[str, Any]) -> dict[str, Any]:
    raw_configure = os.getenv("ALIYUN_OCR_CONFIGURE")
    if not raw_configure:
        return dict(default_configure)
    try:
        configured = json.loads(raw_configure)
    except json.JSONDecodeError as exc:
        raise RuntimeError("ALIYUN_OCR_CONFIGURE 必须是合法 JSON。") from exc
    if not isinstance(configured, dict):
        raise RuntimeError("ALIYUN_OCR_CONFIGURE 必须是 JSON object。")
    merged = dict(default_configure)
    merged.update(configured)
    return merged


def unwrap_aliyun_payload(payload: Any) -> Any:
    current = payload
    for _ in range(4):
        if isinstance(current, str):
            try:
                current = json.loads(current)
                continue
            except json.JSONDecodeError:
                return current
        if isinstance(current, dict):
            for key in ("data", "result", "Data", "Result"):
                nested = current.get(key)
                if isinstance(nested, (dict, list, str)):
                    current = nested
                    break
            else:
                return current
            continue
        return current
    return current


def extract_aliyun_text_boxes(payload: Any, page: int) -> list[TextBox]:
    if isinstance(payload, dict):
        for key in ("ret", "prism_wordsInfo", "words_result", "word_results", "items", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                return [box for item in value if (box := aliyun_item_to_text_box(item, page)) is not None]

    if isinstance(payload, list):
        return [box for item in payload if (box := aliyun_item_to_text_box(item, page)) is not None]

    return []


def aliyun_item_to_text_box(item: Any, page: int) -> TextBox | None:
    if not isinstance(item, dict):
        return None
    text = item.get("word") or item.get("words") or item.get("text") or item.get("content")
    if not text:
        return None
    bbox = aliyun_item_bbox(item)
    confidence = item_confidence(item)
    return TextBox(page=page, text=str(text), confidence=confidence, bbox=bbox)


def aliyun_item_bbox(item: dict[str, Any]) -> list[float]:
    for key in ("location", "bbox", "box", "rect"):
        value = item.get(key)
        bbox = generic_bbox(value)
        if bbox:
            return bbox
    return polygon_to_bbox(item.get("pos") or item.get("points") or item.get("polygon"))


def generic_bbox(value: Any) -> list[float]:
    if isinstance(value, dict):
        if {"left", "top", "width", "height"}.issubset(value):
            return location_to_bbox(value)
        try:
            x1 = float(value.get("x1", value.get("left")))
            y1 = float(value.get("y1", value.get("top")))
            x2 = float(value.get("x2", value.get("right")))
            y2 = float(value.get("y2", value.get("bottom")))
        except (TypeError, ValueError):
            return []
        return [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]
    if isinstance(value, (list, tuple)) and len(value) == 4 and all(isinstance(item, (int, float, str)) for item in value):
        try:
            x1, y1, x2, y2 = [float(item) for item in value]
        except (TypeError, ValueError):
            return []
        return [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]
    if isinstance(value, (list, tuple)):
        return polygon_to_bbox(value)
    return []


def location_to_bbox(location: dict[str, Any]) -> list[float]:
    try:
        left = float(location["left"])
        top = float(location["top"])
        width = float(location["width"])
        height = float(location["height"])
    except (KeyError, TypeError, ValueError):
        return []
    return [left, top, left + width, top + height]


def baidu_confidence(item: dict[str, Any]) -> float | None:
    probability = item.get("probability")
    if not isinstance(probability, dict):
        return None
    for key in ("average", "min", "variance"):
        value = probability.get(key)
        if value is None:
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return None


def item_confidence(item: dict[str, Any]) -> float | None:
    for key in ("confidence", "prob", "score"):
        value = item.get(key)
        if value is None:
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return baidu_confidence(item)


def should_fallback_to_aliyun(exc: RuntimeError) -> bool:
    if os.getenv("BAIDU_OCR_FALLBACK_PROVIDER", "") != "cloud_aliyun":
        return False
    if not os.getenv("ALIYUN_OCR_APPCODE"):
        return False
    message = str(exc)
    transient_markers = (
        "百度 OCR 请求失败:",
        "UNEXPECTED_EOF_WHILE_READING",
        "Connection reset",
        "timed out",
        "EOF occurred",
    )
    return any(marker in message for marker in transient_markers)


def curl_post_form(url: str, data: bytes, timeout: float, service_name: str) -> dict[str, Any]:
    try:
        result = subprocess.run(
            [
                "curl",
                "--silent",
                "--show-error",
                "--max-time",
                str(timeout),
                "--header",
                "Content-Type: application/x-www-form-urlencoded",
                "--user-agent",
                "drawing-ocr/0.1",
                "--data-binary",
                "@-",
                "--write-out",
                "\n%{http_code}",
                url,
            ],
            input=data,
            capture_output=True,
            timeout=timeout + 2,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{service_name} 请求失败: 请求超时") from exc

    body, separator, status_text = result.stdout.rpartition(b"\n")
    stderr = result.stderr.decode("utf-8", errors="replace").strip()
    if result.returncode != 0:
        raise RuntimeError(f"{service_name} 请求失败: {stderr or f'curl exit {result.returncode}'}")
    if not separator or not status_text.isdigit():
        raise RuntimeError(f"{service_name} 返回异常响应: {body[:200].decode('utf-8', errors='replace')}")
    status = int(status_text)
    if status >= 400:
        detail = body.decode("utf-8", errors="replace")
        raise RuntimeError(f"{service_name} 请求失败 HTTP {status}: {detail}")
    try:
        return json.loads(body)
    except json.JSONDecodeError as exc:
        detail = body[:200].decode("utf-8", errors="replace")
        raise RuntimeError(f"{service_name} 返回非 JSON 响应: {detail}") from exc


def cloud_ocr_image_payload(
    image_path: Path,
    max_edge: int = CLOUD_OCR_MAX_EDGE,
    max_form_bytes: int = CLOUD_OCR_MAX_FORM_BYTES,
) -> tuple[str, float]:
    original_payload = base64.b64encode(image_path.read_bytes()).decode("ascii")
    original_form_size = len(urlencode({"image": original_payload}).encode("utf-8"))
    with Image.open(image_path) as image:
        original_width, original_height = image.size
        longest_edge = max(original_width, original_height)
        if longest_edge <= max_edge and original_form_size <= max_form_bytes:
            return original_payload, 1.0

        scale = min(1.0, max_edge / max(1, longest_edge))
        rgb = image_to_rgb(image)
        quality = 90
        while True:
            resized = resize_for_scale(rgb, scale)
            buffer = BytesIO()
            resized.save(buffer, format="JPEG", quality=quality, optimize=True)
            payload = base64.b64encode(buffer.getvalue()).decode("ascii")
            form_size = len(urlencode({"image": payload}).encode("utf-8"))
            if form_size <= max_form_bytes:
                return payload, scale
            if quality > 65:
                quality -= 10
            else:
                scale *= 0.85
            if scale <= 0.1:
                raise RuntimeError("云 OCR 输入图片压缩后仍超过大小限制，请裁剪图纸后重试。")


def image_to_rgb(image: Image.Image) -> Image.Image:
    if image.mode in {"RGBA", "LA"}:
        background = Image.new("RGB", image.size, "white")
        alpha = image.getchannel("A")
        background.paste(image.convert("RGB"), mask=alpha)
        return background
    return image.convert("RGB")


def resize_for_scale(image: Image.Image, scale: float) -> Image.Image:
    if scale >= 0.999:
        return image
    width = max(1, int(round(image.width * scale)))
    height = max(1, int(round(image.height * scale)))
    return image.resize((width, height), Image.Resampling.LANCZOS)


def rescale_text_boxes(items: list[TextBox], scale: float) -> list[TextBox]:
    if scale >= 0.999:
        return items
    for item in items:
        if item.bbox:
            item.bbox = [value / scale for value in item.bbox]
    return items


def post_json(url: str, data: bytes, headers: dict[str, str], timeout: float, provider_label: str) -> dict[str, Any]:
    request = Request(url, data=data, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{provider_label} 请求失败 HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"{provider_label} 请求失败: {exc.reason}") from exc

    try:
        result = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{provider_label} 返回非 JSON 响应: {body[:200]}") from exc

    if result.get("error_code") or result.get("error") or result.get("Code") not in (None, "OK", "Success"):
        raise RuntimeError(f"{provider_label} 返回错误: {result}")
    return result


def polygon_to_bbox(poly: Any) -> list[float]:
    if poly is None:
        return []
    points = poly.tolist() if hasattr(poly, "tolist") else poly
    try:
        xs = [float(point["x"] if isinstance(point, dict) else point[0]) for point in points]
        ys = [float(point["y"] if isinstance(point, dict) else point[1]) for point in points]
    except (TypeError, ValueError, IndexError, KeyError):
        return []
    return [min(xs), min(ys), max(xs), max(ys)]
