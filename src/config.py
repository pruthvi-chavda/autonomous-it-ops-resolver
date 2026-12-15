from pathlib import Path
from dotenv import load_dotenv
import os
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "it_ops.db"
RUNBOOKS_DIR = BASE_DIR / "data" / "runbooks"

QDRANT_URL = os.getenv('QDRANT_URL','http://localhost:6333')
QDRANT_COLLECTION=os.getenv('QDRANT_COLLECTION','it_ops_resolver')
RERANKER_MODEL=os.getenv("RERANKER_MODEL","BAAI/bge-reranker-base")
RETRIEVAL_TOP_K = 15
RERANKED_TOP_K = 2


OLLAMA_BASE_URL=os.getenv("OLLAMA_BASE_URL","http://localhost:11434")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL","nomic-embed-text")
EMBEDDING_DIM = 768

GROQ_API_KEY = os.getenv('GROQ_API_KEY','')
GROQ_PRIMARY_MODEL=os.getenv('GROQ_PRIMARY_MODEL','openai/gpt-oss-120b')
GROQ_FALLBACK_MODEL=os.getenv('GROQ_PRIMARY_MODEL','openai/gpt-oss-20b')


MCP_URL = "http://127.0.0.1:8001/mcp"

if __name__ == "__main__":
    print('all good')