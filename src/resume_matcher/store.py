
from qdrant_client import QdrantClient, models


class ResumeVectorStore:

    def __init__(self, path="qdrant_data"):
        self.client = QdrantClient(path=path)
        self.collection = "resume_skills"

    def reset_collection(self, vector_size):
        if self.client.collection_exists(self.collection):
            self.client.delete_collection(self.collection)

        self.client.create_collection(
            collection_name=self.collection,
            vectors_config=models.VectorParams(
                size=vector_size,
                distance=models.Distance.COSINE
            )
        )

    def add_resume_skills(self, skills, embeddings):
        points = [
            models.PointStruct(
                id=index + 1,
                vector=embedding.tolist(),
                payload={"skill": skill}
            )
            for index, (skill, embedding) in enumerate(
                zip(skills, embeddings)
            )
        ]

        self.client.upsert(
            collection_name=self.collection,
            points=points
        )

    def search(self, query_vector, limit=1):
        results = self.client.query_points(
            collection_name=self.collection,
            query=query_vector.tolist(),
            limit=limit
        )

        return results.points

    def close(self):
        self.client.close()
