"""Load the knowledge base into ChromaDB and find the passages for a question."""

import re
from dataclasses import dataclass
from pathlib import Path

import chromadb

BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "chroma_db"
SOURCES = ("products.txt", "policies.txt")
COLLECTION = "support_knowledge"

# Cosine distance: 0 is identical. Passages further away than this are treated
# as unrelated to the question. Chosen on the questions in tests/test_retrieval.py,
# where related passages scored 0.75 or less and off-topic questions 0.82 or more.
MAX_DISTANCE = 0.78


@dataclass(frozen=True)
class Passage:
    source: str
    text: str
    distance: float

    @property
    def title(self) -> str:
        return self.text.splitlines()[0].removeprefix("Product:").strip().rstrip(":")


def read_passages(base_dir=BASE_DIR):
    """Return (id, source, text) for every blank-line-separated block.

    A line holding only spaces or tabs counts as blank, because it looks blank
    in an editor.
    """
    passages = []
    for source in SOURCES:
        text = (Path(base_dir) / source).read_text(encoding="utf-8")
        blocks = [block.strip() for block in re.split(r"\n\s*\n", text) if block.strip()]
        passages += [(f"{source}-{i}", source, block) for i, block in enumerate(blocks)]
    return passages


def load_data(db_dir=DB_DIR, base_dir=BASE_DIR):
    """Rebuild the collection from the text files, so edits always take effect."""
    client = chromadb.PersistentClient(path=str(db_dir))
    if COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    collection = client.create_collection(
        COLLECTION, configuration={"hnsw": {"space": "cosine"}}
    )
    ids, sources, texts = zip(*read_passages(base_dir))
    collection.add(
        ids=list(ids),
        documents=list(texts),
        metadatas=[{"source": source} for source in sources],
    )
    return collection


def retrieve(collection, query, per_source=2, max_distance=MAX_DISTANCE):
    """Return related passages, closest first.

    Each source is searched separately, so a question about a product and a
    policy gets passages for both instead of three similar products.
    """
    passages = []
    for source in SOURCES:
        found = collection.query(
            query_texts=[query],
            n_results=per_source,
            where={"source": source},
            include=["documents", "distances"],
        )
        passages += [
            Passage(source, text, distance)
            for text, distance in zip(found["documents"][0], found["distances"][0])
            if distance <= max_distance
        ]
    return sorted(passages, key=lambda passage: passage.distance)


if __name__ == "__main__":
    print(f"Loaded {load_data().count()} passages into {DB_DIR}")
