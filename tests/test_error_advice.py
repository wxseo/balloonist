from app.error_advice import user_facing_error


def test_user_facing_error_adds_pixel_action_hint() -> None:
    message = user_facing_error("图纸像素过大：10000×8000，超过 50,000,000 像素。")

    assert "建议：" in message
    assert "裁剪图纸区域" in message


def test_user_facing_error_adds_region_timeout_hint() -> None:
    message = user_facing_error("OCR request timed out", context="region")

    assert "建议：" in message
    assert "缩小框选区域" in message
    assert "手工录入" in message


def test_user_facing_error_adds_cloud_connection_hint() -> None:
    message = user_facing_error("百度 OCR 请求失败: Connection reset by peer")

    assert "建议：" in message
    assert "切换到本地 PaddleOCR" in message


def test_user_facing_error_adds_cloud_quota_hint() -> None:
    message = user_facing_error("阿里云 OCR 返回错误: rate limit exceeded")

    assert "建议：" in message
    assert "额度/QPS" in message
    assert "本地 PaddleOCR" in message


def test_user_facing_error_does_not_duplicate_existing_hint() -> None:
    raw = "OCR 超过 90 秒未完成。建议切换快速模式。"

    assert user_facing_error(raw) == raw
