def main():

    from pathlib import Path

    from engine.document_loader import DocumentLoader
    from engine.chunking import TextChunker


    loader = DocumentLoader()

    chunker = TextChunker(
        chunk_size=500,
        overlap=80
    )

    for file_path in Path("data/uploads").iterdir():

        if file_path.suffix.lower() not in [
            ".pdf", ".csv", ".txt"
        ]:
            continue

        documents = loader.load_document(file_path)

        chunks = chunker.split_documents(documents)

        print("\n" + "=" * 65)
        print("FILE:", file_path.name)
        print("TOTAL CHUNKS:", len(chunks))

        for i, chunk in enumerate(chunks, start=1):

            print("\n" + "-" * 50)
            print(f"CHUNK {i}")

            print(chunk["content"])

            print("\nMETADATA:")
            print(chunk["metadata"])


if __name__ == '__main__':
    main()
