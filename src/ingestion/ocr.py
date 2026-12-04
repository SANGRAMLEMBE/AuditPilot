import io
from pathlib import Path
import pandas as pd


def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return _from_pdf(file_bytes)
    if ext in (".xlsx", ".xls"):
        return _from_excel(file_bytes)
    if ext == ".csv":
        return _from_csv(file_bytes)
    if ext == ".txt":
        return file_bytes.decode("utf-8", errors="replace")
    return ""


def _from_pdf(file_bytes: bytes) -> str:
    try:
        import pdfplumber

        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            parts = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    parts.append(text)
                for table in page.extract_tables() or []:
                    for row in table:
                        if row:
                            parts.append(" | ".join(str(c) for c in row if c))
            return "\n".join(parts)
    except Exception as e:
        return f"[PDF extraction error: {e}]"


def _from_excel(file_bytes: bytes) -> str:
    try:
        sheets = pd.read_excel(io.BytesIO(file_bytes), sheet_name=None)
        parts = []
        for name, df in sheets.items():
            parts.append(f"Sheet: {name}")
            parts.append(df.to_string(index=False))
        return "\n".join(parts)
    except Exception as e:
        return f"[Excel extraction error: {e}]"


def _from_csv(file_bytes: bytes) -> str:
    try:
        df = pd.read_csv(io.BytesIO(file_bytes))
        return df.to_string(index=False)
    except Exception as e:
        return f"[CSV extraction error: {e}]"
