"""RAG : ingère les PDF de data/raw/ dans ChromaDB, puis les interroge."""
import glob
import os
import sys
import time

import chromadb
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

load_dotenv()

RAW_DIR = "data/raw"
CHROMA_DIR = "data/chroma"
COLLECTION = "ir_docs"
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")

_client = None
_col = None


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def _get_collection():
    global _col
    if _col is None:
        db = chromadb.PersistentClient(path=CHROMA_DIR)
        _col = db.get_or_create_collection(COLLECTION)
    return _col


def chunk_text(text, size=1200, overlap=200):
    """Découpe un texte en morceaux qui se chevauchent."""
    chunks, i = [], 0
    while i < len(text):
        chunk = text[i:i + size].strip()
        if len(chunk) > 100:
            chunks.append(chunk)
        i += size - overlap
    return chunks


def embed(texts, retries=6):
    """Transforme des textes en vecteurs ; attend et réessaie si le quota gratuit est atteint."""
    for attempt in range(retries):
        try:
            res = _get_client().models.embed_content(model=EMBED_MODEL, contents=texts)
            return [e.values for e in res.embeddings]
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                wait = 20 * (attempt + 1)
                print(f"  Quota atteint, pause de {wait}s...")
                time.sleep(wait)
            else:
                raise
    raise RuntimeError("Embedding impossible après plusieurs essais")


def ingest(raw_dir=RAW_DIR, batch=20, pause=13):
    """Lit chaque PDF, le découpe, calcule les vecteurs et les stocke. Relançable sans doublons."""
    col = _get_collection()
    paths = sorted(glob.glob(os.path.join(raw_dir, "*.pdf")))
    if not paths:
        print(f"Aucun PDF dans {raw_dir}/")
        return
    for path in paths:
        name = os.path.basename(path)
        reader = PdfReader(path)
        ids, docs, metas = [], [], []
        for p, page in enumerate(reader.pages):
            for i, c in enumerate(chunk_text(page.extract_text() or "")):
                ids.append(f"{name}-{p + 1}-{i}")
                docs.append(c)
                metas.append({"source": name, "page": p + 1})

        print(f"{name} : {len(docs)} chunks")
        for s in range(0, len(docs), batch):
            b_ids = ids[s:s + batch]
            deja = set(col.get(ids=b_ids)["ids"])          # on saute ce qui est déjà stocké
            todo = [k for k, cid in enumerate(b_ids) if cid not in deja]
            if not todo:
                continue
            col.upsert(
                ids=[b_ids[k] for k in todo],
                documents=[docs[s + k] for k in todo],
                embeddings=embed([docs[s + k] for k in todo]),
                metadatas=[metas[s + k] for k in todo],
            )
            print(f"  {min(s + batch, len(docs))}/{len(docs)}")
            time.sleep(pause)
    print("Total chunks :", col.count())


def search(query, k=4):
    """Renvoie les k meilleurs morceaux : [{'text', 'source', 'page'}, ...]"""
    col = _get_collection()
    res = col.query(query_embeddings=embed([query]), n_results=k)
    return [
        {"text": d, "source": m["source"], "page": m["page"]}
        for d, m in zip(res["documents"][0], res["metadatas"][0])
    ]


if __name__ == "__main__":
    # python -m src.rag ingest
    # python -m src.rag search "ransomware containment steps"
    if len(sys.argv) >= 2 and sys.argv[1] == "ingest":
        ingest()
    elif len(sys.argv) >= 3 and sys.argv[1] == "search":
        for r in search(" ".join(sys.argv[2:]), k=3):
            print(f"\n[{r['source']} p.{r['page']}]\n{r['text'][:400]}...")
    else:
        print('Usage : python -m src.rag ingest | python -m src.rag search "ta requête"')