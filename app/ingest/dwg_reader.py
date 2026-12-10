"""Phase 3.1: Native .dwg reader via pluggable converter bridge (LibreDWG dwg2dxf / ODA File Converter)."""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from app.ingest.dxf_reader import DxfParseResult, read_dxf_drawing


def find_dwg_converter() -> tuple[str, str] | None:
    """Locate an installed DWG -> DXF converter on the host."""
    dwg2dxf = shutil.which("dwg2dxf")
    if dwg2dxf:
        return ("libredwg", dwg2dxf)
    oda = shutil.which("ODAFileConverter")
    if oda:
        return ("oda", oda)
    return None


def convert_dwg_to_dxf(dwg_path: Path, target_dxf_path: Path) -> tuple[Path, str]:
    """Convert .dwg into .dxf using LibreDWG or ODA File Converter."""
    converter = find_dwg_converter()
    if converter is None:
        try:
            from ezdxf.addons import odafc  # type: ignore[import-untyped]
            if odafc.is_installed():
                odafc.convert(str(dwg_path), str(target_dxf_path), version="R2010", replace=True)
                return target_dxf_path, "ezdxf_odafc"
        except Exception:
            pass
        raise RuntimeError(
            "未检测到本机 DWG 转换器（LibreDWG `dwg2dxf` 或 `ODAFileConverter`）。"
            "请安装 LibreDWG（macOS: `brew install libredwg` / Linux: `apt install libredwg-tools`）"
            "或在 CAD 中另存为 `.dxf` 后上传。"
        )

    kind, binary = converter
    target_dxf_path.parent.mkdir(parents=True, exist_ok=True)
    if kind == "libredwg":
        proc = subprocess.run(
            [binary, "-o", str(target_dxf_path), str(dwg_path)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if proc.returncode != 0 or not target_dxf_path.is_file():
            raise RuntimeError(f"LibreDWG dwg2dxf 转换失败：{proc.stderr.strip() or proc.stdout.strip()}")
        return target_dxf_path, "libredwg"

    # ODA File Converter expects input_dir output_dir version type recurse audit
    with TemporaryDirectory(prefix="oda-dwg-") as in_dir, TemporaryDirectory(prefix="oda-dxf-") as out_dir:
        in_copy = Path(in_dir) / dwg_path.name
        shutil.copy2(dwg_path, in_copy)
        proc = subprocess.run(
            [binary, in_dir, out_dir, "ACAD2010", "DXF", "0", "0"],
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
        converted = Path(out_dir) / f"{dwg_path.stem}.dxf"
        if proc.returncode != 0 or not converted.is_file():
            raise RuntimeError(f"ODAFileConverter 转换失败：{proc.stderr.strip() or proc.stdout.strip()}")
        shutil.copy2(converted, target_dxf_path)
        return target_dxf_path, "oda"


def read_dwg_drawing(path: Path, job_id: str) -> DxfParseResult:
    """Convert .dwg to .dxf in a temporary workspace and read via Channel A DXF reader."""
    with TemporaryDirectory(prefix="drawing-dwg-") as tmp_dir:
        dxf_path = Path(tmp_dir) / f"{path.stem}.dxf"
        converted_path, backend = convert_dwg_to_dxf(path, dxf_path)
        result = read_dxf_drawing(converted_path, job_id)
        result.diagnostics["dwg_converter"] = backend
        result.diagnostics["source_format"] = "dwg"
        for idx, route in list(result.entity_routes.items()):
            result.entity_routes[idx] = route.replace("native_dxf", "native_dwg")
        return result
