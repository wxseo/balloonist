import asyncio
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import HTTPException, UploadFile

from app import main
from app.auth import CurrentUser
from app.main import process_upload, save_upload_file


class FakeUpload:
    def __init__(self, chunks: list[bytes]) -> None:
        self.chunks = list(chunks)

    async def read(self, _: int) -> bytes:
        if not self.chunks:
            return b""
        return self.chunks.pop(0)


def test_save_upload_file_allows_file_at_limit(tmp_path: Path) -> None:
    upload_path = tmp_path / "drawing.png"

    written = asyncio.run(save_upload_file(FakeUpload([b"abc", b"de"]), upload_path, max_bytes=5))

    assert written == 5
    assert upload_path.read_bytes() == b"abcde"


def test_save_upload_file_rejects_and_removes_partial_file(tmp_path: Path) -> None:
    upload_path = tmp_path / "drawing.png"

    with pytest.raises(HTTPException) as exc:
        asyncio.run(save_upload_file(FakeUpload([b"abc", b"def"]), upload_path, max_bytes=5))

    assert exc.value.status_code == 413
    assert "文件过大" in exc.value.detail
    assert not upload_path.exists()


def test_process_upload_rejects_unsupported_file_with_action_hint(monkeypatch) -> None:
    upload = UploadFile(file=BytesIO(b"not a drawing"), filename="drawing.txt")
    user = CurrentUser(user_id="user123", openid="openid123")

    with pytest.raises(HTTPException) as exc:
        asyncio.run(process_upload(user=user, file=upload))

    assert exc.value.status_code == 400
    assert "不支持的文件格式" in exc.value.detail
    assert "请上传 DXF、DWG、STEP/QIF、PDF、PNG、JPG、TIFF、BMP 或 WebP" in exc.value.detail
