
import re
import hashlib

import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


class HybridRetriever:

    def __init__(
        self,
        collection_name="forgeai_documents",
        persist_directory="data/chroma_db",
        embedding_model="BAAI/bge-small-en-v1.5"
    ):

        # Load embedding model
        self.embedding_model = SentenceTransformer(
            embedding_model
        )

        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=persist_directory
        )

        self.collection_name = collection_name

        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

        self.documents = []
        self.bm25 = None

    # -------------------------------
    # Tokenization
    # -------------------------------

    def tokenize(self, text):

        return re.findall(
            r"\b\w+\b",
            text.lower()
        )

    # -------------------------------
    # Document Indexing
    # -------------------------------

    def index_documents(self, chunks):

        if not chunks:
            raise ValueError(
                "No document chunks provided."
            )

        prepared_documents = []

        for index, chunk in enumerate(chunks):

            content = chunk["content"].strip()
            metadata = chunk["metadata"]

            if not content:
                continue

            unique_string = (
                f"{metadata.get('source', '')}|"
                f"{metadata.get('page', '')}|"
                f"{metadata.get('row', '')}|"
                f"{index}|{content}"
            )

            document_id = hashlib.sha256(
                unique_string.encode("utf-8")
            ).hexdigest()

            prepared_documents.append({
                "id": document_id,
                "content": content,
                "metadata": metadata
            })

        if not prepared_documents:
            raise ValueError(
                "All supplied document chunks were empty."
            )

        self.documents = prepared_documents

        # Generate embeddings
        texts = [
            doc["content"]
            for doc in self.documents
        ]

        embeddings = self.embedding_model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False
        ).tolist()

        # Replace previous index
        self.client.delete_collection(
            self.collection_name
        )

        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )

        # Store in ChromaDB
        self.collection.add(
            ids=[
                doc["id"]
                for doc in self.documents
            ],
            documents=texts,
            embeddings=embeddings,
            metadatas=[
                doc["metadata"]
                for doc in self.documents
            ]
        )

        # Build BM25 index
        tokenized_documents = [
            self.tokenize(doc["content"])
            for doc in self.documents
        ]

        self.bm25 = BM25Okapi(
            tokenized_documents
        )

        print(
            f"Successfully indexed "
            f"{len(self.documents)} chunks."
        )

    # -------------------------------
    # Hybrid Search
    # -------------------------------

    def search(
        self,
        query,
        top_k=3,
        rrf_k=60
    ):

        if not query or not query.strip():
            raise ValueError(
                "Search query cannot be empty."
            )

        if not self.documents or self.bm25 is None:
            raise RuntimeError(
                "Index documents before searching."
            )

        if top_k < 1 or rrf_k < 1:
            raise ValueError(
                "top_k and rrf_k must be positive."
            )

        # Number of candidates retrieved
        candidate_count = min(
            max(top_k * 3, 10),
            len(self.documents)
        )

        # ---------------------------
        # 1. Vector Search
        # ---------------------------

        query_embedding = self.embedding_model.encode(
            [query],
            normalize_embeddings=True
        ).tolist()

        vector_results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=candidate_count
        )

        vector_ids = vector_results["ids"][0]

        vector_rank = {
            doc_id: rank
            for rank, doc_id in enumerate(
                vector_ids,
                start=1
            )
        }

        # ---------------------------
        # 2. BM25 Search
        # ---------------------------

        query_tokens = self.tokenize(query)

        bm25_scores = self.bm25.get_scores(
            query_tokens
        )

        bm25_indices = sorted(
            range(len(bm25_scores)),
            key=lambda i: bm25_scores[i],
            reverse=True
        )[:candidate_count]

        bm25_ids = [
            self.documents[i]["id"]
            for i in bm25_indices
        ]

        bm25_rank = {
            doc_id: rank
            for rank, doc_id in enumerate(
                bm25_ids,
                start=1
            )
        }

        bm25_score_by_id = {
            self.documents[i]["id"]: float(bm25_scores[i])
            for i in range(len(self.documents))
        }

        # ---------------------------
        # 3. Reciprocal Rank Fusion
        # ---------------------------

        fused_scores = {}

        for ranked_ids in [
            vector_ids,
            bm25_ids
        ]:

            for rank, doc_id in enumerate(
                ranked_ids,
                start=1
            ):

                fused_scores[doc_id] = (
                    fused_scores.get(doc_id, 0)
                    + 1 / (rrf_k + rank)
                )

        # ---------------------------
        # 4. Final Ranking
        # ---------------------------

        ranked_documents = sorted(
            self.documents,
            key=lambda doc: (
                fused_scores.get(doc["id"], 0),
                bm25_score_by_id.get(doc["id"], 0),
                -vector_rank.get(doc["id"], 999999)
            ),
            reverse=True
        )

        # ---------------------------
        # 5. Return Results
        # ---------------------------

        results = []

        for document in ranked_documents[:top_k]:

            doc_id = document["id"]

            results.append({
                "id": doc_id,
                "content": document["content"],
                "metadata": document["metadata"],
                "score": round(
                    fused_scores.get(doc_id, 0),
                    6
                ),
                "bm25_score": round(
                    bm25_score_by_id.get(doc_id, 0),
                    6
                ),
                "vector_rank": vector_rank.get(doc_id),
                "bm25_rank": bm25_rank.get(doc_id)
            })

        return results