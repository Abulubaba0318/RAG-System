from sentence_transformers import SentenceTransformer
from pinecone import Pinecone
import uuid
import os
from dotenv import load_dotenv


# Load environment variables
load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")

# Encoder model - using all-mpnet-base-v2 for better accuracy (768 dimensions)
print("Initializing SentenceTransformer (all-mpnet-base-v2)...")
model = SentenceTransformer('all-mpnet-base-v2')
print("Model loaded successfully!")

# Initialize Pinecone
pc = Pinecone(api_key=PINECONE_API_KEY)

index = pc.Index(INDEX_NAME)


# -------------------------------------------------------
# ENCODE TEXTS
# -------------------------------------------------------
def embed_texts(texts):
    return model.encode(texts, show_progress_bar=False, normalize_embeddings=True)


# -------------------------------------------------------
# UPSERT CHUNKS — FINAL FIXED VERSION
# -------------------------------------------------------
def upsert_chunks(chunks, embeddings):
    vectors = []

    for i, chunk in enumerate(chunks):
        meta = {
            "text": chunk["text"],
            "page": chunk.get("page", 0),
            "document_name": chunk["document_name"],
            "source_file": chunk.get("source_file", chunk["document_name"]),
            "type": chunk.get("type", "text")
        }

        # Extra metadata for images & excel & slides
        if "image_index" in chunk:
            meta["image_index"] = chunk["image_index"]
        if chunk.get("row"):
            meta["row"] = chunk["row"]
        if chunk.get("slide"):
            meta["slide"] = chunk["slide"]
        if chunk.get("sheet_name"):
            meta["sheet_name"] = chunk["sheet_name"]

        vectors.append({
            "id": str(uuid.uuid4()),
            "values": embeddings[i].tolist(),
            "metadata": meta
        })

    index.upsert(vectors=vectors)
    print(f"Upserted {len(vectors)} vectors")
    return len(vectors)


# -------------------------------------------------------
# QUERY VECTORS WITH RE-RANKING
# -------------------------------------------------------
def query_vectors(query_text, top_k=5):
    """Query with increased top_k for better recall"""
    q_vec = model.encode(query_text).tolist()
    results = index.query(vector=q_vec, top_k=top_k, include_metadata=True)
    
    # Return results directly without manual keyword boosting
    # The model (all-mpnet-base-v2) is powerful enough for semantic search
    return results



# -------------------------------------------------------
# DELETE BY FILENAME
# -------------------------------------------------------
def delete_vectors_by_filename(filename):
    try:
        index.delete(filter={"document_name": {"$eq": filename}})
        print(f"Deleted all vectors for: {filename}")
    except Exception as e:
        print(f"Warning: Could not delete vectors for {filename} (Namespace might be empty). Error: {e}")
