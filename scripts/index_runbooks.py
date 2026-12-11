import uuid
from pathlib import Path
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance,SparseIndexParams,SparseVectorParams,VectorParams
from langchain_qdrant import FastEmbedSparse,QdrantVectorStore,RetrievalMode
from src.config import RUNBOOKS_DIR ,EMBEDDING_MODEL, QDRANT_COLLECTION,QDRANT_URL,EMBEDDING_DIM,OLLAMA_BASE_URL


def load_runbooks(file_path:Path) ->  tuple[list[Document], list[str]]:
    docs, ids = [], []
    for path in sorted(file_path.glob("*.md")):
        docs.append(
            Document(page_content=path.read_text(encoding='utf-8'),
            metadata = {'source':path.name,'sop_id': path.stem}
            )
        )
        ids.append(str(uuid.uuid5(uuid.NAMESPACE_DNS,path.name)))

    return docs, ids 


def get_qdrant_client() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL)

def ensure_collection(client:QdrantClient) -> None:
    if client.collection_exists(QDRANT_COLLECTION):
        return
    client.create_collection(
        collection_name=QDRANT_COLLECTION,
        vectors_config=VectorParams(size=EMBEDDING_DIM,distance=Distance.COSINE),
        sparse_vectors_config={
            'sparse_embedding':SparseVectorParams(
                index=SparseIndexParams(on_disk=False)
            )
        }
    )

    print(f'Qdrant Hybrid Collection {QDRANT_COLLECTION}')


def get_vector_store() -> QdrantVectorStore:
    client = get_qdrant_client()
    ensure_collection(client)

    dense_embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL,base_url=OLLAMA_BASE_URL)

    sparse_embeddings =FastEmbedSparse(model_name='Qdrant/bm25')

    return QdrantVectorStore(
        client=client,
        collection_name=QDRANT_COLLECTION,
        embedding=dense_embeddings,
        sparse_embedding=sparse_embeddings,
        retrieval_mode=RetrievalMode.HYBRID,
        sparse_vector_name='sparse_embedding'
    )

def index_documents(docs:list[Document],ids:list[str]) ->int:
    vector_store = get_vector_store()
    vector_store.add_documents(documents=docs,ids=ids)
    return len(docs)


def main() -> None:
    docs, ids = load_runbooks(RUNBOOKS_DIR)
    if not docs:
        raise FileNotFoundError(f"No .md runbooks found in {RUNBOOKS_DIR}")

    count = index_documents(docs, ids)
    print(f"Indexed {count} runbooks into '{QDRANT_COLLECTION}'.")

    results = get_vector_store().similarity_search("ERR_CERT_EXPIRED", k=1)
    if results:
        print(f"test top match: {results[0].metadata['source']}")


if __name__ == "__main__":
    main()