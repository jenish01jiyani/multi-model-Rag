from rag.pipeline.vector_db import vector_db

res = vector_db.search('what is gpbo', top_k=5)
with open('debug.txt', 'w', encoding='utf-8') as f:
    f.write(res)
