import re
import shutil
from pathlib import Path
from uuid import UUID

from app.core.config import settings


def sanitize_filename(filename: str) -> str:
    name = Path(filename).name
    name = re.sub(r"[^\w.\-]", "_", name)
    return name or "file"


class LocalFilesystemStorage:
    def __init__(self, root: str | None = None) -> None:
        self.root = Path(root or settings.storage_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _document_dir(self, user_id: UUID, project_id: UUID, document_id: UUID) -> Path:
        return self.root / "users" / str(user_id) / "projects" / str(project_id) / "documents" / str(document_id)

    def save(
        self,
        user_id: UUID,
        project_id: UUID,
        document_id: UUID,
        filename: str,
        content: bytes,
    ) -> str:
        safe_name = sanitize_filename(filename)
        doc_dir = self._document_dir(user_id, project_id, document_id)
        doc_dir.mkdir(parents=True, exist_ok=True)
        file_path = doc_dir / safe_name
        file_path.write_bytes(content)
        return str(file_path.relative_to(self.root))

    def read(self, storage_path: str) -> bytes:
        file_path = self.root / storage_path
        if not file_path.is_file():
            raise FileNotFoundError(f"File not found: {storage_path}")
        return file_path.read_bytes()

    def delete(self, storage_path: str) -> None:
        file_path = self.root / storage_path
        if file_path.is_file():
            file_path.unlink()
        doc_dir = file_path.parent
        if doc_dir.exists() and doc_dir.is_dir() and not any(doc_dir.iterdir()):
            doc_dir.rmdir()

    def delete_project_files(self, user_id: UUID, project_id: UUID) -> None:
        project_dir = self.root / "users" / str(user_id) / "projects" / str(project_id)
        if project_dir.exists():
            shutil.rmtree(project_dir, ignore_errors=True)


storage = LocalFilesystemStorage()
