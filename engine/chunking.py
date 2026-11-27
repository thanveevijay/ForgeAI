
import re


class TextChunker:

    def __init__(self, chunk_size=500, overlap=80):

        if chunk_size <= 0:
            raise ValueError("Chunk size must be positive")

        if overlap < 0 or overlap >= chunk_size:
            raise ValueError("Invalid overlap")

        self.chunk_size = chunk_size
        self.overlap = overlap

    # ------------------------------------------
    # 1. CLEAN TEXT
    # ------------------------------------------

    def clean_text(self, text):

        text = str(text)

        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")
        text = text.replace("\u00a0", " ")

        lines = []

        for line in text.splitlines():

            line = re.sub(r"[ \t]+", " ", line)

            lines.append(line.strip())

        return "\n".join(lines).strip()

    # ------------------------------------------
    # 2. IDENTIFY HEADING TYPES
    # ------------------------------------------

    def is_markdown_heading(self, line):

        return bool(
            re.match(r"^#{1,6}\s+\S", line)
        )

    def is_numbered_heading(self, line):

        return bool(
            re.match(
                r"^\d+(?:\.\d+)*\.\s+[A-Z][^\n]*$",
                line
            )
        )

    # ------------------------------------------
    # 3. EXTRACT DOCUMENT SECTIONS
    # ------------------------------------------

    def extract_sections(self, text):

        text = self.clean_text(text)

        lines = text.splitlines()

        sections = []

        document_title = ""

        current_heading = ""
        current_content = []

        heading_found = False

        for line in lines:

            line = line.strip()

            if not line:
                continue

            is_heading = (
                self.is_markdown_heading(line)
                or self.is_numbered_heading(line)
            )

            if is_heading:

                # Save previous section
                if current_heading or current_content:

                    sections.append({

                        "heading": current_heading,

                        "content": "\n".join(
                            current_content
                        ).strip()

                    })

                current_content = []

                heading_found = True

                if self.is_markdown_heading(line):

                    heading_level = len(
                        re.match(r"^#+", line).group()
                    )

                    heading_text = re.sub(
                        r"^#{1,6}\s+",
                        "",
                        line
                    )

                    if heading_level == 1 and not document_title:

                        document_title = heading_text
                        current_heading = ""

                    else:

                        current_heading = heading_text

                else:

                    current_heading = line

            else:

                # First line can be the document title
                if not heading_found and not document_title:

                    document_title = line

                else:

                    current_content.append(line)

        # Save final section
        if current_heading or current_content:

            sections.append({

                "heading": current_heading,

                "content": "\n".join(
                    current_content
                ).strip()

            })

        # Documents without recognizable headings
        if not sections:

            sections.append({

                "heading": "",

                "content": text

            })

        return document_title, sections

    # ------------------------------------------
    # 4. SPLIT LONG TEXT WITHOUT CUTTING WORDS
    # ------------------------------------------

    def split_long_text(self, text, max_size):

        words = text.split()

        pieces = []

        current = ""

        for word in words:

            if len(word) > max_size:

                if current:

                    pieces.append(current)
                    current = ""

                for start in range(
                    0,
                    len(word),
                    max_size
                ):

                    pieces.append(
                        word[start:start + max_size]
                    )

                continue

            candidate = (
                current + " " + word
                if current else word
            )

            if len(candidate) <= max_size:

                current = candidate

            else:

                if current:
                    pieces.append(current)

                current = word

        if current:
            pieces.append(current)

        return pieces

    # ------------------------------------------
    # 5. GENERATE WORD-SAFE OVERLAP
    # ------------------------------------------

    def get_overlap_text(self, text):

        if self.overlap <= 0:
            return ""

        words = text.split()

        selected = []

        length = 0

        for word in reversed(words):

            additional = (
                len(word) + (1 if selected else 0)
            )

            if length + additional > self.overlap:
                break

            selected.insert(0, word)

            length += additional

        return " ".join(selected)

    # ------------------------------------------
    # 6. SPLIT LARGE SECTIONS
    # ------------------------------------------

    def split_large_section(self, text, prefix=""):

        available_size = self.chunk_size - len(prefix)

        if available_size <= 0:

            raise ValueError(
                "Heading is too large for configured chunk size"
            )

        text = self.clean_text(text)

        if not text:
            return []

        if len(text) <= available_size:

            return [prefix + text]

        sentences = re.split(
            r"(?<=[.!?])\s+|\n+",
            text
        )

        chunks = []

        current = ""

        for sentence in sentences:

            sentence = sentence.strip()

            if not sentence:
                continue

            # Handle an unusually long sentence
            if len(sentence) > available_size:

                if current:

                    chunks.append(prefix + current)

                    current = ""

                pieces = self.split_long_text(
                    sentence,
                    available_size
                )

                for piece in pieces:

                    chunks.append(prefix + piece)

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

                previous = self.get_overlap_text(current)

                candidate = (
                    previous + " " + sentence
                    if previous else sentence
                )

                if len(candidate) > available_size:

                    candidate = sentence

                current = candidate

        if current:

            chunks.append(prefix + current)

        return chunks

    # ------------------------------------------
    # 7. PROCESS ALL DOCUMENTS
    # ------------------------------------------

    def split_documents(self, documents):

        all_chunks = []

        for document in documents:

            text = self.clean_text(
                document.get("content", "")
            )

            metadata = document.get("metadata", {})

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

                # Construct section prefix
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

                # Split only when required
                if len(prefix) + len(content) <= self.chunk_size:

                    section_chunks = [
                        prefix + content
                    ]

                else:

                    section_chunks = self.split_large_section(
                        content,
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
