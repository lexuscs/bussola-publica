# 🧭 Bússola Pública — Inteligência Legislativa

Pipeline de Engenharia de Dados, Inteligência Artificial (FinOps) e Automação que monitora a **API de Dados Abertos da Câmara dos Deputados**, separa sinal legislativo de ruído burocrático, traduz projetos de lei do juridiquês e entrega inteligência acionável via **Dashboard Web Executivo** e **Boletins Automáticos no Telegram**.

🔗 **Dashboard Público (PC & Mobile):** [https://lexuscs.github.io/bussola-publica/](https://lexuscs.github.io/bussola-publica/)

---

## 🎯 O Problema

A Câmara dos Deputados publica milhares de documentos todos os meses. Na janela analisada (30+ dias), foram ingeridas **7.358 proposições**, mas **91,32%** desse volume corresponde a trâmite burocrático interno (requerimentos, pareceres, ofícios e indicações). Apenas **639** eram projetos reais (`PL`, `PLP`, `PDL`) com impacto direto na sociedade.

O **Bússola Pública** resolve dois gargalos críticos:
1. **Excesso de ruído:** filtra o volume irrelevante em SQL *antes* de acionar qualquer modelo de IA.
2. **Barreira do juridiquês:** classifica tematicamente e traduz projetos complexos em resumos executivos de 2 frases, mantendo governança e custo zero.

---

## 🏗️ Arquitetura e Diagrama do Pipeline

```mermaid
flowchart LR
    A[API Dados Abertos<br/>Câmara dos Deputados] --> B[Extração & Transformação<br/>Python 3.12 + Pandas]
    B --> C[(Supabase PostgreSQL<br/>Star Schema + 9 Views Gold)]
    C --> D[Camada de IA & FinOps<br/>gemini-embedding-001<br/>gemini-3.5-flash-lite]
    D --> C
    C --> E[Exportação JSON<br/>scripts/exportar_json.py]
    E --> F[Dashboard Web Responsivo<br/>HTML + Tailwind + Plotly<br/>GitHub Pages]
    C --> G[Automação n8n<br/>Consulta SQL + JS]
    G --> H[Boletim Executivo<br/>Telegram]
```

---

## 🗄️ Modelo de Dados (Star Schema + Camada Gold)

O banco PostgreSQL no **Supabase** foi modelado em **Star Schema** com carga incremental idempotente (`ON CONFLICT DO NOTHING`) e **9 Views Analíticas (Camada Gold)** definidas em `SQL/indicadores.sql`.

### Tabelas Principais

* **`fato_proposicoes`** *(Tabela Fato — 7.358 registros)*
  * **Colunas-chave:** `id_proposicao` (PK), `sigla_tipo`, `numero`, `ano`, `ementa`, `data_apresentacao`, `tema_ia`, `score_similaridade`, `resumo_executivo`.
* **`fato_votacoes`** *(Tabela Fato — 1.862 registros)*
  * **Colunas-chave:** `id_votacao` (PK), `data_votacao`, `sigla_orgao`, `aprovacao` (boolean), `descricao`.
* **`dim_deputados`** *(Dimensão — 513 parlamentares)*
  * **Colunas-chave:** `id_deputado` (PK), `nome`, `sigla_partido` (FK), `uf`, `url_foto`.
* **`dim_partidos`** *(Dimensão)*
  * **Colunas-chave:** `id_partido` (PK), `sigla_partido`, `nome_partido`.

### Relacionamentos
* `dim_deputados.sigla_partido` → `dim_partidos.sigla_partido` *(N:1)*
* As tabelas fato (`fato_proposicoes` e `fato_votacoes`) são agregadas e cruzadas com as dimensões na camada Gold via Views SQL.

### Camada Gold (`SQL/indicadores.sql`)
Views prontas para consumo pelo Dashboard e pelo n8n:
* `vw_kpi_eficiencia_filtro` — Volume bruto vs. sinal relevante e % de redução de ruído.
* `vw_kpi_tipos_proposicao` — Ranking de siglas classificadas entre Sinal e Ruído.
* `vw_kpi_faixas_confianca_ia` — Governança de confiança semântica (Alta / Média / Baixa).
* `vw_kpi_votacoes_resumo` — Total de votações, taxa de aprovação, rejeições e janela ativa.
* `vw_kpi_votacoes_diarias` — Série temporal diária de deliberações.
* `vw_kpi_votacoes_por_orgao` — Ranking de comissões e Plenário mais ativos.
* `vw_kpi_deputados_uf` — Distribuição geográfica dos 513 deputados por estado.

> **Acesso ao Banco (Modo Leitura):** Caso deseje inspecionar os dados consolidados diretamente sem configurar credenciais locais, todos os indicadores extraídos das Views Gold estão disponíveis em [`docs/dados.json`](./docs/dados.json) e publicados no [Dashboard Executivo](https://lexuscs.github.io/bussola-publica/). *(Insira aqui o link/credencial read-only do Supabase, se optar por compartilhar diretamente).*

---

## 🧠 Decisões Técnicas e FinOps

| Decisão | Escolha Adotada | Por quê? |
| :--- | :--- | :--- |
| **Filtro pré-IA em SQL** | Isolar `PL`, `PLP` e `PDL` antes de chamar a LLM | Eliminou **91,32% de ruído** logo no banco, evitando desperdício de tokens e latência com requerimentos internos. |
| **Classificação Temática** | Embeddings (`gemini-embedding-001`) + Similaridade de Cosseno | Em vez de uma classificação "caixa-preta", gera um **score numérico auditável (0 a 1)** que permite medir confiança e governança. |
| **Tradução de Juridiquês** | `gemini-3.5-flash-lite` em lote controlado | Alta velocidade e baixíssimo consumo: **97 projetos** processados com **15.559 tokens** (~160 tokens/projeto) a **R$ 0,00** (100% Free Tier). |
| **Publicação do Dashboard** | Web App estático (`docs/index.html` + `dados.json`) no GitHub Pages | Carregamento instantâneo, layout executivo *Light Clean* responsivo (PC + Mobile), zero custo de servidor e zero exposição de chaves no frontend. |
| **Carga Incremental** | `ON CONFLICT DO NOTHING` no PostgreSQL | Garante idempotência: o pipeline pode ser reexecutado várias vezes sem duplicar registros nem reprocessar tokens já pagos. |

---

## 💬 Prompts Utilizados na Camada de IA

### 1. Classificação Semântica (`scripts/classificar_temas.py`)
Os textos das ementas são convertidos em vetores via `gemini-embedding-001` e comparados por similaridade de cosseno contra descrições de referência dos temas legislativos (ex.: *Saúde Pública*, *Economia e Tributos*, *Tecnologia e Inovação*, *Educação*, *Segurança Pública*, *Trabalho e Previdência*, *Meio Ambiente* e *Infraestrutura*).

### 2. Resumo Executivo Sem Juridiquês (`scripts/gerar_resumos.py`)
```text
Você é um analista legislativo sênior focado em comunicação executiva clara.
Leia a ementa do projeto de lei abaixo e traduza para português simples, sem juridiquês.

Regras:
- Responda em no máximo 2 frases curtas e diretas.
- Explique o que muda na prática para o cidadão ou para as empresas.
- Não repita o número do projeto nem use introduções como "Este projeto visa...".

Ementa: {ementa}
```

---

## 🤖 Automação n8n + Telegram

O workflow exportado está salvo em [`workflows/boletim_telegram_tecnologia_squad_22003.json`](./workflows/). Ele consulta os projetos mais recentes no Supabase, formata o boletim executivo em JavaScript e dispara automaticamente no Telegram.

### Evidência de Execução Bem-Sucedida
![Execução do Workflow n8n](./assets/n8n_workflow.png)

*(Evidências complementares disponíveis em `assets/n8n_code_output.png` e `assets/n8n_telegram_sucesso.png`).*

---

## 📁 Estrutura do Repositório

```text
bussola-publica/
├── assets/                     # Prints de evidência do n8n e Telegram
├── docs/                       # Dashboard Web publicado no GitHub Pages
│   ├── dados.json              # Snapshot das Views Gold gerado via Python
│   └── index.html              # Interface executiva responsiva (Tailwind + Plotly)
├── scripts/                    # Pipeline ETL, IA e exportação
│   ├── extrair_dimensoes.py
│   ├── extrair_proposicoes.py
│   ├── extrair_votacoes.py
│   ├── transformar_dados.py
│   ├── carregar_supabase.py
│   ├── classificar_temas.py
│   ├── gerar_resumos.py
│   └── exportar_json.py
├── SQL/
│   └── indicadores.sql         # DDL das 9 Views analíticas (Camada Gold)
├── workflows/                  # Fluxo n8n exportado (.json)
├── app.py                      # Versão alternativa do dashboard em Streamlit
└── README.md
```

---

## ⚙️ Como Rodar Localmente

### 1. Pré-requisitos
* Python 3.12+
* Conta no Supabase (PostgreSQL) e chave da API do Google Gemini

### 2. Configuração do Ambiente
Clone o repositório e crie um arquivo `.env` na raiz com suas credenciais:
```env
DATABASE_URL=postgresql://usuario:senha@host:5432/postgres
GEMINI_API_KEY=sua_chave_aqui
```

Instale as dependências:
```bash
pip install pandas requests pg8000 python-dotenv google-genai streamlit plotly
```

### 3. Executar o Pipeline Completo
```bash
# 1. Extração e Transformação
python scripts/extrair_dimensoes.py
python scripts/extrair_proposicoes.py
python scripts/extrair_votacoes.py
python scripts/transformar_dados.py

# 2. Carga no Supabase
python scripts/carregar_supabase.py

# 3. Camada de IA (Embeddings + Resumos)
python scripts/classificar_temas.py
python scripts/gerar_resumos.py

# 4. Exportar JSON para o Dashboard Web
python scripts/exportar_json.py
```

### 4. Visualizar o Dashboard Localmente
```bash
python -m http.server 8000 --directory docs
```
Acesse no navegador: `http://localhost:8000`