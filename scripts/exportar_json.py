import json
import os
import ssl
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse
import pg8000.dbapi
from dotenv import load_dotenv

# Carrega .env da raiz do projeto
RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=RAIZ / ".env", override=True)
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL não encontrada no arquivo .env")


def serializar_valor(val):
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    return val


def consultar(cur, sql: str) -> list[dict]:
    cur.execute(sql)
    colunas = [desc[0] for desc in cur.description]
    return [
        {col: serializar_valor(val) for col, val in zip(colunas, row)}
        for row in cur.fetchall()
    ]


def main():
    url = urlparse(DATABASE_URL)
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    conn = pg8000.dbapi.connect(
        user=url.username,
        password=url.password,
        host=url.hostname,
        port=url.port or 5432,
        database=url.path.lstrip("/"),
        ssl_context=ssl_context,
    )

    try:
        cur = conn.cursor()

        dados = {
            "atualizado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "eficiencia_filtro": consultar(cur, "SELECT * FROM vw_kpi_eficiencia_filtro;"),
            "votacoes_resumo": consultar(cur, "SELECT * FROM vw_kpi_votacoes_resumo;"),
            "tipos_proposicao": consultar(cur, "SELECT * FROM vw_kpi_tipos_proposicao LIMIT 10;"),
            "temas_ia": consultar(
                cur,
                """
                SELECT tema_ia AS tema, COUNT(*) AS qtd
                FROM fato_proposicoes
                WHERE tema_ia IS NOT NULL AND tema_ia <> 'Não Classificado'
                GROUP BY tema_ia
                ORDER BY qtd DESC;
                """,
            ),
            "faixas_confianca": consultar(cur, "SELECT * FROM vw_kpi_faixas_confianca_ia;"),
            "resumos_ia": consultar(
                cur,
                """
                SELECT sigla_tipo || ' ' || numero || '/' || ano AS projeto,
                       tema_ia AS tema,
                       ROUND(score_similaridade::numeric, 3) AS confianca,
                       resumo_executivo AS resumo
                FROM fato_proposicoes
                WHERE resumo_executivo IS NOT NULL
                ORDER BY score_similaridade DESC
                LIMIT 50;
                """,
            ),
            "votacoes_diarias": consultar(cur, "SELECT * FROM vw_kpi_votacoes_diarias;"),
            "votacoes_orgaos": consultar(cur, "SELECT * FROM vw_kpi_votacoes_por_orgao LIMIT 12;"),
            "bancada_partidos": consultar(
                cur,
                """
                SELECT sigla_partido AS partido, COUNT(*) AS qtd_deputados
                FROM dim_deputados
                WHERE sigla_partido IS NOT NULL
                GROUP BY sigla_partido
                ORDER BY qtd_deputados DESC
                LIMIT 15;
                """,
            ),
            "deputados_uf": consultar(cur, "SELECT * FROM vw_kpi_deputados_uf;"),
        }

        pasta_docs = RAIZ / "docs"
        pasta_docs.mkdir(exist_ok=True)
        destino = pasta_docs / "dados.json"

        with open(destino, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)

        print(f"JSON exportado com sucesso em: {destino}")

    finally:
        conn.close()


if __name__ == "__main__":
    main()