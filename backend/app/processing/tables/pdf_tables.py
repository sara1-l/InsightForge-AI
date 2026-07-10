import io

import pdfplumber

from app.processing.types import TableExtractionResult


class PDFTableExtractor:
    def extract(self, content: bytes) -> TableExtractionResult:
        tables: list[dict] = []
        try:
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for page_index, page in enumerate(pdf.pages, start=1):
                    for table_index, table in enumerate(page.extract_tables() or [], start=1):
                        rows = [["" if cell is None else str(cell) for cell in row] for row in table]
                        if not rows:
                            continue
                        headers = rows[0]
                        data_rows = rows[1:] if len(rows) > 1 else []
                        tables.append(
                            {
                                "name": f"Page {page_index} Table {table_index}",
                                "headers": headers,
                                "rows": data_rows,
                                "page": page_index,
                                "row_count": len(data_rows),
                                "column_count": len(headers),
                            }
                        )
        except Exception:
            return TableExtractionResult(tables=[])

        return TableExtractionResult(tables=tables)
