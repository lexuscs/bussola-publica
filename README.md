# 🧭 Bússola Pública — Engenharia de Dados & IA aplicada ao Legislativo

Pipeline completo de Engenharia de Dados, modelagem dimensional, classificação semântica, sumarização executiva e automação para monitorar proposições e votações da Câmara dos Deputados (janela dos últimos 30+ dias), reduzir ruído burocrático e traduzir textos em "juridiquês" para alertas objetivos no Telegram.

---

## 🎯 O Problema e a Solução

A API da Câmara dos Deputados gera milhares de registros burocráticos por mês (requerimentos, ofícios, emendas) com ementas técnicas de difícil acompanhamento. O **Bússola Pública** resolve isso em 4 frentes com **custo zero**:

- **Redução de ruído legislativo (SQL):** De **7.358 proposições brutas** ingeridas na janela de 30+ dias, o filtro isola **639 projetos de lei reais** (`PL`, `PLP` e `PDL`), eliminando **91,32% do ruído** antes da camada de IA.
- **Monitoramento de votações:** Ingestão de **1.862 votações** no período (taxa de aprovação de **98,17%**).
- **Tradução sem "juridiquês" (IA Generativa):** Classificação semântica via embeddings (`gemini-embedding-001` + similaridade de cosseno) e resumos executivos via `gemini-3.5-flash-lite` em lote controlado (**97 projetos processados**, consumindo apenas **15.559 tokens totais** no tier gratuito).
- **Automação de alertas (n8n + Telegram):** Workflow conectado ao Supabase que filtra projetos por tema crítico (ex.: `Tecnologia`), formata o boletim em HTML e dispara alertas automáticos no Telegram.

---

## 🗺️ Arquitetura do Pipeline

```mermaid
flowchart LR
    A[API Câmara dos Deputados] -->|Python: requests| B[(JSON Bruto\ndados_brutos/)]
    B -->|Python: pandas| C[(CSV Tratado\ndados_tratados/)]
    C -->|pg8000\nON CONFLICT DO NOTHING| D[(Supabase PostgreSQL\nStar Schema)]
    D -->|gemini-embedding-001\nSimilaridade de Cosseno| E[Classificação de Temas\ntema_ia + score]
    E -->|gemini-3.5-flash-lite| F[Resumo Executivo\nresumo_executivo]
    F -->|UPDATE| D
    D -->|SQL Views| G[Camada Gold\n5 Views de KPIs]
    D -->|Query SQL\ntema_ia = Tecnologia| H[n8n Workflow\nCode JS -> HTML]
    H -->|Bot API\nIPv4 First| I[Alerta no Telegram]
```

### Stack Tecnológica
- **Linguagem & ETL:** Python 3.12 (`requests`, `pandas`, `pg8000`, `python-dotenv`, `numpy`)
- **Banco de Dados:** Supabase (PostgreSQL) — acesso modo leitura: `[INSIRA_AQUI_O_LINK_MODO_LEITURA_DO_SUPABASE]`
- **IA Generativa:** Google GenAI SDK (`google-genai`) — `gemini-embedding-001` e `gemini-3.5-flash-lite`
- **Automação:** n8n (`workflows/boletim_telegram_tecnologia_squad_22003.json`) + Telegram Bot API

---

## 🗄️ Modelo de Dados (Star Schema + Camada Gold)

### Tabelas Base
- **`dim_partidos`**: `id_partido` (PK, integer), `sigla_partido` (text), `nome_partido` (text)
- **`dim_deputados`**: `id_deputado` (PK, integer), `nome` (text), `sigla_partido` (FK → `dim_partidos.sigla_partido`), `uf` (text), `email` (text), `url_foto` (text)
- **`fato_proposicoes`**: `id_proposicao` (PK, integer), `sigla_tipo` (text), `numero` (integer), `ano` (integer), `ementa` (text), `tema_ia` (text), `score_similaridade` (double precision), `resumo_executivo` (text)
- **`fato_votacoes`**: `id_votacao` (PK, text), `data_votacao` (date), `sigla_orgao` (text), `aprovacao` (double precision), `descricao` (text)

### Views Analíticas (`sql/indicadores.sql`)
- `vw_kpi_eficiencia_filtro`: taxa de redução de ruído e cobertura de resumos de IA.
- `vw_kpi_temas_ia`: distribuição de projetos por `tema_ia` e confiança média (`score_similaridade`).
- `vw_kpi_votacoes_resumo`: cobertura temporal, volume total e taxa de aprovação.
- `vw_kpi_votacoes_por_orgao`: volume de votações aprovadas e rejeitadas por órgão da Câmara.
- `vw_kpi_bancada_partidos`: cruzamento `dim_partidos` × `dim_deputados` por partido e estados representados.

---

## 🧠 Decisões Técnicas (e o Porquê)

1. **Filtro SQL antes da IA:** Em vez de enviar todas as proposições para a LLM, isolamos apenas `PL`, `PLP` e `PDL`, eliminando mais de 91% de ruído e reduzindo drasticamente o consumo de tokens.
2. **Embeddings na classificação vs. LLM:** Usar `gemini-embedding-001` com similaridade de cosseno é mais barato, determinístico e gera uma métrica auditável (`score_similaridade`) para cada tema atribuído.
3. **FinOps e controle de custo:** O processamento de resumos foi validado e executado em lote controlado (**97 projetos = 15.559 tokens**, ~160 tokens/projeto), mantendo a operação 100% no plano gratuito.
4. **Carga incremental segura:** O script `carregar_supabase.py` utiliza `INSERT ... ON CONFLICT (pk) DO NOTHING` em lotes de 200 registros, permitindo expandir a janela histórica sem sobrescrever ou perder enriquecimentos de IA já gravados.
5. **Estabilidade no n8n + Telegram:** Forçamento de IPv4 (`NODE_OPTIONS=--dns-result-order=ipv4first`) + `Retry on Fail` para eliminar timeouts de IPv6 na API do Telegram, além de formatação em `HTML` no nó `Code` para evitar quebras causadas por caracteres especiais (`|`, `_`, `*`) no Markdown.

---

## 🤖 Prompts Usados na Camada de IA

### Classificação Semântica (`scripts/classificar_temas.py`)
As ementas e as descrições de referência de cada tema (ex.: *Tecnologia*, *Saúde*, *Economia*, *Trabalho*, *Infraestrutura*) são convertidas em vetores via `gemini-embedding-001`, atribuindo o tema de maior similaridade de cosseno.

### Sumarização Executiva (`scripts/gerar_resumos.py`)
```text
Traduza a ementa legislativa abaixo para linguagem executiva clara, sem juridiquês, em no máximo 2 frases curtas. Explique direto o que muda na prática.

Ementa: {ementa}
```

---

## 📁 Estrutura do Repositório

```text
bussola-publica/
├── assets/
│   ├── n8n_code_output.png
│   ├── n8n_telegram_sucesso.png
│   └── n8n_workflow.png
├── scripts/
│   ├── teste_api.py
│   ├── extrair_dimensoes.py
│   ├── extrair_proposicoes.py
│   ├── extrair_votacoes.py
│   ├── transformar_dados.py
│   ├── carregar_supabase.py
│   ├── classificar_temas.py
│   └── gerar_resumos.py
├── sql/
│   └── indicadores.sql
├── workflows/
│   └── boletim_telegram_tecnologia_squad_22003.json
├── .gitignore
├── README.md
└── requirements.txt
```

*(As pastas locais `dados_brutos/`, `dados_tratados/`, `.venv/` e o arquivo `.env` estão protegidos no `.gitignore` para não versionar arquivos intermediários nem credenciais).*

---

## ⚙️ Como Executar

1. **Clonar e instalar dependências:**
   ```bash
   git clone https://github.com/lexuscs/bussola-publica.git
   cd bussola-publica
   pip install -r requirements.txt
   ```

2. **Configurar credenciais (`.env` na raiz):**
   ```env
   GEMINI_API_KEY=sua_chave_aqui
   DATABASE_URL=postgresql://usuario:senha@host:porta/postgres
   ```

3. **Rodar o pipeline (ETL + IA + Views):**
   Execute os scripts da pasta `scripts/` na ordem: extração (`extrair_*.py`) → transformação (`transformar_dados.py`) → carga incremental (`carregar_supabase.py`) → IA (`classificar_temas.py` e `gerar_resumos.py`). Depois, execute `sql/indicadores.sql` no SQL Editor do Supabase.

4. **Rodar a automação (n8n):**
   Inicie o n8n (`$env:NODE_OPTIONS="--dns-result-order=ipv4first"; n8n`), importe `workflows/boletim_telegram_tecnologia_squad_22003.json`, conecte as credenciais do **Supabase** e do **Telegram** e execute o fluxo.

---

## 📸 Evidências e Resultados

- **Fluxo completo no n8n (Trigger → Postgres → Code → Telegram):**
  ![Fluxo no n8n](assets/n8n_workflow.png)
- **Consolidação e formatação HTML no nó Code:**
  ![Output do nó Code](assets/n8n_code_output.png)
- **Alerta entregue no Telegram:**
  ![Sucesso no Telegram](assets/n8n_telegram_sucesso.png)