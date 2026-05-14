import os
import json
import time
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec, PodSpec
from google.generativeai.types import HarmCategory, HarmBlockThreshold
import google.generativeai as genai

load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Initialize Pinecone
pc = Pinecone(api_key=PINECONE_API_KEY)

# Configure Gemini API
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(
    model_name="gemini-2.5-flash-preview",
    safety_settings={
        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }
)

# It's recommended to use a pre-trained embedding model from `sentence-transformers`
# For this example, we'll use a placeholder since direct API access is not available.
# In a real application, you would load a model like 'all-MiniLM-L6-v2'
# from sentence_transformers import SentenceTransformer
# embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

# Placeholder for embedding generation
def generate_embeddings(texts):
    """Generates embeddings for a list of texts (placeholder function)."""
    # In a real scenario, this would use an actual embedding model
    return [[0.1] * 1536 for _ in texts]  # Return dummy embeddings of 1536 dimensions


def create_pinecone_index(index_name, dimension=1536, metric="cosine", cloud="aws", region="us-east-1"):
    """Creates a Pinecone index if it does not already exist."""
    if index_name not in pc.list_indexes():
        pc.create_index(
            name=index_name,
            dimension=dimension,
            metric=metric,
            spec=ServerlessSpec(cloud=cloud, region=region)
        )
        print(f"Pinecone index {index_name} created.")
    else:
        print(f"Pinecone index {index_name} already exists.")

def upsert_documents(index_name: str, documents: list[dict]):
    """Upserts documents to the Pinecone index."""
    index = pc.Index(index_name)
    for doc in documents:
        doc_id = doc["id"]
        text = doc["text"]
        metadata = doc["metadata"]
        embeddings = generate_embeddings([text])[0]
        index.upsert(vectors=[{"id": doc_id, "values": embeddings, "metadata": metadata}])
    print(f"Upserted ", len(documents), " documents to ", index_name)

def retrieve_context(query: str, index_name: str, top_k: int = 3):
    """Retrieves relevant context from Pinecone based on a query."""
    index = pc.Index(index_name)
    query_embedding = generate_embeddings([query])[0]
    search_results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True
    )
    context = "\n".join([res["metadata"]["text"] for res in search_results["matches"]])
    return context

def load_and_embed_catalog(catalog_path: str = "data/sample_catalog.json"):
    """Loads the product catalog and embeds it into Pinecone."""
    create_pinecone_index(PINECONE_INDEX_NAME)
    with open(catalog_path, "r", encoding="utf-8") as f:
        catalog_data = json.load(f)
    
    documents = []
    for item in catalog_data:
        documents.append({
            "id": str(item["product_id"]),
            "text": f"{item["name"]} - {item["description"]} Price: {item["price_inr"]} INR. Category: {item["category"]}",
            "metadata": {"text": f"{item["name"]} - {item["description"]} Price: {item["price_inr"]} INR. Category: {item["category"]}"}
        })
    upsert_documents(PINECONE_INDEX_NAME, documents)
    print("Product catalog loaded and embedded into Pinecone.")

# Example usage (will be called from agent.py or main.py)
if __name__ == "__main__":
    load_and_embed_catalog()
    query = "sabse accha phone kaun sa hai?"
    context = retrieve_context(query, PINECONE_INDEX_NAME)
    print("\nRetrieved context:", context)
