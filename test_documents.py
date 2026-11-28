def main():

    from pathlib import Path

    from engine.document_loader import DocumentLoader
    from engine.chunking import TextChunker


    loader = DocumentLoader()
    chunker = TextChunker(
        chunk_size=1000,
        overlap=150
    )

    upload_folder = Path("data/uploads")

    files = [
        path for path in upload_folder.iterdir()
        if path.suffix.lower() in [".pdf", ".csv", ".txt"]
    ]

    if not files:
        print("No documents found. Add a PDF, CSV or TXT file.")
        raise SystemExit(0)

    for file_path in files:

        print(f"\nProcessing: {file_path.name}")

        documents = loader.load_document(file_path)

        chunks = chunker.split_documents(documents)

        print("Extracted sections:", len(documents))
        print("Generated chunks:", len(chunks))

        for chunk in chunks[:2]:
            print("\nContent:", chunk["content"][:200])
            print("Metadata:", chunk["metadata"])

    print("\nDocument processing completed!")

if __name__ == '__main__':
    main()
