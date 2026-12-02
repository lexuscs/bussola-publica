import requests
import json
from datetime import datetime, timedelta
from pathlib import Path

# 1. Define o intervalo de datas (últimos 32 dias para garantir cobertura >= 30 dias)
hoje = datetime.now()
trinta_dias_atras = hoje - timedelta(days=32)

data_fim = hoje.strftime("%Y-%m-%d")
data_inicio = trinta_dias_atras.strftime("%Y-%m-%d")

url = "https://dadosabertos.camara.leg.br/api/v2/proposicoes"
parametros = {
    "dataApresentacaoInicio": data_inicio,
    "dataApresentacaoFim": data_fim,
    "itens": 100,  # Máximo permitido por página
    "ordem": "ASC",
    "ordenarPor": "id"
}

todos_os_dados = []
pagina = 1

print(f"Buscando proposições de {data_inicio} até {data_fim}...")

# 2. Loop de paginação
while url:
    try:
        print(f"Baixando página {pagina}...")
        if pagina == 1:
            resposta = requests.get(url, params=parametros, timeout=15)
        else:
            resposta = requests.get(url, timeout=15)

        resposta.raise_for_status()
        conteudo = resposta.json()

        todos_os_dados.extend(conteudo["dados"])

        # Procura o link da próxima página ('next')
        proxima_url = None
        for link in conteudo.get("links", []):
            if link["rel"] == "next":
                proxima_url = link["href"]
                break

        url = proxima_url
        pagina += 1

    except requests.exceptions.RequestException as erro:
        print(f"Erro ao acessar a API na página {pagina}: {erro}")
        break

# 3. Salva o JSON bruto na pasta dados_brutos
caminho_arquivo = Path("dados_brutos/proposicoes.json")
caminho_arquivo.parent.mkdir(parents=True, exist_ok=True)

with open(caminho_arquivo, "w", encoding="utf-8") as arquivo:
    json.dump(todos_os_dados, arquivo, ensure_ascii=False, indent=2)

print(f"Concluído! Total de {len(todos_os_dados)} proposições salvas em {caminho_arquivo}.")