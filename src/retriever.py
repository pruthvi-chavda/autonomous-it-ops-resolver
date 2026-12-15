from langchain_core.documents import Document
from scripts.index_runbooks import get_vector_store
from sentence_transformers import CrossEncoder
from src.config import RERANKER_MODEL ,RERANKED_TOP_K, RETRIEVAL_TOP_K 
reranker:CrossEncoder | None = None

def get_reranker() -> CrossEncoder:
    global reranker 
    if reranker is None:
        reranker = CrossEncoder(RERANKER_MODEL,device="cpu")
    return reranker

def retrieve_documents(query:str)->list[Document]:
    vector_store = get_vector_store()
    candidates = vector_store.similarity_search(query=query,k=RETRIEVAL_TOP_K)
    if not candidates:
        return []

    reranker = get_reranker()
    pairs = [(query,doc.page_content) for doc in candidates]

    raw_scores = reranker.predict(pairs)

    scored_docs:list[Document] = []

    for doc,scores in zip(candidates,raw_scores):
        doc.metadata['rerank_score']= round(float(scores),4)

        scored_docs.append(doc)

    scored_docs.sort(key=lambda d:d.metadata['rerank_score'],reverse=True)        
    return scored_docs[:RERANKED_TOP_K]


if __name__ == "__main__":
    # test_query = "User account is locked after failed login attempts and MFA needs to be reset" # single IAM/Access
    # test_query = "srv-staging-api-02 is crashed with high memory usage and OOM errors in service logs" # single :Server/Infra
    test_query = "Production API server is degraded with 95% CPU and the on-call engineer's account is locked out" # dual issue : getting two sop diff
    print(f"Query: {test_query}\n")

    results = retrieve_documents(
        query=test_query
    )

    print(f"--- Top {len(results)} Reranked Results ---")
    for rank, doc in enumerate(results, start=1):
        score = doc.metadata.get("rerank_score")
        preview = doc.page_content[:220].replace("\n", " ")
        print(f"\n[{rank}] score={score}")
        print(f"    {preview}...")