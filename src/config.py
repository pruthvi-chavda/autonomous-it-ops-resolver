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
RETRIVAL_TOP_K = 15

OLLAMA_BASE_URL=os.getenv("OLLAMA_BASE_URL","http://localhost:11434")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL","nomic-embed-text")
EMBEDDING_DIM = 768


if __name__ == "__main__":
    print('all good')