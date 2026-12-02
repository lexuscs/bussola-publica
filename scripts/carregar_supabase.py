import os
import ssl
from urllib.parse import urlparse
import pandas as pd
import pg8000.dbapi
from dotenv import load_dotenv

# 1. Carrega a URL do banco a partir do arquivo .env
load_dotenv()
database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise ValueError("DATABASE_URL não encontrada no arquivo .env")

url = urlparse(database_url)
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

# 2. Lista de tabelas, CSVs e suas chaves primárias (para carga incremental)
tabelas = [
    ("dim_partidos", "dados_tratados/dim_partidos.csv", "id_partido"),
    ("dim_deputados", "dados_tratados/dim_deputados.csv", "id_deputado"),
    ("fato_proposicoes", "dados_tratados/fato_proposicoes.csv", "id_proposicao"),
    ("fato_votacoes", "dados_tratados/fato_votacoes.csv", "id_votacao"),
]

print("Conectando ao Supabase (carga incremental segura)...")
conn = pg8000.dbapi.connect(
    user=url.username,
    password=url.password,
    host=url.hostname,
    port=url.port or 5432,
    database=url.path.lstrip("/"),
    ssl_context=ssl_context,
)
cur = conn.cursor()

try:
    for nome_tabela, caminho_csv, chave_pk in tabelas:
        df = pd.read_csv(caminho_csv)
        df = df.astype(object).where(pd.notnull(df), None)

        colunas = ", ".join(df.columns)
        valores = [tuple(linha) for linha in df.to_numpy()]

        # Insere em lotes de 200 ignorando registros que já existem no banco
        tamanho_lote = 200
        for i in range(0, len(valores), tamanho_lote):
            lote = valores[i : i + tamanho_lote]
            placeholders_linha = "(" + ", ".join(["%s"] * len(df.columns)) + ")"
            placeholders_todos = ", ".join([placeholders_linha] * len(lote))
            valores_achatados = [item for linha in lote for item in linha]

            cur.execute(
                f"""
                INSERT INTO {nome_tabela} ({colunas})
                VALUES {placeholders_todos}
                ON CONFLICT ({chave_pk}) DO NOTHING
                """,
                valores_achatados,
            )

        print(f"OK! {nome_tabela}: {len(df)} registros verificados/carregados.")

    conn.commit()
    print("\nCarga incremental concluída com sucesso!")

except Exception as erro:
    conn.rollback()
    print(f"Erro durante a carga: {erro}")

finally:
    cur.close()
    conn.close()