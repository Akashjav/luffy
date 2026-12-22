from memory import search_memories, all_memories, MIN_SCORE, RELATIVE_GAP

print("LUFFY's memories:")
for memory_id, text in all_memories():
    print(f"  [{memory_id}] {text}")
print()

while True:
    question = input("Ask something (or q to quit): ")
    if question.strip().lower() == "q":
        break

    results = search_memories(question, top_k=10, min_score=0.0, relative_gap=1.0)
    best = results[0][0] if results else 0

    for score, memory_id, text in results:
        use = score >= MIN_SCORE and score >= best - RELATIVE_GAP
        mark = "USE " if use else "skip"
        print(f"  {score:.3f}  [{mark}]  {text}")
    print()