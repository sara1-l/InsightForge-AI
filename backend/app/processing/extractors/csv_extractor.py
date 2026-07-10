import io

import pandas as pd

from app.processing.types import ExtractionResult, TableExtractionResult


class CSVExtractor:
    def extract(self, content: bytes) -> ExtractionResult:
        try:
            dataframe = pd.read_csv(io.BytesIO(content))
        except Exception as exc:
            raise ValueError(f"Unable to read CSV: {exc}") from exc

        if dataframe.empty:
            raise ValueError("CSV contains no rows")

        text = dataframe.to_csv(index=False)
        return ExtractionResult(
            text=text.strip(),
            page_count=None,
            extraction_method="text",
            metadata={"row_count": int(len(dataframe)), "column_count": int(len(dataframe.columns))},
        )

    def extract_tables(self, content: bytes) -> TableExtractionResult:
        try:
            dataframe = pd.read_csv(io.BytesIO(content))
        except Exception as exc:
            raise ValueError(f"Unable to read CSV tables: {exc}") from exc

        if dataframe.empty:
            return TableExtractionResult(tables=[])

        table = {
            "name": "Sheet1",
            "headers": [str(col) for col in dataframe.columns.tolist()],
            "rows": [
                ["" if pd.isna(value) else str(value) for value in row]
                for row in dataframe.values.tolist()
            ],
            "row_count": int(len(dataframe)),
            "column_count": int(len(dataframe.columns)),
        }
        return TableExtractionResult(tables=[table])
