CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documentos (
    id          BIGSERIAL PRIMARY KEY,
    titulo      TEXT NOT NULL,
    conteudo    TEXT NOT NULL,
    categoria   TEXT NOT NULL,
    idioma      VARCHAR(5) NOT NULL DEFAULT 'pt',
    modelo      TEXT NOT NULL,
    embedding   VECTOR(384) NOT NULL,
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX documentos_categoria_idx
    ON documentos (categoria);

SELECT
    id,
    titulo,
    categoria,
    modelo,
    vector_dims(embedding) AS dimensoes
FROM documentos
ORDER BY id;	

CREATE INDEX IF NOT EXISTS documentos_embedding_hnsw
    ON documentos
    USING hnsw (embedding vector_cosine_ops);

ANALYZE documentos;

SELECT
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename = 'documentos';

SET hnsw.ef_search = 80;

SHOW hnsw.ef_search;

ALTER TABLE documentos
ADD COLUMN IF NOT EXISTS pesquisa_texto tsvector
GENERATED ALWAYS AS (
    to_tsvector(
        'portuguese',
        coalesce(titulo, '') || ' ' || coalesce(conteudo, '')
    )
) STORED;

SELECT
    titulo,
    pesquisa_texto
FROM documentos
ORDER BY id;

CREATE INDEX IF NOT EXISTS documentos_texto_gin
    ON documentos
    USING gin (pesquisa_texto);

ANALYZE documentos;

SELECT
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename = 'documentos';

SELECT
    titulo,
    ts_rank(
        pesquisa_texto,
        plainto_tsquery('portuguese', 'carro económico')
    ) AS lexical
FROM documentos
WHERE pesquisa_texto @@
      plainto_tsquery('portuguese', 'carro económico')
ORDER BY lexical DESC;
