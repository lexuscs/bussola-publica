import os
import ssl
import time
from urllib.parse import urlparse
import pg8000.dbapi
from dotenv import load_dotenv
from google import genai

# 1. Carrega chaves do .env
load_dotenv()
database_url = os.getenv("DATABASE_URL")
gemini_api_key = os.getenv("GEMINI_API_KEY")

if not database_url or not gemini_api_key:
    raise ValueError("Verifique se DATABASE_URL e GEMINI_API_KEY estão no arquivo .env")

# 2. Conecta no Supabase (via pg8000)
url = urlparse(database_url)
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
cur = conn.cursor()

# Busca apenas 97 projetos de lei reais (Sinal) sem resumo executivo
cur.execute("""
    SELECT id_proposicao, sigla_tipo, numero, ano, tema_ia, ementa
    FROM fato_proposicoes
    WHERE sigla_tipo IN ('PL', 'PLP', 'PDL')
      AND ementa IS NOT NULL
      AND resumo_executivo IS NULL
    LIMIT 87;
""")
proposicoes = cur.fetchall()

if not proposicoes:
    print("Nenhuma proposição pendente para resumir.")
    cur.close()
    conn.close()
    exit()

# 3. Configura cliente Gemini
client = genai.Client(api_key=gemini_api_key)
modelo_llm = "gemini-3.5-flash-lite"

total_tokens_entrada = 0
total_tokens_saida = 0

print(f"Gerando resumos executivos para {len(proposicoes)} proposições...\n")

for id_prop, tipo, num, ano, tema, ementa in proposicoes:
    prompt = (
        "Traduza a ementa legislativa abaixo para linguagem executiva clara, "
        "sem juridiquês, em no máximo 2 frases curtas. "
        "Explique direto o que muda na prática.\n\n"
        f"Ementa: {ementa}"
    )

    try:
        resposta = client.models.generate_content(
            model=modelo_llm,
            contents=prompt,
        )
        resumo = resposta.text.strip()

        if resposta.usage_metadata:
            total_tokens_entrada += resposta.usage_metadata.prompt_token_count or 0
            total_tokens_saida += resposta.usage_metadata.candidates_token_count or 0

        cur.execute(
            """
            UPDATE fato_proposicoes
            SET resumo_executivo = %s
            WHERE id_proposicao = %s;
            """,
            (resumo, id_prop),
        )
        conn.commit()  # Salva cada item na hora para não perder progresso

        print(f"[{tipo} {num}/{ano} | {tema}]")
        print(f"Resumo: {resumo}\n")
        time.sleep(2)

    except Exception as e:
        print(f"Erro temporário em [{tipo} {num}/{ano}]: {e}\n")
        time.sleep(5)

conn.commit()
cur.close()
conn.close()

total_geral = total_tokens_entrada + total_tokens_saida
print("--- Controle de Custo (Amostra de 87) ---")
print(f"Tokens de entrada: {total_tokens_entrada}")
print(f"Tokens de saída:   {total_tokens_saida}")
print(f"Total consumido:   {total_geral} tokens")
print("Resumos salvos com sucesso no Supabase!")