import pandas as pd
from pathlib import Path

# Cria a pasta onde vamos salvar as tabelas limpas
pasta_saida = Path("dados_tratados")
pasta_saida.mkdir(parents=True, exist_ok=True)

# 1. DIMENSÃO PARTIDOS
df_partidos = pd.read_json("dados_brutos/partidos.json")
df_partidos = df_partidos[["id", "sigla", "nome"]].drop_duplicates(subset=["id"])
df_partidos.columns = ["id_partido", "sigla_partido", "nome_partido"]
df_partidos.to_csv(pasta_saida / "dim_partidos.csv", index=False, encoding="utf-8")

# 2. DIMENSÃO DEPUTADOS
df_deputados = pd.read_json("dados_brutos/deputados.json")
colunas_dep = ["id", "nome", "siglaPartido", "siglaUf", "email", "urlFoto"]
df_deputados = df_deputados[colunas_dep].drop_duplicates(subset=["id"])
df_deputados.columns = ["id_deputado", "nome", "sigla_partido", "uf", "email", "url_foto"]
df_deputados["email"] = df_deputados["email"].fillna("não informado")
df_deputados.to_csv(pasta_saida / "dim_deputados.csv", index=False, encoding="utf-8")

# 3. FATO PROPOSIÇÕES
df_prop = pd.read_json("dados_brutos/proposicoes.json")
colunas_prop = ["id", "siglaTipo", "numero", "ano", "ementa"]
df_prop = df_prop[colunas_prop].drop_duplicates(subset=["id"])
df_prop.columns = ["id_proposicao", "sigla_tipo", "numero", "ano", "ementa"]

df_prop["ementa"] = df_prop["ementa"].astype(str).str.strip()
df_prop = df_prop[df_prop["ementa"] != ""]
df_prop = df_prop[df_prop["ementa"] != "None"]
df_prop.to_csv(pasta_saida / "fato_proposicoes.csv", index=False, encoding="utf-8")

# 4. FATO VOTAÇÕES
df_vot = pd.read_json("dados_brutos/votacoes.json")
colunas_vot = ["id", "data", "siglaOrgao", "aprovacao", "descricao"]
df_vot = df_vot[colunas_vot].drop_duplicates(subset=["id"])
df_vot.columns = ["id_votacao", "data_votacao", "sigla_orgao", "aprovacao", "descricao"]

df_vot["descricao"] = df_vot["descricao"].fillna("sem descrição").astype(str).str.strip()
df_vot.to_csv(pasta_saida / "fato_votacoes.csv", index=False, encoding="utf-8")

# 5. RELATÓRIO RÁPIDO NO TERMINAL
print("=== RESUMO DA TRANSFORMAÇÃO ===")
print(f"dim_partidos:     {len(df_partidos)} registros")
print(f"dim_deputados:    {len(df_deputados)} registros")
print(f"fato_proposicoes: {len(df_prop)} registros")
print(f"fato_votacoes:    {len(df_vot)} registros")