from dotenv import load_dotenv

from app.config import get_settings
from app.rag.index import VectorIndex, load_documents_from_dir
from app.services.llm import LLMClient
from app.services.mock_llm import MockLLMClient


def main() -> None:
    load_dotenv()
    settings = get_settings()
    try:
        if settings.openai_api_key:
            client = LLMClient(settings)
            # Test validity
            client.embed(["test"])
        else:
            raise ValueError("No Key")
    except Exception:
        print("Using MockLLMClient for ingestion.")
        client = MockLLMClient(settings)
    index = VectorIndex(settings, client)
    index.load()

    docs = load_documents_from_dir(settings.data_dir)
    if not docs:
        print("No documents found in data directory.")
        return

    added = index.add_documents(docs)
    print(f"Ingested {added} chunks.")


if __name__ == "__main__":
    main()