import io

import fitz
from docx import Document as DocxDocument
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentStatus
from app.processing.pipeline import run_document_processing
from app.processing.types import ExtractionResult


def _create_project(client: TestClient, auth_headers: dict[str, str]) -> str:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Processing Project"},
    )
    return response.json()["id"]


def _upload(client: TestClient, auth_headers: dict[str, str], project_id: str, files, data=None):
    return client.post(
        f"/api/v1/projects/{project_id}/documents",
        headers=auth_headers,
        files=files,
        data=data or {},
    )


def _process_uploaded_document(db: Session, project_id: str) -> Document:
    document = db.scalar(select(Document).where(Document.project_id == project_id))
    assert document is not None
    run_document_processing(document.id)
    db.expire_all()
    refreshed = db.get(Document, document.id)
    assert refreshed is not None
    return refreshed


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    content = doc.tobytes()
    doc.close()
    return content


def _make_docx(text: str) -> bytes:
    document = DocxDocument()
    document.add_paragraph(text)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_txt_processing(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {"file": ("notes.txt", io.BytesIO(b"Hello InsightForge TXT"), "text/plain")},
    )
    assert upload.status_code == 201
    assert upload.json()["status"] == "pending"

    document = _process_uploaded_document(db, project_id)
    assert document.status == DocumentStatus.completed
    assert "Hello InsightForge TXT" in (document.extracted_text or "")
    assert document.metadata_["document_type"] == "txt"
    assert document.metadata_["extraction_method"] == "text"


def test_csv_processing(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    csv_content = b"name,score\nAlice,95\nBob,88\n"
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {"file": ("data.csv", io.BytesIO(csv_content), "text/csv")},
    )
    assert upload.status_code == 201

    document = _process_uploaded_document(db, project_id)
    assert document.status == DocumentStatus.completed
    assert "Alice" in (document.extracted_text or "")
    assert len(document.tables_data) == 1
    assert document.tables_data[0]["headers"] == ["name", "score"]


def _make_xlsx(sheets: dict[str, list[list[object]]]) -> bytes:
    from openpyxl import Workbook

    workbook = Workbook()
    # Remove the default sheet so we only keep requested sheets
    default = workbook.active
    workbook.remove(default)

    for sheet_name, rows in sheets.items():
        worksheet = workbook.create_sheet(title=sheet_name)
        for row in rows:
            worksheet.append(row)

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_xlsx_processing_multi_sheet(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    xlsx_bytes = _make_xlsx(
        {
            "Sales": [
                ["product", "revenue"],
                ["Widget", 1200],
                ["Gadget", 800],
            ],
            "Inventory": [
                ["sku", "qty"],
                ["W-1", 40],
                ["G-2", 15],
            ],
        }
    )
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {
            "file": (
                "workbook.xlsx",
                io.BytesIO(xlsx_bytes),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert upload.status_code == 201

    document = _process_uploaded_document(db, project_id)
    assert document.status == DocumentStatus.completed, document.error_message
    assert document.metadata_["document_type"] == "excel"
    assert document.metadata_["sheet_count"] == 2
    assert document.metadata_["sheet_names"] == ["Sales", "Inventory"]
    assert document.metadata_["row_count"] == 4
    assert "## Sheet: Sales" in (document.extracted_text or "")
    assert "Widget" in (document.extracted_text or "")
    assert "G-2" in (document.extracted_text or "")
    assert len(document.tables_data) == 2
    assert document.tables_data[0]["name"] == "Sales"
    assert document.tables_data[0]["headers"] == ["product", "revenue"]
    assert document.tables_data[0]["row_count"] == 2
    assert document.tables_data[0]["column_count"] == 2
    assert document.tables_data[1]["name"] == "Inventory"
    assert document.tables_data[1]["headers"] == ["sku", "qty"]


def test_xlsx_upload_accepted(client, auth_headers):
    project_id = _create_project(client, auth_headers)
    xlsx_bytes = _make_xlsx({"Sheet1": [["a", "b"], [1, 2]]})
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {
            "file": (
                "simple.xlsx",
                io.BytesIO(xlsx_bytes),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert upload.status_code == 201
    body = upload.json()
    assert body["original_filename"] == "simple.xlsx"
    assert body["status"] == "pending"


def test_excel_extractor_unit():
    from app.processing.extractors.excel_extractor import ExcelExtractor

    content = _make_xlsx(
        {
            "Alpha": [["col"], ["value"]],
            "Beta": [["x", "y"], [1, 2], [3, 4]],
        }
    )
    extractor = ExcelExtractor()
    extraction = extractor.extract(content, "multi.xlsx")
    assert extraction.metadata["sheet_count"] == 2
    assert "Alpha" in extraction.metadata["sheet_names"]
    assert "## Sheet: Beta" in extraction.text

    tables = extractor.extract_tables(content, "multi.xlsx")
    assert len(tables.tables) == 2
    assert tables.tables[1]["row_count"] == 2
    assert tables.tables[1]["column_count"] == 2


def test_docx_processing(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {
            "file": (
                "report.docx",
                io.BytesIO(_make_docx("InsightForge DOCX content")),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload.status_code == 201

    document = _process_uploaded_document(db, project_id)
    assert document.status == DocumentStatus.completed
    assert "InsightForge DOCX content" in (document.extracted_text or "")


def test_pdf_text_processing(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {"file": ("paper.pdf", io.BytesIO(_make_pdf("InsightForge PDF text extraction with enough content to exceed the OCR threshold.")), "application/pdf")},
    )
    assert upload.status_code == 201

    document = _process_uploaded_document(db, project_id)
    assert document.status == DocumentStatus.completed
    assert "InsightForge PDF text extraction" in (document.extracted_text or "")
    assert document.metadata_["extraction_method"] == "text"


def test_scanned_pdf_triggers_ocr(client, auth_headers, db, monkeypatch):
    project_id = _create_project(client, auth_headers)
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {"file": ("scan.pdf", io.BytesIO(_make_pdf("")), "application/pdf")},
    )
    assert upload.status_code == 201

    def fake_ocr(_self, content: bytes) -> ExtractionResult:
        return ExtractionResult(
            text="OCR extracted scanned content",
            page_count=1,
            extraction_method="ocr",
            ocr_confidence=0.91,
        )

    monkeypatch.setattr(
        "app.processing.pipeline.OCREngine.extract_from_pdf",
        fake_ocr,
    )

    document = _process_uploaded_document(db, project_id)
    assert document.status == DocumentStatus.completed
    assert document.metadata_["extraction_method"] == "ocr"
    assert document.metadata_["ocr_confidence"] == 0.91
    assert "OCR extracted scanned content" in (document.extracted_text or "")


def test_processing_logs_and_endpoints(client, auth_headers, db):
    project_id = _create_project(client, auth_headers)
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {"file": ("log-test.txt", io.BytesIO(b"Log test content"), "text/plain")},
    )
    document_id = upload.json()["id"]
    run_document_processing(document_id)

    status_response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document_id}/processing-status",
        headers=auth_headers,
    )
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "completed"
    assert status_response.json()["is_complete"] is True

    text_response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document_id}/text",
        headers=auth_headers,
    )
    assert text_response.status_code == 200
    assert "Log test content" in text_response.json()["text"]

    logs_response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document_id}/logs",
        headers=auth_headers,
    )
    assert logs_response.status_code == 200
    events = [item["event_type"] for item in logs_response.json()["items"]]
    assert "extraction_started" in events
    assert "processing_completed" in events


def test_failed_processing_marks_failed(client, auth_headers, db, monkeypatch):
    project_id = _create_project(client, auth_headers)
    upload = _upload(
        client,
        auth_headers,
        project_id,
        {"file": ("bad.pdf", io.BytesIO(b"not-a-pdf"), "application/pdf")},
    )
    document_id = upload.json()["id"]

    document = _process_uploaded_document(db, project_id)
    assert document.status == DocumentStatus.failed
    assert document.error_message
    assert document.extracted_text is None

    status_response = client.get(
        f"/api/v1/projects/{project_id}/documents/{document_id}/processing-status",
        headers=auth_headers,
    )
    assert status_response.json()["status"] == "failed"
