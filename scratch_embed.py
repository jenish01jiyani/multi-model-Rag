import os
from google import genai
from dotenv import load_dotenv

load_dotenv()
client = genai.Client()
batch = ["paragraph 1", "paragraph 2"]
res = client.models.embed_content(
    model="text-embedding-004",
    contents=batch
)
print("Response type:", type(res))
try:
    if hasattr(res, "embeddings"):
        print("has embeddings attr!")
        print("embeddings type:", type(res.embeddings))
        print("num embeddings:", len(res.embeddings))
        print("dim:", len(res.embeddings[0].values))
    else:
        print("list?:", isinstance(res, list))
        print("len:", len(res))
except Exception as e:
    print(e)
