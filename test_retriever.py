def main():

    from pathlib import Path

    from engine.document_loader import DocumentLoader
    from engine.chunking import TextChunker
    from engine.retriever import HybridRetriever


    loader = DocumentLoader()
    chunker = TextChunker(
        chunk_size=400,
        overlap=80,
    )

    retriever = HybridRetriever()

    all_chunks = []

    for file_path in Path("data/uploads").iterdir():
        if file_path.suffix.lower() not in [".pdf", ".csv", ".txt"]:
            continue

        documents = loader.load_document(file_path)
        chunks = chunker.split_documents(documents)
        all_chunks.extend(chunks)

    print("Total chunks:", len(all_chunks))

    retriever.index_documents(all_chunks)

    questions = [
        "How many annual leaves do employees receive?",
        "What are the standard working hours?",
        "How many days can employees work from home?",
        "What is the leave carry-forward policy?",
    ]

    for question in questions:
        print("\n" + "=" * 60)
        print("QUESTION:", question)

        results = retriever.search(
            query=question,
            top_k=2,
        )

        for result in results:
            print("\nSource:", result["metadata"]["source"])
            print("Score:", result["score"])
            print("Content:", result["content"][:300])

if __name__ == '__main__':
    main()
