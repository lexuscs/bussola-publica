import requests

# 1. Endereço da API pedindo apenas 5 proposições mais recentes
url = "https://dadosabertos.camara.leg.br/api/v2/proposicoes"
parametros = {
    "itens": 5,
    "ordem": "DESC",
    "ordenarPor": "id"
}

# 2. Faz o pedido para a Câmara
resposta = requests.get(url, params=parametros)

# 3. Verifica se deu certo (código 200 = sucesso)
print("Status da conexão:", resposta.status_code)

# 4. Transforma o texto recebido em um dicionário Python e mostra na tela
dados = resposta.json()["dados"]

for projeto in dados:
    print("-" * 40)
    print(f"ID: {projeto['id']} | Tipo: {projeto['siglaTipo']} {projeto['numero']}/{projeto['ano']}")
    print(f"Ementa: {projeto['ementa']}")