import io
from typing import Any

import pandas as pd

from app.processing.types import ExtractionResult, TableExtractionResult

# Engine selection: openpyxl for .xlsx, xlrd for legacy .xls
_XLSX_ENGINE = "openpyxl"
_XLS_ENGINE = "xlrd"


class ExcelExtractor:
    """Extract text and structured tables from Excel workbooks (.xlsx / .xls)."""

    def extract(self, content: bytes, filename: str = "workbook.xlsx") -> ExtractionResult:
        sheets = self._read_sheets(content, filename)
        if not sheets:
            raise ValueError("Excel workbook contains no readable sheets")

        text_parts: list[str] = []
        sheet_summaries: list[dict[str, Any]] = []
        total_rows = 0
        total_columns = 0

        for sheet_name, dataframe in sheets:
            if dataframe.empty and len(dataframe.columns) == 0:
                continue

            section = f"## Sheet: {sheet_name}\n{dataframe.to_csv(index=False).strip()}"
            text_parts.append(section)

            row_count = int(len(dataframe))
            column_count = int(len(dataframe.columns))
            total_rows += row_count
            total_columns = max(total_columns, column_count)
            sheet_summaries.append(
                {
                    "name": sheet_name,
                    "row_count": row_count,
                    "column_count": column_count,
                }
            )

        if not text_parts:
            raise ValueError("Excel workbook contains no data rows")

        return ExtractionResult(
            text="\n\n".join(text_parts).strip(),
            page_count=len(sheet_summaries),
            extraction_method="text",
            metadata={
                "sheet_count": len(sheet_summaries),
                "sheet_names": [item["name"] for item in sheet_summaries],
                "sheets": sheet_summaries,
                "row_count": total_rows,
                "column_count": total_columns,
            },
        )

    def extract_tables(self, content: bytes, filename: str = "workbook.xlsx") -> TableExtractionResult:
        sheets = self._read_sheets(content, filename)
        tables: list[dict[str, Any]] = []

        for sheet_name, dataframe in sheets:
            if dataframe.empty and len(dataframe.columns) == 0:
                continue

            tables.append(
                {
                    "name": sheet_name,
                    "headers": [str(col) for col in dataframe.columns.tolist()],
                    "rows": [
                        ["" if pd.isna(value) else str(value) for value in row]
                        for row in dataframe.values.tolist()
                    ],
                    "row_count": int(len(dataframe)),
                    "column_count": int(len(dataframe.columns)),
                }
            )

        return TableExtractionResult(tables=tables)

    def _read_sheets(self, content: bytes, filename: str) -> list[tuple[str, pd.DataFrame]]:
        engine = self._resolve_engine(filename)
        try:
            workbook = pd.read_excel(
                io.BytesIO(content),
                sheet_name=None,
                engine=engine,
                dtype=object,
            )
        except ImportError as exc:
            missing = "openpyxl" if engine == _XLSX_ENGINE else "xlrd"
            raise ValueError(
                f"Excel support requires the '{missing}' package to be installed"
            ) from exc
        except Exception as exc:
            raise ValueError(f"Unable to read Excel workbook: {exc}") from exc

        if not isinstance(workbook, dict):
            workbook = {"Sheet1": workbook}

        return [(str(name), df) for name, df in workbook.items()]

    @staticmethod
    def _resolve_engine(filename: str) -> str:
        lower = filename.lower()
        if lower.endswith(".xls") and not lower.endswith(".xlsx"):
            return _XLS_ENGINE
        return _XLSX_ENGINE
