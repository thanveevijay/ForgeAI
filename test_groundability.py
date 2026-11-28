def main():

    import os

    from engine.document_loader import DocumentLoader
    from engine.chunking import TextChunker
    from engine.retriever import HybridRetriever
    from engine.groundability_guard import GroundabilityGuard


    # ==================================================
    # 1. LOAD DOCUMENTS
    # ==================================================

    print("\nLoading documents...")

    loader = DocumentLoader()
    chunker = TextChunker(chunk_size=400, overlap=80)

    all_chunks = []

    upload_folder = "data/uploads"

    for filename in os.listdir(upload_folder):

        filepath = os.path.join(upload_folder, filename)

        if os.path.isfile(filepath):

            print(f"Loading: {filename}")

            documents = loader.load_document(filepath)

            chunks = chunker.split_documents(documents)

            all_chunks.extend(chunks)

    print(f"\nTotal chunks created: {len(all_chunks)}")


    # ==================================================
    # 2. INITIALIZE AND INDEX RETRIEVER
    # ==================================================

    print("\nInitializing Hybrid Retriever...")

    retriever = HybridRetriever()

    retriever.index_documents(all_chunks)

    print("Documents successfully indexed!")


    # ==================================================
    # 3. INITIALIZE GROUNDABILITY GUARD
    # ==================================================

    guard = GroundabilityGuard(retriever)


    # ==================================================
    # 4. TEST TOPICS
    # ==================================================

    topics = [
        "Annual leave entitlement",
        "Maternity leave entitlement",
        "Employee attendance policy",
        "Company health insurance coverage"
    ]


    # ==================================================
    # 5. ATTENDANCE RETRIEVAL DEBUG
    # ==================================================

    print("\n")
    print("=" * 65)
    print("ATTENDANCE RETRIEVAL DEBUG")
    print("=" * 65)

    debug_chunks = retriever.search(
        "Employee attendance policy",
        top_k=8
    )

    if not debug_chunks:

        print("No chunks retrieved for attendance policy.")

    else:

        for i, chunk in enumerate(debug_chunks, start=1):

            metadata = chunk.get("metadata", {})

            print(f"\nCHUNK {i}")
            print("-" * 50)

            print("SOURCE:", metadata.get("source", "Unknown"))

            print("SECTION:", metadata.get("section", "General"))

            print("CONTENT:")
            print(chunk.get("content", ""))

            print("RETRIEVAL SCORE:", chunk.get("score", "N/A"))

    print("\n" + "=" * 65)


    # ==================================================
    # 6. RUN GROUNDABILITY ASSESSMENT
    # ==================================================

    print("\nRunning Groundability Assessment...")

    report = guard.assess_topics(topics)


    # ==================================================
    # 7. DISPLAY ASSESSMENT REPORT
    # ==================================================

    print("\n")
    print("=" * 65)
    print("FORGEAI - GROUNDABILITY ASSESSMENT REPORT")
    print("=" * 65)

    for result in report["results"]:

        print(f"\nTOPIC: {result['topic']}")

        print(f"STATUS: {result['status'].upper()}")

        print(f"REASON: {result['reason']}")

        evidence = result.get("evidence")

        if evidence:

            print(f"SOURCE: {evidence['source']}")

            print(f"SECTION: {evidence['section']}")

            print(f"EVIDENCE: {evidence['quote']}")

        else:

            print("SOURCE: Not available")

            print("EVIDENCE: No verifiable evidence found")

        print("-" * 65)


    # ==================================================
    # 8. DISPLAY SUMMARY
    # ==================================================

    print("\nSUMMARY:")

    print(report["summary"])

    print("\nGroundability assessment completed!")
    print("=" * 65)

if __name__ == '__main__':
    main()
