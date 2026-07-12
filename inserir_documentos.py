from sentence_transformers import SentenceTransformer
from pgvector.psycopg import register_vector
import psycopg


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

print("A carregar o modelo de embeddings...")
model = SentenceTransformer(MODEL_NAME)


documentos = [
    (
        "Consumo automóvel",
        "Um automóvel com motor pequeno pode reduzir o consumo diário.",
        "automoveis"
    ),
    (
        "Carro económico",
        "Este carro é adequado para deslocações económicas entre casa e trabalho.",
        "automoveis"
    ),
    (
        "Viagem de verão",
        "Uma ilha tropical é uma opção popular para férias de verão.",
        "viagens"
    ),
    (
        "Pesquisa semântica",
        "Embeddings permitem recuperar documentos relacionados pelo significado.",
        "bases_dados"
    ),
]


CONNECTION_STRING = (
    "host=localhost "
    "port=5432 "
    "dbname=VectorDatabase "
    "user=postgres "
    "password=123"
)


with psycopg.connect(CONNECTION_STRING) as conn:
    register_vector(conn)

    with conn.cursor() as cur:
        for titulo, conteudo, categoria in documentos:
            embedding = model.encode(
                conteudo,
                normalize_embeddings=True
            )

            cur.execute(
                """
                INSERT INTO documentos
                    (titulo, conteudo, categoria, modelo, embedding)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    titulo,
                    conteudo,
                    categoria,
                    MODEL_NAME,
                    embedding
                )
            )

            print(f"Documento inserido: {titulo}")

    conn.commit()


print("Documentos e embeddings inseridos com sucesso.")