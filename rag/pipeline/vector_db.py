import os
import chromadb
from google import genai
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()
from .cag import CAGLoader

class GeminiEmbeddingFunction(chromadb.EmbeddingFunction):
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found.")
        self.client = genai.Client(api_key=self.api_key)

    def __call__(self, input: chromadb.Documents) -> chromadb.Embeddings:
        """Embed a list of strings."""
        embeddings_list = []
        try:
            # text-embedding-004 is Google's standard embedding model for multiple languages
            batch_size = 50
            for i in range(0, len(input), batch_size):
                batch = input[i:i+batch_size]
                res = self.client.models.embed_content(
                    model="text-embedding-004",
                    contents=batch
                )
                if hasattr(res, "embeddings"):
                    for emb in res.embeddings:
                        embeddings_list.append(emb.values)
                elif isinstance(res, list):
                    for r in res:
                        embeddings_list.append(r.embeddings[0].values)
            return embeddings_list
        except Exception as e:
            print(f"Error generating embeddings: {e}")
            return [[] for _ in input]


class VectorDBManager:
    def __init__(self, persist_dir: str = 'chroma_db'):
        self.persist_dir = persist_dir
        # Ensure the directory exists
        os.makedirs(self.persist_dir, exist_ok=True)
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.embedding_fn = GeminiEmbeddingFunction()
        self.collection = self.client.get_or_create_collection(
            name="gujarati_pdfs",
            embedding_function=self.embedding_fn
        )

    def ingest_directory(self, pdf_dir: str = 'pdfs'):
        """Load PDFs and store them in ChromaDB"""
        print("Starting Vector DB ingestion...")
        loader = CAGLoader(pdf_directory=pdf_dir)
        
        # Load all texts
        if not os.path.exists(pdf_dir):
            os.makedirs(pdf_dir, exist_ok=True)
            print(f"Created {pdf_dir}. Please add PDFs and run ingestion again.")
            return

        pdf_files = [f for f in os.listdir(pdf_dir) if f.lower().endswith('.pdf')]
        if not pdf_files:
            print("No PDF files found to ingest.")
            return

        texts = []
        metadatas = []
        ids = []
        doc_count = 0

        for pdf_file in pdf_files:
            pdf_path = os.path.join(pdf_dir, pdf_file)
            content = loader._extract_pdf_text(pdf_path)
            if not content:
                continue

            # Chunk the content into paragraphs (rough approximation)
            paragraphs = [p.strip() for p in content.split('\n\n') if len(p.strip()) > 50]
            
            for i, para in enumerate(paragraphs):
                texts.append(para)
                metadatas.append({"source": pdf_file, "chunk_id": i})
                ids.append(f"{pdf_file}_chunk_{i}")
            doc_count += 1
            print(f"Processed {pdf_file}: {len(paragraphs)} chunks")

        # Add to ChromaDB
        if texts:
            print(f"Adding {len(texts)} chunks to ChromaDB...")
            # Batch adding to avoid large payload errors
            batch_size = 100
            for i in range(0, len(texts), batch_size):
                self.collection.upsert(
                    documents=texts[i:i+batch_size],
                    metadatas=metadatas[i:i+batch_size],
                    ids=ids[i:i+batch_size]
                )
                print(f"Upserted batch {i//batch_size + 1}/{(len(texts)-1)//batch_size + 1}")
            print("Ingestion complete!")
        else:
            print("No text found in PDFs.")


    def search(self, query: str, top_k: int = 5) -> str:
        """Search the database and return concatenated context."""
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k
            )
            
            if results and 'documents' in results and results['documents']:
                # The first item contains the results for our single query
                docs = results['documents'][0]
                return "\n\n".join(docs)
        except Exception as e:
            print(f"Search error: {e}")
        
        return ""

    def get_count(self) -> int:
        try:
            return self.collection.count()
        except:
            return 0

# Global instance
vector_db = VectorDBManager()
