from rag.pipeline.vector_db import vector_db

res_en = vector_db.search("what is gpbo", top_k=2)
res_gu = vector_db.search("GPBO શું છે?", top_k=2)
print("English query returned len:", len(res_en))
print("Gujarati query returned len:", len(res_gu))
if res_en == res_gu:
    print("Queries returned the SAME chunks.")
else:
    print("Queries returned DIFFERENT chunks.")
