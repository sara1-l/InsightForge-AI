# InsightForge AI — Phase 2 Document Intelligence

## Objective

Upload any document → extract knowledge reliably.

Supported formats: **PDF, DOCX, TXT, CSV** including text PDFs and scanned/image PDFs via OCR fallback.

---

## 1. Architecture Updates

```mermaid
flowchart LR
  Upload[Upload API] --> Pending[status: pending]
  Pending --> BG[Background Task]
  BG --> Processing[status: processing]
  Processing --> Extract[Text Extraction]
  Extract --> OCR{Text below threshold?}
  OCR -->|Yes| EasyOCR[EasyOCR Fallback]
  OCR -->|No| Tables[Table Extraction]
  EasyOCR --> Tables
  Tables --> Store[Store text tables metadata logs]
  Store --> Completed[status: completed]
  Extract -->|Error| Failed[status: failed]
  OCR -->|Error| Failed
  Tables -->|Error| Failed
```

### Design decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Processing trigger | FastAPI `BackgroundTasks` | No extra infra for Phase 2; upload returns immediately |
| Status model | `pending → processing → completed \| failed` | Aligns with spec; never marks completed on failure |
| Text storage | PostgreSQL `TEXT` column on `documents` | Simple querying for detail page; embeddings deferred to Phase 3 |
| Tables storage | JSONB `tables_data` on `documents` | Flexible schema for PDF/CSV table shapes |
| Metadata | JSONB `metadata` on `documents` | Reuses Phase 1 field for extraction metadata |
| Processing logs | Dedicated `document_processing_logs` table | Debuggable audit trail per document |
| OCR engine | EasyOCR (lazy-loaded singleton) | Strong accuracy on scanned docs; PyMuPDF renders pages (no Poppler) |
| OCR trigger | Configurable char threshold (`OCR_TEXT_THRESHOLD=50`) | Detects scanned PDFs after PyMuPDF text pass |
| PDF tables | pdfplumber | Best-effort table extraction per page |
| CSV tables | pandas → structured JSON | Rows/columns preserved for UI rendering |

---

## 2. Database Changes

**Migration:** `002_document_intelligence`

### `documents` (updated)
- Renamed status values: `uploaded` → `pending`, `ready` → `completed`
- Added `extracted_text TEXT`
- Added `tables_data JSONB` (default `[]`)
- Added `error_message TEXT`

### `document_processing_logs` (new)
- `id`, `document_id`, `event_type`, `message`, `details`, `created_at`

### Event types
`upload_started`, `extraction_started`, `extraction_completed`, `ocr_triggered`, `ocr_completed`, `table_extraction_completed`, `processing_completed`, `processing_failed`

---

## 3. Backend Implementation

### Processing pipeline (`app/processing/`)
- `pipeline.py` — orchestrator
- `extractors/pdf_extractor.py` — PyMuPDF
- `extractors/docx_extractor.py` — python-docx
- `extractors/txt_extractor.py` — multi-encoding decode
- `extractors/csv_extractor.py` — pandas text + tables
- `ocr/easyocr_engine.py` — OCR fallback
- `tables/pdf_tables.py` — pdfplumber

### API endpoints (nested under projects)
| Method | Path |
|--------|------|
| GET | `/api/v1/projects/{project_id}/documents/{document_id}` |
| GET | `/api/v1/projects/{project_id}/documents/{document_id}/text` |
| GET | `/api/v1/projects/{project_id}/documents/{document_id}/tables` |
| GET | `/api/v1/projects/{project_id}/documents/{document_id}/metadata` |
| GET | `/api/v1/projects/{project_id}/documents/{document_id}/processing-status` |
| GET | `/api/v1/projects/{project_id}/documents/{document_id}/logs` |

---

## 4. Frontend Implementation

- **Route:** `/projects/:projectId/documents/:documentId`
- **Document Detail Page** with tabs: Overview, Text, Tables, Metadata
- **Overview** includes processing logs and status summary
- **Status badges** on project document list
- **Auto-polling** while status is `pending` or `processing`
- **CSV upload** support in upload component

---

## 5. OCR Implementation Details

1. PyMuPDF extracts text from PDF
2. If `len(text.strip()) < OCR_TEXT_THRESHOLD`:
   - Log `ocr_triggered`
   - Render each page to image via PyMuPDF pixmap (2x scale)
   - Run EasyOCR per page
   - Aggregate text + average confidence score
   - Log `ocr_completed`
3. Metadata records `extraction_method: "text" | "ocr"` and `ocr_confidence` when applicable

**Config:**
```
OCR_TEXT_THRESHOLD=50
OCR_ENABLED=true
OCR_LANGUAGES=en
```

---

## 6. Testing Report

### Automated tests (`backend/tests/test_processing.py`)
| Test | Coverage |
|------|----------|
| `test_txt_processing` | TXT extraction + metadata |
| `test_csv_processing` | CSV text + structured tables |
| `test_docx_processing` | DOCX paragraph extraction |
| `test_pdf_text_processing` | Native PDF text extraction |
| `test_scanned_pdf_triggers_ocr` | OCR fallback (mocked) |
| `test_processing_logs_and_endpoints` | Logs + status/text APIs |
| `test_failed_processing_marks_failed` | Corrupted PDF → failed status |

**Note:** Run `docker compose up -d`, `alembic upgrade head`, then `pytest -v` with PostgreSQL running.

First EasyOCR run downloads models (~100MB+) — allow time on initial OCR.

---

## 7. Known Limitations

- **BackgroundTasks** runs in-process; long OCR jobs block a worker thread (Celery/ARQ recommended for production scale)
- **EasyOCR** is CPU-heavy and slow on large scanned PDFs
- **Encrypted PDFs** are rejected with a clear error
- **PDF table extraction** is best-effort; complex layouts may miss tables
- **DOCX** extracts paragraph text only (not headers/footers/tables embedded as objects)
- **No re-process endpoint** yet — re-upload to reprocess
- **OCR languages** default to English only (`OCR_LANGUAGES=en`)

---

## 8. Verification Checklist

- [ ] `docker compose up -d` and `alembic upgrade head`
- [ ] Upload text PDF → status becomes `completed`, text visible
- [ ] Upload scanned PDF → OCR triggered, text extracted
- [ ] Upload DOCX → text extracted
- [ ] Upload TXT → text extracted
- [ ] Upload CSV → text + tables extracted
- [ ] Document detail page shows Overview/Text/Tables/Metadata tabs
- [ ] Processing logs visible on Overview tab
- [ ] Failed upload (corrupted PDF) shows `failed` status + error message
- [ ] `pytest -v` passes all tests

---

## Out of Scope (Phase 3+)

Embeddings, vector search, pgvector queries, RAG, chat, Gemini API, summaries, research gap analysis, recommendations.
