"""Align showroom paths with data_v4 without replacing the team's backend files."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "data_v4" / "operational" / "dealer_locations.json"


def update_paths():
    if not DATASET.is_file():
        raise RuntimeError("Thiếu data_v4/operational/dealer_locations.json; chép đủ gói Maps trước.")
    edits = {}
    for relative in ("src/api/endpoints/catalog.py", "src/tools/store_locator.py", "src/db/seed.py"):
        path = ROOT / relative
        if not path.is_file():
            if relative == "src/db/seed.py":
                continue
            raise RuntimeError(f"Không tìm thấy {relative}. Chạy script tại gốc P-148.")
        original = path.read_text(encoding="utf-8")
        updated = original.replace("data/operational/dealer_locations.json", "data_v4/operational/dealer_locations.json")
        updated = re.sub(
            r'([\'"])data\1(\s*/\s*[\'"]operational[\'"]\s*/\s*[\'"]dealer_locations\.json[\'"])',
            r'"data_v4"\2',
            updated,
        )
        if relative == "src/tools/store_locator.py":
            updated = re.sub(r"parents\[3\](\s*/\s*[\'\"]data_v4[\'\"])", r"parents[2]\1", updated)
        if "data_v4/operational/dealer_locations.json" not in updated and not re.search(
            r'[\'"]data_v4[\'"]\s*/\s*[\'"]operational[\'"]\s*/\s*[\'"]dealer_locations\.json[\'"]', updated
        ):
            raise RuntimeError(f"Chưa nhận diện đường dẫn cửa hàng trong {relative}; chưa ghi file nào.")
        if updated != original:
            edits[path] = (original, updated)

    compose = ROOT / "docker-compose.yml"
    original = compose.read_text(encoding="utf-8")
    updated = original
    if "./data_v4:/app/data_v4" not in original:
        updated, count = re.subn(
            r'(?m)^([ \t]*-[ \t]*)[\'"]?\./data:/app/data(?::(?:ro|rw))?[\'"]?[ \t]*$',
            r"\1./data_v4:/app/data_v4:ro",
            original,
        )
        if count != 1:
            raise RuntimeError("Chưa nhận diện volume data trong docker-compose.yml; chưa ghi file nào.")
    if updated != original:
        edits[compose] = (original, updated)

    # Validate all paths before writing. Keep one backup for each modified file.
    for path, (original, updated) in edits.items():
        backup = path.with_name(path.name + ".before-maps-data-v4.bak")
        if not backup.exists():
            backup.write_text(original, encoding="utf-8")
        path.write_text(updated, encoding="utf-8")
        print("Đã cập nhật:", path.relative_to(ROOT))
    if not edits:
        print("Các đường dẫn Maps đã dùng data_v4.")
    print("Xong. Cài dependency frontend rồi chạy lại run.ps1 để rebuild backend.")


if __name__ == "__main__":
    update_paths()
