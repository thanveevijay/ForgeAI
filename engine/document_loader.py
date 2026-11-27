
import pymupdf
import pandas as pd
from pathlib import Path


class DocumentLoader:

    def load_document(self, file_path):

        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(file_path)

        extension = file_path.suffix.lower()

        if extension == ".pdf":
            return self._load_pdf(file_path)

        elif extension == ".csv":
            return self._load_csv(file_path)

        elif extension == ".txt":
            return self._load_txt(file_path)

        else:
            raise ValueError(
                f"Unsupported file format: {extension}"
            )

    def _load_pdf(self, file_path):

        documents = []

        with pymupdf.open(file_path) as pdf:

            for page_number, page in enumerate(pdf, start=1):

                text = page.get_text("text").strip()

                if text:
                    documents.append({
                        "content": text,
                        "metadata": {
                            "source": file_path.name,
                            "page": page_number,
                            "type": "pdf"
                        }
                    })

        return documents

    def _load_csv(self, file_path):

        df = pd.read_csv(file_path)

        documents = []

        for index, row in df.iterrows():

            content = "\n".join(
                f"{column}: {value}"
                for column, value in row.items()
                if pd.notna(value)
            )

            if content.strip():
                documents.append({
                    "content": content,
                    "metadata": {
                        "source": file_path.name,
                        "row": int(index) + 1,
                        "type": "csv"
                    }
                })

        return documents

    def _load_txt(self, file_path):

        content = file_path.read_text(
            encoding="utf-8",
            errors="replace"
        )

        if not content.strip():
            return []

        return [{
            "content": content,
            "metadata": {
                "source": file_path.name,
                "type": "txt"
            }
        }]
