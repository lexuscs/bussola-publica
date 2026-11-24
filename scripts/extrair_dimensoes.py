import requests
import json
from pathlib import Path

def baixar_endpoint(url_inicial, nome_arquivo):
    url = url_inicial
    parametros = {"itens": 100, "ordem": "ASC"}
    todos_os_dados = []
    pagina = 1

    print(f"\nIniciando extração de {nome_arquivo}...")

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

            proxima_url = None
            for link in conteudo.get("links", []):
                if link["rel"] == "next":
                    proxima_url = link["href"]
                    break

            url = proxima_url
            pagina += 1

        except requests.exceptions.RequestException as erro:
            print(f"Erro na página {pagina}: {erro}")
            break

    caminho = Path(f"dados_brutos/{nome_arquivo}.json")
    caminho.parent.mkdir(parents=True, exist_ok=True)

    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(todos_os_dados, arquivo, ensure_ascii=False, indent=2)

    print(f"Concluído! {len(todos_os_dados)} registros salvos em {caminho}.")

# Executa a extração das duas dimensões
baixar_endpoint("https://dadosabertos.camara.leg.br/api/v2/deputados", "deputados")
baixar_endpoint("https://dadosabertos.camara.leg.br/api/v2/partidos", "partidos")