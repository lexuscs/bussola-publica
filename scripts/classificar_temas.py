import math
import os
import ssl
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

# 2. Lista de 97 temas de negócio (com contexto para melhorar a precisão semântica)
TEMAS = {
    "Saúde": "Saúde pública, SUS, hospitais, medicamentos, planos de saúde e vigilância sanitária",
    "Tributário": "Impostos, tributos, isenção fiscal, receita federal, arrecadação e reforma tributária",
    "Trabalho": "Direitos trabalhistas, CLT, salários, emprego, previdência social e aposentadoria",
    "Tecnologia": "Tecnologia, internet, inteligência artificial, proteção de dados, telecomunicações e inovação",
    "Meio Ambiente": "Meio ambiente, sustentabilidade, clima, desmatamento, energia renovável e saneamento",
    "Educação": "Educação, escolas, universidades, professores, bolsas de estudo e ensino público",
    "Segurança Pública": "Segurança pública, polícia, código penal, crimes, prisões e justiça criminal",
    "Economia e Empresas": "Empresas, mercado financeiro, crédito, bancos, comércio, indústria e agronegócio",
    "Infraestrutura": "Transportes, rodovias, aviação, portos, mobilidade urbana, habitação e obras públicas",
    "Direitos e Cidadania": "Direitos humanos, consumidor, assistência social, cultura, esporte e cidadania",
}

def similaridade_cosseno(v1, v2):
    produto = sum(a * b for a, b in zip(v1, v2))
    norma1 = math.sqrt(sum(a * a for a in v1))
    norma2 = math.sqrt(sum(b * b for b in v2))
    return produto / (norma1 * norma2) if norma1 and norma2 else 0.0

# 3. Conecta no Supabase (Python puro via pg8000)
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

# Busca apenas 97 projetos de lei reais (Sinal) que ainda não foram classificados
cur.execute("""
    SELECT id_proposicao, sigla_tipo, numero, ano, ementa
    FROM fato_proposicoes
    WHERE sigla_tipo IN ('PL', 'PLP', 'PDL')
      AND ementa IS NOT NULL
      AND tema_ia IS NULL
    LIMIT 87;
""")
proposicoes = cur.fetchall()

if not proposicoes:
    print("Nenhuma proposição pendente para classificar.")
    cur.close()
    conn.close()
    exit()

# 4. Gera embeddings via Gemini API (em lote: apenas 2 chamadas no total!)
client = genai.Client(api_key=gemini_api_key)
modelo_embedding = "gemini-embedding-001"

print("Gerando embeddings dos 87 temas...")
nomes_temas = list(TEMAS.keys())
descricoes_temas = list(TEMAS.values())
resp_temas = client.models.embed_content(model=modelo_embedding, contents=descricoes_temas)
vetores_temas = {
    nome: emb.values for nome, emb in zip(nomes_temas, resp_temas.embeddings)
}

print(f"Gerando embeddings de {len(proposicoes)} proposições...")
ementas = [p[4] for p in proposicoes]
resp_props = client.models.embed_content(model=modelo_embedding, contents=ementas)

# 5. Calcula similaridade de cosseno e salva no Supabase
print("\n--- Resultado da Classificação ---")
for prop, emb_prop in zip(proposicoes, resp_props.embeddings):
    id_prop, tipo, num, ano, ementa = prop
    vetor_prop = emb_prop.values

    melhor_tema = None
    melhor_score = -1.0

    for tema, vetor_tema in vetores_temas.items():
        score = similaridade_cosseno(vetor_prop, vetor_tema)
        if score > melhor_score:
            melhor_score = score
            melhor_tema = tema

    cur.execute(
        """
        UPDATE fato_proposicoes
        SET tema_ia = %s, score_similaridade = %s
        WHERE id_proposicao = %s;
        """,
        (melhor_tema, round(melhor_score, 4), id_prop),
    )
    print(f"[{tipo} {num}/{ano}] -> {melhor_tema} (score: {melhor_score:.4f})")
    print(f"   Ementa: {ementa[:100]}...\n")

conn.commit()
cur.close()
conn.close()
print("Classificação de teste salva com sucesso no Supabase!")