from pathlib import Path
from typing import Protocol
from uuid import UUID


class StorageBackend(Protocol):
    def save(
        self,
        user_id: UUID,
        project_id: UUID,
        document_id: UUID,
        filename: str,
        content: bytes,
    ) -> str: ...

    def read(self, storage_path: str) -> bytes: ...

    def delete(self, storage_path: str) -> None: ...

    def delete_project_files(self, user_id: UUID, project_id: UUID) -> None: ...
