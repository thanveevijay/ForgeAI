
import re


class TextChunker:

    def __init__(self, chunk_size=500, overlap=80):

        if chunk_size <= 0:
            raise ValueError("Chunk size must be positive")

        if overlap < 0 or overlap >= chunk_size:
            raise ValueError("Invalid overlap")

        self.chunk_size = chunk_size
        self.overlap = overlap

    # --------------------------------
    # 1. Identify document sections
    # --------------------------------

    def extract_sections(self, text):

        lines = text.splitlines()

        sections = []
        document_title = ""
        current_heading = ""
        current_content = []

        for line in lines:

            line = line.strip()

            if not line:
                continue

            # Detect Markdown headings
            if re.match(r"^#{1,6}\s+", line):

                # Save previous section
                if current_heading or current_content:

                    sections.append({
                        "heading": current_heading,
                        "content": "\n".join(current_content).strip()
                    })

                current_content = []

                if line.startswith("# "):
                    document_title = line[2:].strip()
                    current_heading = ""
                else:
                    current_heading = re.sub(
                        r"^#{1,6}\s+",
                        "",
                        line
                    )

            else:
                current_content.append(line)

        # Save final section
        if current_heading or current_content:

            sections.append({
                "heading": current_heading,
                "content": "\n".join(current_content).strip()
            })

        # Handle documents without Markdown headings
        if not sections:
            sections.append({
                "heading": "",
                "content": text.strip()
            })

        return document_title, sections

    # --------------------------------
    # 2. Split oversized sections
    # --------------------------------

    def split_large_section(self, text, prefix=""):

        available_size = self.chunk_size - len(prefix)

        if available_size <= 0:
            raise ValueError(
                "Heading is too large for the configured chunk size"
            )

        if len(text) <= available_size:
            return [prefix + text]

        # Split into sentences
        sentences = re.split(
            r'(?<=[.!?])\s+',
            text
        )

        chunks = []
        current = ""

        for sentence in sentences:

            # Handle an unusually long sentence
            if len(sentence) > available_size:

                if current:
                    chunks.append(prefix + current)
                    current = ""

                start = 0

                while start < len(sentence):

                    end = min(
                        start + available_size,
                        len(sentence)
                    )

                    piece = sentence[start:end].strip()

                    if piece:
                        chunks.append(prefix + piece)

                    if end >= len(sentence):
                        break

                    start = end

                continue

            candidate = (
                current + " " + sentence
                if current else sentence
            )

            if len(candidate) <= available_size:
                current = candidate

            else:
                if current:
                    chunks.append(prefix + current)

                # Preserve previous context
                previous = (
                    current[-self.overlap:]
                    if self.overlap > 0 else ""
                )

                current = (
                    previous + " " + sentence
                    if previous else sentence
                )

                current = current.strip()

        if current:
            chunks.append(prefix + current)

        return chunks

    # --------------------------------
    # 3. Process all documents
    # --------------------------------

    def split_documents(self, documents):

        all_chunks = []

        for document in documents:

            text = document["content"].strip()
            metadata = document["metadata"]

            if not text:
                continue

            document_title, sections = (
                self.extract_sections(text)
            )

            for section_index, section in enumerate(sections):

                heading = section["heading"]
                content = section["content"]

                if not content and not heading:
                    continue

                # Preserve document and section context
                prefix_parts = []

                if document_title:
                    prefix_parts.append(
                        f"Document: {document_title}"
                    )

                if heading:
                    prefix_parts.append(
                        f"Section: {heading}"
                    )

                prefix = (
                    "\n".join(prefix_parts) + "\n"
                    if prefix_parts else ""
                )

                # Keep heading with its content
                section_text = content

                if len(prefix) + len(section_text) <= self.chunk_size:

                    section_chunks = [
                        prefix + section_text
                    ]

                else:

                    section_chunks = self.split_large_section(
                        section_text,
                        prefix
                    )

                for chunk_index, chunk_text in enumerate(
                    section_chunks
                ):

                    if not chunk_text.strip():
                        continue

                    all_chunks.append({
                        "content": chunk_text.strip(),
                        "metadata": {
                            **metadata,
                            "section": heading,
                            "section_index": section_index,
                            "chunk_index": chunk_index
                        }
                    })

        return all_chunks
