from sentence_transformers import SentenceTransformer
from pgvector.psycopg import register_vector
import psycopg


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

CONNECTION_STRING = (
    "host=localhost "
    "port=5432 "
    "dbname=VectorDatabase "
    "user=postgres "
    "password=123"
)


print("A carregar o modelo de embeddings...")

model = SentenceTransformer(
    MODEL_NAME,
    local_files_only=True
)


consulta = input("\nIntroduza uma pesquisa sobre automóveis: ").strip()

if not consulta:
    print("A pesquisa não pode estar vazia.")
    raise SystemExit


vetor_consulta = model.encode(
    consulta,
    normalize_embeddings=True
)


with psycopg.connect(CONNECTION_STRING) as conn:
    register_vector(conn)

    with conn.cursor() as cur:
        cur.execute("SET LOCAL hnsw.ef_search = 80")

        cur.execute(
            """
            SELECT
                titulo,
                1 - (embedding <=> %(vetor_consulta)s) AS similaridade
            FROM documentos
            WHERE categoria = 'automoveis'
              AND idioma = 'pt'
            ORDER BY embedding <=> %(vetor_consulta)s
            LIMIT 3
            """,
            {
                "vetor_consulta": vetor_consulta
            }
        )

        resultados = cur.fetchall()


print(f'\nResultados de automóveis para: "{consulta}"\n')

if not resultados:
    print("Não foram encontrados documentos.")
else:
    for posicao, (titulo, similaridade) in enumerate(resultados, start=1):
        print(f"{posicao}. {titulo}")
        print(f"   Similaridade: {similaridade:.4f}")
        print()