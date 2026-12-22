import numpy as np
import ollama

EMBED_MODEL = "nomic-embed-text"

# Example memories (fake birthday, just for testing)
memories = [
    "Akash's birthday is on 15 March.",
    "Akash's favourite anime is One Piece.",
    "Akash likes riding his bike on weekends.",
    "Akash is learning Gen AI in a course.",
    "Akash prefers short answers.",
]


def embed(texts: list[str]) -> np.ndarray:
    response = ollama.embed(model=EMBED_MODEL, input=texts)
    return np.array(response.embeddings)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


memory_vectors = embed(memories)
print(f"Each sentence became a list of {memory_vectors.shape[1]} numbers.")
print(f"First 5 numbers of memory 1: {memory_vectors[0][:5]}\n")

while True:
    question = input("Ask something (or q to quit): ")
    if question.strip().lower() == "q":
        break

    question_vector = embed([question])[0]

    scores = []
    for vector, memory in zip(memory_vectors, memories):
        scores.append((cosine_similarity(question_vector, vector), memory))
    scores.sort(reverse=True)

    print("Most similar memories:")
    for score, memory in scores:
        print(f"  {score:.3f}  {memory}")
    print()