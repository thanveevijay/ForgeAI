
import re
from pathlib import Path

import pandas as pd
import pymupdf


class DocumentLoader:

    # --------------------------------
    # 1. Normalize extracted text
    # --------------------------------

    def clean_text(self, text):

        text = str(text)

        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")
        text = text.replace("\u00a0", " ")

        lines = []

        for line in text.split("\n"):

            line = re.sub(
                r"[ \t]+",
                " ",
                line
            )

            lines.append(line.strip())

        return "\n".join(lines).strip()

    # --------------------------------
    # 2. Load document
    # --------------------------------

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

    # --------------------------------
    # 3. Load PDF
    # --------------------------------

    def _load_pdf(self, file_path):

        documents = []

        with pymupdf.open(file_path) as pdf:

            for page_number, page in enumerate(
                pdf,
                start=1
            ):

                text = page.get_text("text")

                text = self.clean_text(text)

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

    # --------------------------------
    # 4. Load CSV
    # --------------------------------

    def _load_csv(self, file_path):

        df = pd.read_csv(file_path)

        documents = []

        for index, row in df.iterrows():

            content_parts = []

            for column, value in row.items():

                if pd.notna(value):

                    content_parts.append(
                        f"{column}: {value}"
                    )

            content = self.clean_text(
                "\n".join(content_parts)
            )

            if content:

                documents.append({

                    "content": content,

                    "metadata": {
                        "source": file_path.name,
                        "row": int(index) + 1,
                        "type": "csv"
                    }

                })

        return documents

    # --------------------------------
    # 5. Load TXT
    # --------------------------------

    def _load_txt(self, file_path):

        content = file_path.read_text(
            encoding="utf-8-sig",
            errors="replace"
        )

        content = self.clean_text(content)

        if not content:
            return []

        return [{

            "content": content,

            "metadata": {
                "source": file_path.name,
                "type": "txt"
            }

        }]
