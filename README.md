# DemonstraÃ§Ã£o de pesquisa semÃ¢ntica com PostgreSQL e pgvector

Componente prÃ¡tica do artigo **â€œVector Databases â€“ An Overviewâ€**, realizado por Tiago Filipe Barros Soares para a unidade curricular Tecnologias de OrganizaÃ§Ã£o de Dados.

O projeto demonstra, num conjunto pequeno e controlado, como:

- armazenar embeddings no PostgreSQL;
- pesquisar documentos por similaridade semÃ¢ntica;
- combinar pesquisa vetorial com filtros relacionais;
- criar um Ã­ndice aproximado HNSW;
- implementar pesquisa lexical portuguesa com `tsvector` e GIN;
- observar diferenÃ§as entre recuperaÃ§Ã£o semÃ¢ntica e correspondÃªncia lexical.

Esta implementaÃ§Ã£o Ã© uma prova de conceito didÃ¡tica. Os quatro documentos permitem confirmar o fluxo funcional, mas nÃ£o constituem um benchmark de desempenho.

## Arquitetura da demonstraÃ§Ã£o

```mermaid
flowchart TD
    A["Documentos e metadados"] --> B["Sentence Transformer"]
    B --> C["Embedding com 384 dimensÃµes"]
    C --> D["PostgreSQL e pgvector"]
    D --> E["Pesquisa semÃ¢ntica, filtros e pesquisa lexical"]
```

O mesmo modelo tem de ser utilizado na indexaÃ§Ã£o dos documentos e na transformaÃ§Ã£o da consulta. Misturar embeddings produzidos por modelos diferentes torna as comparaÃ§Ãµes invÃ¡lidas, mesmo que os vetores tenham a mesma dimensÃ£o.

## Tecnologias utilizadas

| Componente | VersÃ£o utilizada |
|---|---:|
| Sistema operativo | Windows 10/11, compilaÃ§Ã£o `10.0.26200.8737` |
| Python | 3.10.11 |
| pgvector, extensÃ£o PostgreSQL | 0.8.5 |
| sentence-transformers | 5.6.0 |
| pgvector para Python | 0.5.0 |
| psycopg | 3.3.4 |
| Modelo | `sentence-transformers/all-MiniLM-L6-v2` |
| DimensÃ£o dos embeddings | 384 |
| MÃ©trica | DistÃ¢ncia do cosseno |

O caminho usado durante a compilaÃ§Ã£o foi `C:\Program Files\PostgreSQL\16`. Se estiver instalada outra versÃ£o do PostgreSQL, o valor de `PGROOT` deve ser ajustado. O nome apresentado pelo pgAdmin para uma ligaÃ§Ã£o Ã© apenas um rÃ³tulo; a versÃ£o efetiva do servidor deve ser confirmada com `SELECT version();`.

## Estrutura do projeto

```text
vector-database-demo/
â”œâ”€â”€ README.md
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ .env.example
â”œâ”€â”€ .gitignore
â”œâ”€â”€ sql/
â”‚   â”œâ”€â”€ 01_schema.sql
â”‚   â”œâ”€â”€ 02_hnsw.sql
â”‚   â”œâ”€â”€ 03_pesquisa_lexical.sql
â”‚   â””â”€â”€ 04_verificacao.sql
â”œâ”€â”€ src/
â”‚   â”œâ”€â”€ db.py
â”‚   â”œâ”€â”€ inserir_documentos.py
â”‚   â”œâ”€â”€ pesquisar_documentos.py
â”‚   â””â”€â”€ pesquisar_automoveis.py
â””â”€â”€ docs/images/
```

## 1. PrÃ©-requisitos

Ã‰ necessÃ¡rio instalar:

1. PostgreSQL e pgAdmin;
2. Git para Windows;
3. Python 3.10 ou superior compatÃ­vel com as dependÃªncias;
4. Visual Studio 2022 Community ou Build Tools;
5. carga de trabalho **Desenvolvimento para desktop com C++**;
6. ferramentas MSVC v143 e um Windows SDK.

![Componentes C++ selecionados no Visual Studio Installer](docs/images/01_cpp_toolchain.png)

## 2. Instalar o pgvector no Windows

### 2.1. Erro que motivou a instalaÃ§Ã£o

O comando seguinte foi inicialmente executado no pgAdmin:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

O PostgreSQL devolveu uma mensagem equivalente a:

```text
extension "vector" is not available
Could not open extension control file
C:/Program Files/PostgreSQL/16/share/extension/vector.control
```

O erro nÃ£o indica um problema de sintaxe SQL. Significa que o servidor PostgreSQL ainda nÃ£o possui os ficheiros binÃ¡rios e de controlo da extensÃ£o.

### 2.2. Abrir a consola de compilaÃ§Ã£o correta

Abrir, como administrador:

```text
x64 Native Tools Command Prompt for VS 2022
```

Confirmar a disponibilidade das ferramentas:

```cmd
where nmake
where cl
```

Se `nmake` nÃ£o for reconhecido, a consola comum do Windows foi utilizada ou os componentes C++ ainda nÃ£o foram instalados. Se `vcvarsall.bat` estiver em falta, modificar a instalaÃ§Ã£o do Visual Studio e adicionar **Desenvolvimento para desktop com C++**.

### 2.3. Descarregar, compilar e instalar

```cmd
set "PGROOT=C:\Program Files\PostgreSQL\16"
cd %TEMP%
git clone --branch v0.8.5 https://github.com/pgvector/pgvector.git
cd pgvector
nmake /F Makefile.win
nmake /F Makefile.win install
```

O Ãºltimo comando copia, entre outros, os ficheiros:

```text
C:\Program Files\PostgreSQL\16\lib\vector.dll
C:\Program Files\PostgreSQL\16\share\extension\vector.control
```

![CompilaÃ§Ã£o e instalaÃ§Ã£o do pgvector](docs/images/02_pgvector_build.png)

### 2.4. Ativar a extensÃ£o

Na base de dados `VectorDatabase`, executar:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

![ExtensÃ£o vector criada com sucesso](docs/images/03_extension_created.png)

Confirmar a versÃ£o:

```sql
SELECT extname, extversion
FROM pg_extension
WHERE extname = 'vector';
```

## 3. Criar a estrutura relacional e vetorial

Executar `sql/01_schema.sql` no Query Tool do pgAdmin:

```sql
CREATE TABLE IF NOT EXISTS documentos (
    id          BIGSERIAL PRIMARY KEY,
    titulo      TEXT NOT NULL,
    conteudo    TEXT NOT NULL,
    categoria   TEXT NOT NULL,
    idioma      VARCHAR(5) NOT NULL DEFAULT 'pt',
    modelo      TEXT NOT NULL,
    embedding   VECTOR(384) NOT NULL,
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

A coluna `modelo` permite identificar o espaÃ§o vetorial utilizado. A dimensÃ£o `384` corresponde ao modelo `all-MiniLM-L6-v2` e nÃ£o deve ser alterada sem mudar tambÃ©m o modelo e regenerar os embeddings.

![Tabela documentos criada no PostgreSQL](docs/images/04_table_created.png)

## 4. Preparar o ambiente Python

Confirmar a versÃ£o:

```cmd
py --version
```

### 4.1. Evitar caminhos demasiado longos

A primeira tentativa criou `.venv` dentro de uma pasta acadÃ©mica com um caminho extenso. A instalaÃ§Ã£o do PyTorch falhou com:

```text
[WinError 206] O nome de ficheiro ou a extensÃ£o Ã© demasiado longo
```

A soluÃ§Ã£o foi criar o ambiente virtual num caminho curto:

```cmd
py -m venv "%USERPROFILE%\vectorDb_env"
```

Instalar as dependÃªncias:

```cmd
"%USERPROFILE%\vectorDb_env\Scripts\python.exe" -m pip install --upgrade pip
"%USERPROFILE%\vectorDb_env\Scripts\python.exe" -m pip install -r requirements.txt
```

Confirmar os mÃ³dulos:

```cmd
"%USERPROFILE%\vectorDb_env\Scripts\python.exe" -c "import torch; import psycopg; import pgvector; import sentence_transformers; print('DependÃªncias instaladas com sucesso')"
```

O ambiente virtual contÃ©m dependÃªncias e pode ser recriado. Os ficheiros `.py` devem permanecer na pasta do projeto, nÃ£o dentro de `vectorDb_env`.

## 5. Configurar a ligaÃ§Ã£o sem expor credenciais

NÃ£o guardar a palavra-passe no cÃ³digo nem no repositÃ³rio. Numa consola `cmd`, definir:

```cmd
set PGHOST=localhost
set PGPORT=5432
set PGDATABASE=VectorDatabase
set PGUSER=postgres
set PGPASSWORD=<PASSWORD_LOCAL>
```

O ficheiro `.env.example` serve apenas de referÃªncia. O ficheiro `.env` real estÃ¡ excluÃ­do pelo `.gitignore`.

## 6. Gerar e inserir os embeddings

Executar a partir da raiz do projeto:

```cmd
"%USERPROFILE%\vectorDb_env\Scripts\python.exe" src\inserir_documentos.py --reset
```

O argumento `--reset` limpa a tabela antes da inserÃ§Ã£o, evitando duplicados ao repetir a demonstraÃ§Ã£o.

O programa:

1. carrega `all-MiniLM-L6-v2`;
2. gera um embedding normalizado para cada conteÃºdo;
3. regista o tipo vetorial na ligaÃ§Ã£o com `register_vector(conn)`;
4. insere texto, metadados, modelo e vetor numa Ãºnica transaÃ§Ã£o.

![InserÃ§Ã£o dos documentos e embeddings](docs/images/10_insert_success.png)

Na primeira execuÃ§Ã£o, o modelo Ã© descarregado do Hugging Face Hub. O aviso sobre pedidos nÃ£o autenticados nÃ£o impede o uso de um modelo pÃºblico. Uma interrupÃ§Ã£o `RemoteProtocolError` ocorrida durante o download foi resolvida repetindo a execuÃ§Ã£o, que reutilizou os ficheiros jÃ¡ presentes na cache. Para ligaÃ§Ãµes lentas, podem ser definidos:

```cmd
set HF_HUB_ETAG_TIMEOUT=120
set HF_HUB_DOWNLOAD_TIMEOUT=120
set HF_HUB_DISABLE_XET=1
```

Confirmar os dados:

```sql
SELECT
    id,
    titulo,
    categoria,
    modelo,
    vector_dims(embedding) AS dimensoes
FROM documentos
ORDER BY id;
```

![Quatro documentos com embeddings de 384 dimensÃµes](docs/images/05_embeddings_384.png)

## 7. Executar pesquisa semÃ¢ntica

```cmd
"%USERPROFILE%\vectorDb_env\Scripts\python.exe" src\pesquisar_documentos.py
```

A consulta Ã© convertida com o mesmo modelo. No pgvector, `<=>` calcula distÃ¢ncia do cosseno; a demonstraÃ§Ã£o apresenta `1 - distÃ¢ncia` como similaridade:

```sql
SELECT
    id,
    titulo,
    conteudo,
    categoria,
    1 - (embedding <=> %(vetor_consulta)s) AS similaridade
FROM documentos
WHERE idioma = 'pt'
ORDER BY embedding <=> %(vetor_consulta)s
LIMIT 5;
```

### 7.1. Consulta sobre veÃ­culo econÃ³mico

```text
Quero um veÃ­culo que gaste pouco nas viagens para o trabalho
```

| PosiÃ§Ã£o | Documento | Categoria | Similaridade |
|---:|---|---|---:|
| 1 | Carro econÃ³mico | automoveis | 0,5897 |
| 2 | Viagem de verÃ£o | viagens | 0,5528 |
| 3 | Consumo automÃ³vel | automoveis | 0,5228 |
| 4 | Pesquisa semÃ¢ntica | bases_dados | 0,2499 |

![Resultado da pesquisa semÃ¢ntica sobre automÃ³veis](docs/images/11_semantic_vehicle.png)

### 7.2. Consulta sobre fÃ©rias

```text
Procuro um destino quente para passar fÃ©rias
```

| PosiÃ§Ã£o | Documento | Categoria | Similaridade |
|---:|---|---|---:|
| 1 | Viagem de verÃ£o | viagens | 0,5370 |
| 2 | Consumo automÃ³vel | automoveis | 0,5329 |
| 3 | Carro econÃ³mico | automoveis | 0,5015 |
| 4 | Pesquisa semÃ¢ntica | bases_dados | 0,2620 |

![Resultado da pesquisa semÃ¢ntica sobre fÃ©rias](docs/images/12_semantic_travel.png)

Nas duas consultas, o primeiro resultado foi coerente com a intenÃ§Ã£o. Contudo, os resultados seguintes mostram ruÃ­do: documentos de automÃ³veis obtiveram pontuaÃ§Ãµes elevadas na consulta sobre fÃ©rias. Isto nÃ£o deve ser escondido. O modelo estÃ¡ identificado como inglÃªs na respetiva ficha e foi aplicado a texto portuguÃªs; alÃ©m disso, a coleÃ§Ã£o tem apenas quatro exemplos. Um modelo multilingue, mais dados e um conjunto de avaliaÃ§Ã£o anotado sÃ£o extensÃµes recomendadas.

As pontuaÃ§Ãµes sÃ£o relativas a este modelo e a estes dados. NÃ£o representam limiares universais de relevÃ¢ncia.

## 8. Criar e configurar o Ã­ndice HNSW

Executar `sql/02_hnsw.sql`:

```sql
CREATE INDEX IF NOT EXISTS documentos_embedding_hnsw
    ON documentos
    USING hnsw (embedding vector_cosine_ops);

ANALYZE documentos;

SET hnsw.ef_search = 80;
```

![Ãndice HNSW criado](docs/images/06_hnsw_index.png)

O valor predefinido de `hnsw.ef_search` Ã© 40 no pgvector 0.8.5. Um valor superior analisa mais candidatos, podendo melhorar recall Ã  custa de latÃªncia. O `SET` Ã© especÃ­fico da sessÃ£o. Nos programas Python foi usado:

```python
cur.execute("SET LOCAL hnsw.ef_search = 80")
```

![ConfirmaÃ§Ã£o de hnsw.ef_search igual a 80](docs/images/07_hnsw_ef_search.png)

Com quatro documentos, o planeador pode preferir uma pesquisa sequencial. Os tempos apresentados pelo pgAdmin nÃ£o demonstram vantagem do HNSW e nÃ£o devem ser usados como benchmark.

## 9. Combinar similaridade e metadados

```cmd
"%USERPROFILE%\vectorDb_env\Scripts\python.exe" src\pesquisar_automoveis.py
```

Consulta utilizada:

```text
Quero um veÃ­culo econÃ³mico para ir trabalhar
```

| PosiÃ§Ã£o | Documento | Similaridade |
|---:|---|---:|
| 1 | Carro econÃ³mico | 0,6935 |
| 2 | Consumo automÃ³vel | 0,6139 |

![Pesquisa semÃ¢ntica filtrada pela categoria automoveis](docs/images/13_filtered_vehicle.png)

O filtro eliminou as categorias `viagens` e `bases_dados`, demonstrando a integraÃ§Ã£o entre pesquisa vetorial e condiÃ§Ãµes relacionais convencionais.

## 10. Implementar pesquisa lexical portuguesa

Executar `sql/03_pesquisa_lexical.sql`. A coluna gerada mantÃ©m automaticamente a representaÃ§Ã£o textual de `titulo` e `conteudo`:

```sql
ALTER TABLE documentos
ADD COLUMN IF NOT EXISTS pesquisa_texto tsvector
GENERATED ALWAYS AS (
    to_tsvector(
        'portuguese',
        coalesce(titulo, '') || ' ' || coalesce(conteudo, '')
    )
) STORED;

CREATE INDEX IF NOT EXISTS documentos_texto_gin
    ON documentos
    USING gin (pesquisa_texto);
```

![Ãndice GIN e coluna de pesquisa lexical](docs/images/08_lexical_index.png)

Pesquisa executada:

```sql
SELECT
    titulo,
    ts_rank(
        pesquisa_texto,
        plainto_tsquery('portuguese', 'carro econÃ³mico')
    ) AS lexical
FROM documentos
WHERE pesquisa_texto @@
      plainto_tsquery('portuguese', 'carro econÃ³mico')
ORDER BY lexical DESC;
```

Resultado observado:

| Documento | PontuaÃ§Ã£o lexical |
|---|---:|
| Carro econÃ³mico | 0,30970967 |

![Resultado da pesquisa lexical](docs/images/09_lexical_result.png)

A pesquisa lexical encontrou apenas o documento que contÃ©m os lexemas correspondentes aos dois termos. A pesquisa semÃ¢ntica, pelo contrÃ¡rio, tambÃ©m recuperou â€œConsumo automÃ³velâ€. Os mÃ©todos sÃ£o complementares: a pesquisa lexical Ã© forte em termos exatos, enquanto a vetorial procura proximidade no espaÃ§o de embeddings. Uma pesquisa hÃ­brida completa exigiria uma regra explÃ­cita de fusÃ£o, como Reciprocal Rank Fusion, que nÃ£o foi implementada nesta prova de conceito.

## 11. Dificuldades encontradas e soluÃ§Ãµes

| Problema | Causa | SoluÃ§Ã£o aplicada |
|---|---|---|
| `extension "vector" is not available` | pgvector nÃ£o estava instalado no servidor | Compilar e instalar pgvector 0.8.5 para a instalaÃ§Ã£o PostgreSQL correta |
| `nmake` nÃ£o reconhecido | Consola normal ou toolchain C++ ausente | Instalar MSVC v143 e usar x64 Native Tools Command Prompt |
| `vcvarsall.bat` em falta | Componentes C++ incompletos | Modificar o Visual Studio e instalar Desenvolvimento para desktop com C++ |
| `WinError 206` | Caminho do ambiente Python demasiado longo | Criar `%USERPROFILE%\vectorDb_env` |
| `syntax error at or near "from"` no pgAdmin | CÃ³digo Python executado como SQL | Executar os ficheiros `.py` com o interpretador Python |
| `RemoteProtocolError` no Hugging Face | InterrupÃ§Ã£o de rede durante o download | Repetir a execuÃ§Ã£o e aumentar timeouts; a cache preservou os ficheiros jÃ¡ obtidos |
| `SELECT` sem linhas | O programa falhou antes de chegar aos `INSERT` | Corrigir o download e executar novamente a inserÃ§Ã£o |
| Resultados secundÃ¡rios pouco coerentes | Modelo orientado para inglÃªs e corpus muito pequeno | Assumir como limitaÃ§Ã£o; sugerir modelo multilingue e avaliaÃ§Ã£o maior |

## 12. LimitaÃ§Ãµes

- Apenas quatro documentos e trÃªs consultas observadas;
- ausÃªncia de anotaÃ§Ãµes formais de relevÃ¢ncia;
- ausÃªncia de mediÃ§Ãµes repetidas de latÃªncia, throughput ou recall;
- modelo `all-MiniLM-L6-v2` orientado para inglÃªs, aplicado a portuguÃªs;
- HNSW criado, mas nÃ£o avaliado numa escala que justifique conclusÃµes de desempenho;
- comparaÃ§Ã£o lexical/vetorial lado a lado, sem fusÃ£o hÃ­brida implementada;
- ausÃªncia de controlo de acesso, API e interface grÃ¡fica, por se tratar de uma prova de conceito local.

## 13. Trabalho futuro

1. Usar um modelo multilingue de 384 dimensÃµes e regenerar todos os vetores;
2. aumentar a coleÃ§Ã£o para centenas ou milhares de documentos;
3. definir consultas e relevÃ¢ncia esperada antes dos testes;
4. comparar pesquisa exata, HNSW e IVFFlat atravÃ©s de recall@k e latÃªncia p50/p95;
5. testar filtros com diferentes seletividades;
6. implementar pesquisa hÃ­brida com fusÃ£o de rankings;
7. adicionar uma pequena API ou interface web;
8. gerir credenciais num cofre ou configuraÃ§Ã£o segura em produÃ§Ã£o.

## ReferÃªncias essenciais

- [pgvector](https://github.com/pgvector/pgvector)
- [pgvector-python](https://github.com/pgvector/pgvector-python)
- [Modelo all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
- [Sentence Transformers](https://www.sbert.net/)
- [PostgreSQL 16 â€” Full Text Search](https://www.postgresql.org/docs/16/textsearch.html)
- [HNSW â€” Malkov e Yashunin](https://doi.org/10.1109/TPAMI.2018.2889473)

## Nota de seguranÃ§a

As capturas originais e o cÃ³digo inicial continham uma palavra-passe local simples. Essa credencial foi removida dos ficheiros entregues. Se o projeto for publicado, a palavra-passe deve ser alterada e nunca incluÃ­da no histÃ³rico Git.