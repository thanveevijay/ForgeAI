
import json
import re

from engine.llm_client import LLMClient


class GroundabilityGuard:

    def __init__(self, retriever, top_k=4):
        self.retriever = retriever
        self.llm = LLMClient()
        self.top_k = top_k

    # --------------------------------------------------
    # 1. TEXT NORMALIZATION
    # --------------------------------------------------

    def normalize(self, text):
        return re.sub(
            r"[^a-z0-9]+",
            " ",
            str(text).lower()
        ).strip()

    # --------------------------------------------------
    # 2. JSON EXTRACTION
    # --------------------------------------------------

    def extract_json(self, response):
        response = response.strip()

        response = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response,
            flags=re.IGNORECASE
        )

        try:
            return json.loads(response)

        except json.JSONDecodeError:
            match = re.search(
                r"\{.*\}",
                response,
                re.DOTALL
            )

            if match:
                return json.loads(match.group())

            raise ValueError("Invalid JSON returned by LLM.")

    # --------------------------------------------------
    # 3. SENTENCE EXTRACTION
    # --------------------------------------------------

    def extract_sentences(self, text):

        sentences = re.split(
            r"(?<=[.!?])\s+|\n+",
            text
        )

        return [
            sentence.strip()
            for sentence in sentences
            if sentence.strip()
        ]

    # --------------------------------------------------
    # 4. FILTER HEADINGS AND METADATA
    # --------------------------------------------------

    def is_valid_content_sentence(self, sentence):

        sentence = sentence.strip()

        if len(sentence) < 25:
            return False

        # Reject Markdown headings
        if sentence.startswith("#"):
            return False

        # Reject document metadata
        metadata_patterns = [
            r"^document\s*:",
            r"^source\s*:",
            r"^section\s*:",
            r"^file\s*:",
            r"^page\s*:",
            r"^document\s+chunk\s+\d+",
        ]

        for pattern in metadata_patterns:
            if re.match(pattern, sentence, re.IGNORECASE):
                return False

        # Reject numbered section headings
        if re.match(
            r"^\d+(\.\d+)*\.?\s+[A-Z][^.!?]*$",
            sentence
        ):
            return False

        return True

    # --------------------------------------------------
    # 5. VERIFY EVIDENCE
    # --------------------------------------------------

    def verify_evidence(self, quote, chunks):

        if not isinstance(quote, str) or not quote.strip():
            return None

        normalized_quote = self.normalize(quote)

        if len(normalized_quote) < 12:
            return None

        for chunk in chunks:

            content = chunk.get("content", "")

            for sentence in self.extract_sentences(content):

                # Evidence must be actual content
                if not self.is_valid_content_sentence(sentence):
                    continue

                normalized_sentence = self.normalize(sentence)

                if normalized_quote in normalized_sentence:

                    metadata = chunk.get("metadata", {})

                    return {
                        "source": metadata.get("source", "Unknown"),
                        "section": metadata.get("section", "General"),
                        "quote": sentence
                    }

        return None

    # --------------------------------------------------
    # 6. DETERMINISTIC EVIDENCE FALLBACK
    # --------------------------------------------------

    def find_evidence_fallback(self, topic, chunks):

        stop_words = {
            "the", "and", "for", "from", "with",
            "what", "when", "where", "which",
            "who", "how", "does", "this", "that",
            "are", "is", "of", "to", "in", "on",
            "a", "an", "be", "can", "do",
            "employee", "employees", "company",
            "policy", "information", "details",
            "entitlement"
        }

        topic_words = {
            word
            for word in self.normalize(topic).split()
            if len(word) > 2 and word not in stop_words
        }

        if not topic_words:
            return None

        best_match = None
        best_score = 0

        for chunk in chunks:

            metadata = chunk.get("metadata", {})
            content = chunk.get("content", "")

            for sentence in self.extract_sentences(content):

                # Never use headings or metadata as evidence
                if not self.is_valid_content_sentence(sentence):
                    continue

                sentence_words = set(
                    self.normalize(sentence).split()
                )

                # Match against actual sentence content only
                overlap = topic_words & sentence_words

                score = len(overlap) * 2

                if score > best_score:

                    best_score = score

                    best_match = {
                        "source": metadata.get("source", "Unknown"),
                        "section": metadata.get("section", "General"),
                        "quote": sentence
                    }

        # At least one meaningful topic word must appear
        if best_score < 2:
            return None

        return best_match

    # --------------------------------------------------
    # 7. BUILD DOCUMENT CONTEXT
    # --------------------------------------------------

    def build_context(self, chunks):

        context_parts = []

        for index, chunk in enumerate(chunks, start=1):

            metadata = chunk.get("metadata", {})

            context_parts.append(
                f"""
Document Chunk {index}

Source: {metadata.get('source', 'Unknown')}

Section: {metadata.get('section', 'General')}

Content:
{chunk.get('content', '')}
"""
            )

        return "\n\n".join(context_parts)

    # --------------------------------------------------
    # 8. ASSESS ONE TOPIC
    # --------------------------------------------------

    def assess_topic(self, topic):

        # Step 1: Retrieve relevant document chunks
        chunks = self.retriever.search(
            topic,
            top_k=self.top_k
        )

        if not chunks:

            return {
                "topic": topic,
                "status": "unsupported",
                "reason": "No relevant document content was retrieved.",
                "evidence": None
            }

        # Step 2: Build context
        context = self.build_context(chunks)

        # Step 3: Assessment instructions
        system_prompt = """
You are ForgeAI's Groundability Assessment Module.

Determine whether the requested topic is supported
by the supplied document excerpts.

Allowed statuses:

1. supported:
   The documents directly provide the requested information.

2. partially_supported:
   The documents provide some relevant information,
   but do not fully answer the requested topic.

3. unsupported:
   The documents do not provide sufficient evidence.

Rules:

- Use ONLY the supplied document excerpts.
- Do not use external knowledge.
- Do not assume missing information exists.
- Do not treat document titles or section headings as evidence.
- Evidence must be an actual sentence from document content.
- Copy the evidence sentence exactly.
- Do not paraphrase evidence.
- If no relevant sentence exists, return an empty quote.
- Do not treat a related but different policy as proof.

Return ONLY valid JSON:

{
    "status": "supported",
    "reason": "Brief explanation",
    "evidence_quote": "Exact sentence from document"
}
"""

        user_prompt = f"""
REQUESTED TOPIC:

{topic}

DOCUMENT EXCERPTS:

{context}

Assess whether the documents support this topic.

Return only the required JSON.
"""

        # Step 4: Call LLM
        try:

            response = self.llm.generate(
                user_prompt,
                system_prompt=system_prompt
            )

            assessment = self.extract_json(response)

        except Exception as error:

            return {
                "topic": topic,
                "status": "unsupported",
                "reason": f"Assessment failed: {error}",
                "evidence": None
            }

        # Step 5: Read assessment
        status = str(
            assessment.get("status", "unsupported")
        ).strip().lower()

        reason = assessment.get(
            "reason",
            "No explanation provided."
        )

        quote = assessment.get("evidence_quote", "")

        if not isinstance(quote, str):
            quote = ""

        valid_statuses = {
            "supported",
            "partially_supported",
            "unsupported"
        }

        if status not in valid_statuses:
            status = "unsupported"

        # Step 6: Verify the LLM evidence
        evidence = self.verify_evidence(
            quote,
            chunks
        )

        # Step 7: Try extracting evidence if missing
        if status in {
            "supported",
            "partially_supported"
        } and evidence is None:

            evidence_prompt = f"""
REQUESTED TOPIC:

{topic}

DOCUMENT EXCERPTS:

{context}

Find one exact sentence from the document content
that supports the requested topic.

Rules:
- Do not select document titles or section headings.
- Copy an actual content sentence exactly.
- Do not paraphrase or invent information.
- If no relevant sentence exists, return an empty quote.

Return ONLY valid JSON:

{{
    "evidence_quote": "Exact sentence copied from documents"
}}
"""

            try:

                evidence_response = self.llm.generate(
                    evidence_prompt,
                    system_prompt=(
                        "You are an evidence extraction system. "
                        "Return only exact sentences from the "
                        "provided document content."
                    )
                )

                recovered = self.extract_json(
                    evidence_response
                )

                recovered_quote = recovered.get(
                    "evidence_quote",
                    ""
                )

                evidence = self.verify_evidence(
                    recovered_quote,
                    chunks
                )

            except Exception as error:

                print(
                    f"Evidence recovery failed for "
                    f"'{topic}': {error}"
                )

        # Step 8: Deterministic evidence fallback
        if status in {
            "supported",
            "partially_supported"
        } and evidence is None:

            evidence = self.find_evidence_fallback(
                topic,
                chunks
            )

        # Step 9: Final validation
        if status in {
            "supported",
            "partially_supported"
        } and evidence is None:

            status = "unsupported"

            reason = (
                "No relevant evidence could be verified "
                "in the retrieved document content."
            )

        # Step 10: Ensure meaningful reason
        if not reason or not str(reason).strip():

            if status == "supported":
                reason = (
                    "The documents provide verifiable "
                    "evidence for this topic."
                )

            elif status == "partially_supported":
                reason = (
                    "The documents provide some evidence, "
                    "but coverage is incomplete."
                )

            else:
                reason = (
                    "The documents do not provide "
                    "sufficient verifiable evidence."
                )

        return {
            "topic": topic,
            "status": status,
            "reason": reason,
            "evidence": evidence
        }

    # --------------------------------------------------
    # 9. ASSESS MULTIPLE TOPICS
    # --------------------------------------------------

    def assess_topics(self, topics):

        results = []

        for topic in topics:

            result = self.assess_topic(topic)

            results.append(result)

        supported = sum(
            result["status"] == "supported"
            for result in results
        )

        partially_supported = sum(
            result["status"] == "partially_supported"
            for result in results
        )

        unsupported = sum(
            result["status"] == "unsupported"
            for result in results
        )

        return {
            "results": results,

            "summary": {
                "total_topics": len(results),
                "supported": supported,
                "partially_supported": partially_supported,
                "unsupported": unsupported
            }
        }