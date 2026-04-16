from rag.pipeline.generate_cag import generate_answer_cag

ans, sugg, rel, mod = generate_answer_cag("what is gpbo")
print("Model:", mod)
print("Answer:", ans.encode('utf-8'))
