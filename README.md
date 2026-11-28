# 🧭 Bússola Pública — Engenharia de Dados & IA aplicada ao Legislativo

Pipeline completo de engenharia de dados, modelagem dimensional, classificação semântica, sumarização executiva e automação para monitorar proposições legislativas da Câmara dos Deputados, reduzir ruído burocrático e traduzir textos em "juridiquês" para leitura executiva.

## 🎯 O Problema e a Solução
- **Redução de ruído legislativo:** Filtragem via SQL para isolar proposições de impacto real, reduzindo **1.999** registros iniciais para **97** projetos de lei (`PL`, `PLP` e `PDL`).
- **Tradução sem "juridiquês" (Caminho B):** Classificação semântica em temas via embeddings (`gemini-embedding-001` + similaridade de cosseno) e geração de resumos executivos objetivos para **100% dos 97 projetos** usando `gemini-3.5-flash-lite`, com consumo total de **15.559 tokens** no plano gratuito.
- **Automação de alertas (Etapa 5):** Workflow no **n8n** integrado ao **Supabase (PostgreSQL)**, consolidação e formatação HTML via JavaScript (`Code`) e disparo de alerta no **Telegram** para temas críticos (ex.: `Tecnologia`).

## 🧱 Arquitetura e Stack
- **Linguagem & Dados:** Python 3.12, `pandas`, `pg8000`, `python-dotenv`, `numpy`, `requests`
- **Banco de Dados:** Supabase (PostgreSQL) — modelagem Star Schema (`dim_partidos`, `dim_deputados`, `fato_proposicoes` e `fato_votacoes`)
- **IA Generativa:** Google GenAI SDK (`google-genai`) — `gemini-embedding-001` e `gemini-3.5-flash-lite`
- **Automação:** n8n (`workflows/boletim_telegram_tecnologia_squad_22003.json`)

## 📁 Estrutura do Repositório
```text
bussola-publica/
├── assets/
│   ├── n8n_code_output.png
│   └── n8n_workflow.png
|   |__ n8n_telegram_sucesso.png
├── scripts/
│   ├── teste_api.py
│   ├── extrair_dimensoes.py
│   ├── extrair_proposicoes.py
│   ├── extrair_votacoes.py
│   ├── transformar_dados.py
│   ├── carregar_supabase.py
│   ├── classificar_temas.py
│   └── gerar_resumos.py
├── workflows/
│   └── boletim_telegram_tecnologia_squad_22003.json
├── .gitignore
├── README.md
└── requirements.txt



Clonar e preparar o ambiente:

Bash
git clone [https://github.com/lexuscs/bussola-publica.git](https://github.com/lexuscs/bussola-publica.git)
cd bussola-publica
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Configurar credenciais (.env):
Crie um arquivo .env na raiz (ignorado pelo Git) com suas chaves:

Snippet de código
GEMINI_API_KEY=sua_chave_aqui
DATABASE_URL=postgresql://usuario:senha@host:porta/postgres
Rodar o pipeline (ETL + IA):
Execute os scripts da pasta scripts/ na sequência: extração (extrair_*.py) → transformação (transformar_dados.py) → carga (carregar_supabase.py) → IA (classificar_temas.py e gerar_resumos.py).

Rodar a automação (n8n):
Suba o n8n localmente ($env:NODE_OPTIONS="--dns-result-order=ipv4first"; n8n), importe workflows/boletim_telegram_tecnologia_squad_22003.json, conecte suas credenciais do Supabase e do Telegram e execute o fluxo.

📸 Evidências e Resultados
Fluxo completo no n8n (Trigger → Postgres → Code → Telegram):

Consolidação e formatação HTML no nó Code