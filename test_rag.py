def main():

    import os

    from engine.document_loader import DocumentLoader
    from engine.chunking import TextChunker
    from engine.retriever import HybridRetriever
    from engine.rag_engine import RAGEngine


    # Step 1: Load documents
    loader = DocumentLoader()
    chunker = TextChunker(chunk_size=400, overlap=80)

    all_chunks = []

    for filename in os.listdir("data/uploads"):

        filepath = os.path.join("data/uploads", filename)

        if os.path.isfile(filepath):
            documents = loader.load_document(filepath)
            chunks = chunker.split_documents(documents)
            all_chunks.extend(chunks)


    # Step 2: Initialize and index retriever
    retriever = HybridRetriever()
    retriever.index_documents(all_chunks)


    # Step 3: Initialize RAG engine
    rag = RAGEngine(retriever)


    # Step 4: Test questions
    questions = [
        "How many annual leaves do employees receive?",
        "What are the standard working hours?",
        "How many days can employees work from home?",
        "What is the leave carry-forward policy?",
        "How many paid maternity leave days are provided?",
    ]


    # Step 5: Generate answers
    for question in questions:

        print("\n" + "=" * 65)
        print("QUESTION:", question)

        result = rag.answer_question(question)

        print("\nANSWER:")
        print(result["answer"])

        print("\nSOURCES:")

        for source in result["sources"]:
            print(
                f"- {source['source']} | "
                f"{source['section']}"
            )

        print("=" * 65)


if __name__ == '__main__':
    main()
