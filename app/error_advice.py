from __future__ import annotations


def user_facing_error(error: Exception | str, context: str = "process") -> str:
    message = str(error).strip() or "处理失败。"
    if has_action_hint(message):
        return message
    suggestion = error_suggestion(message, context)
    if not suggestion:
        return message
    return f"{message}\n建议：{suggestion}"


def has_action_hint(message: str) -> bool:
    return any(marker in message for marker in ("建议", "请上传", "请降低", "请缩小", "请切换", "重试", "降低倍率", "裁剪"))


def error_suggestion(message: str, context: str) -> str:
    normalized = message.lower()
    if any(marker in message for marker in ("图纸像素过大", "超过大小限制", "像素过大")):
        return "降低 PDF 渲染 DPI、裁剪图纸区域，或拆分成单页/局部后重新上传。"
    if any(marker in message for marker in ("OCR 超过", "局部 OCR 超过")) or "timeout" in normalized or "timed out" in normalized:
        if context == "region":
            return "缩小框选区域，避开尺寸线和表格线；仍失败时直接手工录入该尺寸。"
        return "使用 1x 快速模式，关闭增强/锐化；仍失败时先用手工标注处理关键尺寸。"
    if any(marker in message for marker in ("未配置", "access_token", "invalid token", "api key", "secret")):
        return "检查 OCR 服务的 API Key、Secret、Endpoint 配置，修正后重启服务再试。"
    if any(marker in normalized for marker in ("quota", "qps", "rate limit", "permission", "unauthorized", "forbidden", "401", "403", "429")) \
            or any(marker in message for marker in ("额度", "限流", "无权限", "未授权", "余额不足", "QPS")):
        return "检查云 OCR 服务是否开通、额度/QPS 是否足够；紧急试用可先切换到本地 PaddleOCR。"
    if any(marker in message for marker in ("请求失败", "connection reset", "handshake", "urlerror", "网络")):
        return "检查网络和云 OCR 服务状态；可切换到本地 PaddleOCR 或稍后重试。"
    if any(marker in message for marker in ("ocr 子进程未返回", "ocr 识别失败", "识别失败")):
        return "降低倍率，关闭高成本预处理；若只漏少量尺寸，使用手工标注补齐。"
    if "unsupported file type" in normalized:
        return "请上传 PDF、PNG、JPG、TIFF、BMP 或 WebP 格式。"
    if context == "region":
        return "缩小框选区域或改用手工录入，提交后仍会生成一致样式的气泡。"
    return ""
