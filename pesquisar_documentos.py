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

# O modelo já está descarregado e será carregado da cache local
model = SentenceTransformer(
    MODEL_NAME,
    local_files_only=True
)


consulta = input("\nIntroduza a pesquisa semântica: ").strip()

if not consulta:
    print("A pesquisa não pode estar vazia.")
    raise SystemExit


# A consulta é convertida num vetor com as mesmas 384 dimensões
vetor_consulta = model.encode(
    consulta,
    normalize_embeddings=True
)


with psycopg.connect(CONNECTION_STRING) as conn:
    register_vector(conn)

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                id,
                titulo,
                conteudo,
                categoria,
                1 - (embedding <=> %(vetor_consulta)s) AS similaridade
            FROM documentos
            WHERE idioma = 'pt'
            ORDER BY embedding <=> %(vetor_consulta)s
            LIMIT 5
            """,
            {
                "vetor_consulta": vetor_consulta
            }
        )

        resultados = cur.fetchall()


print(f"\nResultados para: \"{consulta}\"\n")

if not resultados:
    print("Não foram encontrados documentos.")
else:
    for posicao, resultado in enumerate(resultados, start=1):
        id_documento, titulo, conteudo, categoria, similaridade = resultado

        print(f"{posicao}. {titulo}")
        print(f"   ID: {id_documento}")
        print(f"   Categoria: {categoria}")
        print(f"   Similaridade: {similaridade:.4f}")
        print(f"   Conteúdo: {conteudo}")
        print()