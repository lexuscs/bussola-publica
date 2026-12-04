import os
import ssl
from pathlib import Path
from urllib.parse import urlparse
import pandas as pd
import pg8000.dbapi
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from dotenv import load_dotenv

# 1. Carregamento seguro do .env (na mesma pasta do app.py)
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)
DATABASE_URL = os.getenv("DATABASE_URL")

# 2. Configuração da Página
st.set_page_config(
    page_title="Bússola Pública | Inteligência Legislativa",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 3. CSS Executivo com Microinterações (Hover + Fade-in + Sidebar preservada)
st.markdown(
    """
    <style>
        #MainMenu, footer, .stDeployButton {
            display: none !important;
        }
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2.5rem;
            max-width: 1400px;
            animation: fadeInUp 0.35s ease-out;
        }

        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(8px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .page-kicker {
            color: #10B981;
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin-bottom: 4px;
        }
        .page-title {
            color: #F8FAFC;
            font-size: 2rem;
            font-weight: 700;
            margin: 0 0 14px 0;
            line-height: 1.2;
        }

        /* Cards de KPI com destaque ao passar o mouse */
        div[data-testid="stMetric"] {
            background: linear-gradient(180deg, #111827 0%, #0F172A 100%);
            border: 1px solid #1E293B;
            border-top: 3px solid #10B981;
            border-radius: 12px;
            padding: 18px 20px;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
            transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
            cursor: default;
        }
        div[data-testid="stMetric"]:hover {
            transform: translateY(-5px);
            border-color: #10B981;
            box-shadow: 0 12px 28px rgba(16, 185, 129, 0.18);
        }
        div[data-testid="stMetricLabel"] {
            color: #94A3B8;
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }
        div[data-testid="stMetricValue"] {
            color: #F8FAFC;
            font-size: 1.85rem;
            font-weight: 700;
        }

        /* Caixa de Storytelling / Insight */
        .insight-box {
            background: rgba(17, 24, 39, 0.85);
            border: 1px solid #1E293B;
            border-left: 4px solid #8B5CF6;
            border-radius: 10px;
            padding: 14px 18px;
            margin: 10px 0 22px 0;
            color: #CBD5E1;
            font-size: 0.94rem;
            line-height: 1.55;
            transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
        }
        .insight-box:hover {
            transform: translateY(-2px);
            border-color: #8B5CF6;
            box-shadow: 0 8px 22px rgba(139, 92, 246, 0.16);
        }
        .insight-box strong {
            color: #F8FAFC;
        }

        /* Cards do Glossário com elevação suave */
        .glossario-card {
            background-color: #111827;
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 16px 20px;
            margin-bottom: 12px;
            transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
        }
        .glossario-card:hover {
            transform: translateY(-4px);
            border-color: #10B981;
            box-shadow: 0 10px 24px rgba(16, 185, 129, 0.14);
        }
        .glossario-card h4 {
            color: #10B981;
            margin: 0 0 6px 0;
            font-size: 0.98rem;
        }
        .glossario-card p {
            color: #CBD5E1;
            margin: 0;
            font-size: 0.9rem;
            line-height: 1.5;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# 4. Helpers Visuais
def estilizar_plotly(fig, altura=360, mostrar_legenda=True):
    fig.update_layout(
        height=altura,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#CBD5E1", size=12),
        margin=dict(l=10, r=20, t=24, b=10),
        showlegend=mostrar_legenda,
        xaxis=dict(showgrid=False, linecolor="#1E293B", zeroline=False),
        yaxis=dict(showgrid=True, gridcolor="#1E293B", linecolor="#1E293B", zeroline=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title=None),
    )
    return fig


def cabecalho(kicker: str, titulo: str):
    st.markdown(
        f'<div class="page-kicker">{kicker}</div><div class="page-title">{titulo}</div>',
        unsafe_allow_html=True,
    )


def insight(texto_html: str):
    st.markdown(f'<div class="insight-box">{texto_html}</div>', unsafe_allow_html=True)


# 5. Conexão cacheada com o Supabase + GeoJSON Brasil
@st.cache_data(ttl=600)
def _executar_query(query: str, db_url: str) -> pd.DataFrame:
    url = urlparse(db_url)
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
        cur.execute(query)
        colunas = [desc[0] for desc in cur.description]
        dados = cur.fetchall()
        return pd.DataFrame(dados, columns=colunas)
    finally:
        conn.close()


def consultar_sql(query: str) -> pd.DataFrame:
    if not DATABASE_URL:
        st.error(f"DATABASE_URL não encontrada. Verifique se o arquivo existe em: {ENV_PATH}")
        st.stop()
    return _executar_query(query, DATABASE_URL)


@st.cache_data(ttl=86400)
def carregar_geojson_brasil():
    url = "https://raw.githubusercontent.com/codeforamerica/click_that_hood/master/public/data/brazil-states.geojson"
    return requests.get(url, timeout=15).json()


# 6. Menu Lateral
with st.sidebar:
    st.markdown("## 🧭 Bússola Pública")
    st.caption("Inteligência Legislativa • Câmara dos Deputados")
    st.divider()

    pagina = st.radio(
        "Navegação",
        [
            "Visão Executiva",
            "IA & FinOps",
            "Pulso Legislativo",
            "Raio-X Político",
            "Glossário & Metodologia",
        ],
    )

    st.divider()
    st.caption("Pipeline: Python 3.12 • Supabase • Gemini • n8n • Telegram")
    if st.button("🔄 Atualizar Dados", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# ==============================================================================
# 1. VISÃO EXECUTIVA
# ==============================================================================
if pagina == "Visão Executiva":
    cabecalho("Resumo Executivo • Janela de 30+ dias", "Do Ruído Burocrático à Decisão")

    df_filtro = consultar_sql("SELECT * FROM vw_kpi_eficiencia_filtro;")
    df_vot = consultar_sql("SELECT * FROM vw_kpi_votacoes_resumo;")

    if not df_filtro.empty and not df_vot.empty:
        f = df_filtro.iloc[0]
        v = df_vot.iloc[0]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Proposições Ingeridas", f"{int(f['total_proposicoes_brutas']):,}".replace(",", "."))
        c2.metric(
            "Projetos Reais (Sinal)",
            f"{int(f['total_projetos_relevantes']):,}".replace(",", "."),
            delta=f"{f['pct_reducao_ruido']}% ruído eliminado",
        )
        c3.metric(
            "Votações Monitoradas",
            f"{int(v['total_votacoes']):,}".replace(",", "."),
            delta=f"{v['pct_taxa_aprovacao']}% aprovadas",
        )
        c4.metric(
            "Resumos IA (Lote FinOps)",
            int(f["total_com_resumo_ia"]),
            delta="15.559 tokens • R$ 0,00",
        )

    insight(
        "<strong>Leitura Executiva:</strong> Mais de <strong>91%</strong> do volume publicado pela Câmara é trâmite interno "
        "(requerimentos, pareceres e ofícios). Ao filtrar apenas <strong>PL, PLP e PDL em SQL</strong> antes da camada de IA, "
        "o Bússola Pública concentra atenção e tokens exclusivamente no que gera impacto real para cidadãos e empresas."
    )

    st.subheader("Top 10 Tipos de Proposição — Sinal vs. Ruído")
    df_tipos = consultar_sql("SELECT * FROM vw_kpi_tipos_proposicao LIMIT 10;")
    if not df_tipos.empty:
        col_g, col_t = st.columns([2.2, 1])
        with col_g:
            fig = px.bar(
                df_tipos,
                x="sigla_tipo",
                y="qtd_proposicoes",
                color="classificacao",
                text="qtd_proposicoes",
                color_discrete_map={
                    "Sinal (Projeto de Lei)": "#10B981",
                    "Ruído Burocrático": "#334155",
                },
                labels={"sigla_tipo": "Tipo", "qtd_proposicoes": "Volume", "classificacao": ""},
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            fig.update_xaxes(categoryorder="total descending")
            st.plotly_chart(estilizar_plotly(fig, 370), use_container_width=True)

        with col_t:
            df_tab = df_tipos.rename(
                columns={
                    "sigla_tipo": "Sigla",
                    "qtd_proposicoes": "Volume",
                    "classificacao": "Classificação",
                }
            )
            st.dataframe(df_tab, use_container_width=True, hide_index=True, height=370)


# ==============================================================================
# 2. IA & FINOPS
# ==============================================================================
elif pagina == "IA & FinOps":
    cabecalho("Camada de Inteligência Artificial", "Classificação Semântica, Governança & FinOps")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Projetos Enriquecidos", "97", delta="Amostra controlada")
    c2.metric("Consumo Total", "15.559 tokens")
    c3.metric("Média por Projeto", "~160 tokens")
    c4.metric("Custo de Operação", "R$ 0,00", delta="100% Free Tier")

    insight(
        "<strong>Decisão de Arquitetura:</strong> A classificação usa vetores (<code>gemini-embedding-001</code> + similaridade de cosseno) "
        "para gerar uma métrica auditável de confiança, enquanto o <code>gemini-3.5-flash-lite</code> traduz apenas os projetos filtrados "
        "em resumos de 2 frases sem juridiquês."
    )

    col1, col2 = st.columns([1.45, 1])
    with col1:
        st.subheader("Distribuição por Tema (Projetos Classificados)")
        df_temas = consultar_sql(
            """
            SELECT tema_ia AS tema, COUNT(*) AS qtd
            FROM fato_proposicoes
            WHERE tema_ia IS NOT NULL AND tema_ia <> 'Não Classificado'
            GROUP BY tema_ia
            ORDER BY qtd DESC;
            """
        )
        if not df_temas.empty:
            fig = px.bar(
                df_temas.sort_values("qtd", ascending=True),
                x="qtd",
                y="tema",
                orientation="h",
                text="qtd",
                color_discrete_sequence=["#10B981"],
                labels={"tema": "", "qtd": "Projetos"},
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            st.plotly_chart(estilizar_plotly(fig, 360, mostrar_legenda=False), use_container_width=True)

    with col2:
        st.subheader("Governança: Confiança Semântica")
        df_faixas = consultar_sql("SELECT * FROM vw_kpi_faixas_confianca_ia;")
        if not df_faixas.empty:
            fig = px.pie(
                df_faixas,
                names="faixa_confianca",
                values="qtd_projetos",
                hole=0.6,
                color_discrete_sequence=["#10B981", "#8B5CF6", "#F59E0B"],
            )
            fig.update_traces(textinfo="percent+value", textposition="inside")
            st.plotly_chart(estilizar_plotly(fig, 360), use_container_width=True)

    st.subheader("Vitrine de Tradução — Sem Juridiquês")
    df_resumos = consultar_sql(
        """
        SELECT sigla_tipo || ' ' || numero || '/' || ano AS projeto,
               tema_ia AS tema,
               ROUND(score_similaridade::numeric, 3) AS confianca,
               resumo_executivo AS resumo
        FROM fato_proposicoes
        WHERE resumo_executivo IS NOT NULL
        ORDER BY score_similaridade DESC
        LIMIT 30;
        """
    )
    if not df_resumos.empty:
        temas_disp = ["Todos"] + sorted(df_resumos["tema"].dropna().unique().tolist())
        tema_sel = st.selectbox("Filtrar vitrine por tema:", temas_disp)
        if tema_sel != "Todos":
            df_resumos = df_resumos[df_resumos["tema"] == tema_sel]

        st.dataframe(
            df_resumos,
            use_container_width=True,
            hide_index=True,
            column_config={
                "projeto": st.column_config.TextColumn("Projeto", width="small"),
                "tema": st.column_config.TextColumn("Tema IA", width="small"),
                "confianca": st.column_config.ProgressColumn(
                    "Confiança", format="%.3f", min_value=0.0, max_value=1.0, width="small"
                ),
                "resumo": st.column_config.TextColumn("Resumo Executivo", width="large"),
            },
        )


# ==============================================================================
# 3. PULSO LEGISLATIVO
# ==============================================================================
elif pagina == "Pulso Legislativo":
    cabecalho("Monitoramento de Plenário e Comissões", "Pulso Legislativo — Votações na Câmara")

    df_vot = consultar_sql("SELECT * FROM vw_kpi_votacoes_resumo;")
    if not df_vot.empty:
        v = df_vot.iloc[0]
        d_ini = pd.to_datetime(v["data_inicio"]).strftime("%d/%m")
        d_fim = pd.to_datetime(v["data_fim"]).strftime("%d/%m")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Período Ativo", f"{d_ini} a {d_fim}")
        c2.metric("Total de Votações", f"{int(v['total_votacoes']):,}".replace(",", "."))
        c3.metric("Aprovadas", f"{int(v['total_aprovadas']):,}".replace(",", "."), delta=f"{v['pct_taxa_aprovacao']}%")
        c4.metric("Rejeitadas", int(v["total_rejeitadas"]))

    insight(
        "<strong>Leitura Executiva:</strong> A atividade legislativa concentra-se em picos claros no meio da semana, com "
        "taxa de aprovação de <strong>98,17%</strong>. A <strong>CCJC</strong>, o <strong>Plenário (PLEN)</strong> e a "
        "<strong>CCOM</strong> lideram o volume de deliberações."
    )

    st.subheader("Volume Diário de Votações")
    df_diario = consultar_sql("SELECT * FROM vw_kpi_votacoes_diarias;")
    if not df_diario.empty:
        df_diario["data_votacao"] = pd.to_datetime(df_diario["data_votacao"])
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=df_diario["data_votacao"],
                y=df_diario["total_votacoes"],
                mode="lines+markers+text",
                text=df_diario["total_votacoes"],
                textposition="top center",
                name="Votações no dia",
                line=dict(color="#10B981", width=3),
                marker=dict(size=7, color="#10B981"),
                fill="tozeroy",
                fillcolor="rgba(16, 185, 129, 0.14)",
                customdata=df_diario[["aprovadas", "rejeitadas"]],
                hovertemplate="<b>%{x|%d/%m/%Y}</b><br>Total: %{y}<br>Aprovadas: %{customdata[0]}<br>Rejeitadas: %{customdata[1]}<extra></extra>",
            )
        )
        st.plotly_chart(estilizar_plotly(fig, 330, mostrar_legenda=False), use_container_width=True)

    st.subheader("Top 12 Órgãos / Comissões Mais Ativos")
    df_orgaos = consultar_sql("SELECT * FROM vw_kpi_votacoes_por_orgao LIMIT 12;")
    if not df_orgaos.empty:
        col_org = df_orgaos.select_dtypes(exclude="number").columns[0]
        col_tot = df_orgaos.select_dtypes(include="number").columns[0]
        fig = px.bar(
            df_orgaos.sort_values(col_tot, ascending=True),
            x=col_tot,
            y=col_org,
            orientation="h",
            text=col_tot,
            color_discrete_sequence=["#8B5CF6"],
            labels={col_org: "", col_tot: "Votações"},
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(estilizar_plotly(fig, 400, mostrar_legenda=False), use_container_width=True)


# ==============================================================================
# 4. RAIO-X POLÍTICO
# ==============================================================================
elif pagina == "Raio-X Político":
    cabecalho("Dimensões de Partidos e Deputados", "Raio-X Político — Bancadas e Estados")

    insight(
        "<strong>Leitura Executiva:</strong> Cruzamento das dimensões <code>dim_partidos</code> e <code>dim_deputados</code> "
        "(513 parlamentares), evidenciando a concentração das maiores bancadas e o peso representativo do Sudeste e Nordeste."
    )

    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Top 15 Bancadas por Partido")
        df_partidos = consultar_sql(
            """
            SELECT sigla_partido AS partido, COUNT(*) AS qtd_deputados
            FROM dim_deputados
            WHERE sigla_partido IS NOT NULL
            GROUP BY sigla_partido
            ORDER BY qtd_deputados DESC
            LIMIT 15;
            """
        )
        if not df_partidos.empty:
            fig = px.bar(
                df_partidos.sort_values("qtd_deputados", ascending=True),
                x="qtd_deputados",
                y="partido",
                orientation="h",
                text="qtd_deputados",
                color_discrete_sequence=["#10B981"],
                labels={"partido": "", "qtd_deputados": "Deputados"},
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            st.plotly_chart(estilizar_plotly(fig, 470, mostrar_legenda=False), use_container_width=True)

    
    with col2:
        st.subheader("Distribuição de Deputados por Estado (UF)")
        df_uf = consultar_sql("SELECT * FROM vw_kpi_deputados_uf;")
        if not df_uf.empty:
            # Coordenadas centrais aproximadas das 27 UFs para os rótulos
            coords_uf = {
                "AC": (-9.02, -70.81), "AL": (-9.57, -36.78), "AP": (1.41, -51.77),
                "AM": (-3.47, -65.10), "BA": (-12.96, -41.70), "CE": (-5.20, -39.53),
                "DF": (-15.83, -47.86), "ES": (-19.19, -40.34), "GO": (-15.98, -49.86),
                "MA": (-5.42, -45.44), "MT": (-12.64, -55.42), "MS": (-20.51, -54.54),
                "MG": (-18.10, -44.38), "PA": (-3.79, -52.48), "PB": (-7.28, -36.72),
                "PR": (-24.89, -51.55), "PE": (-8.38, -37.86), "PI": (-7.72, -42.73),
                "RJ": (-22.25, -42.66), "RN": (-5.81, -36.59), "RS": (-30.17, -53.50),
                "RO": (-10.83, -63.34), "RR": (2.13, -61.36), "SC": (-27.45, -50.95),
                "SP": (-22.19, -48.79), "SE": (-10.57, -37.45), "TO": (-10.25, -48.25),
            }

            df_uf["lat"] = df_uf["uf"].map(lambda x: coords_uf.get(x, (None, None))[0])
            df_uf["lon"] = df_uf["uf"].map(lambda x: coords_uf.get(x, (None, None))[1])
            df_uf["rotulo"] = df_uf["uf"] + "<br>" + df_uf["qtd_deputados"].astype(str)

            # Cria faixas para gerar legenda discreta e limpa
            df_uf["faixa"] = pd.cut(
                df_uf["qtd_deputados"],
                bins=[0, 15, 30, 50, 100],
                labels=["8 a 15", "16 a 30", "31 a 50", "51 a 70"],
            )

            geojson_br = carregar_geojson_brasil()
            fig = px.choropleth(
                df_uf,
                geojson=geojson_br,
                locations="uf",
                featureidkey="properties.sigla",
                color="faixa",
                category_orders={"faixa": ["8 a 15", "16 a 30", "31 a 50", "51 a 70"]},
                color_discrete_map={
                    "8 a 15": "#1E293B",
                    "16 a 30": "#4C1D95",
                    "31 a 50": "#8B5CF6",
                    "51 a 70": "#10B981",
                },
                custom_data=["uf", "qtd_deputados"],
                labels={"faixa": "Deputados"},
            )
            fig.update_traces(
                marker_line_color="#0B1120",
                marker_line_width=1,
                hovertemplate="<b>%{customdata[0]}</b><br>Deputados: %{customdata[1]}<extra></extra>",
            )

            # Camada de rótulos de dados sobre os estados
            fig.add_trace(
                go.Scattergeo(
                    lon=df_uf["lon"],
                    lat=df_uf["lat"],
                    text=df_uf["rotulo"],
                    mode="text",
                    showlegend=False,
                    hoverinfo="skip",
                    textfont=dict(color="#F8FAFC", size=9, family="sans-serif"),
                )
            )

            fig.update_geos(
                fitbounds="locations",
                visible=False,
                bgcolor="rgba(0,0,0,0)",
            )
            fig.update_layout(
                height=500,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=0, r=0, t=35, b=0),
                font=dict(color="#CBD5E1"),
                legend=dict(
                    title="Deputados",
                    orientation="h",
                    yanchor="bottom",
                    y=1.01,
                    xanchor="center",
                    x=0.5,
                    bgcolor="rgba(0,0,0,0)",
                ),
            )
            st.plotly_chart(fig, use_container_width=True)


# ==============================================================================
# 5. GLOSSÁRIO & METODOLOGIA
# ==============================================================================
elif pagina == "Glossário & Metodologia":
    cabecalho("Documentação de Negócio", "Glossário & Metodologia")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Siglas Legislativas")
        itens_leg = [
            ("PL — Projeto de Lei", "Proposta que cria, altera ou revoga leis ordinárias com impacto direto na sociedade. Classificado como Sinal."),
            ("PLP — Projeto de Lei Complementar", "Regulamenta temas específicos exigidos pela Constituição (ex.: sistema tributário). Classificado como Sinal."),
            ("PDL — Projeto de Decreto Legislativo", "Matérias de competência exclusiva do Congresso Nacional (ex.: acordos internacionais). Classificado como Sinal."),
            ("Ruído Burocrático (RPD, PRL, PAR, REQ)", "Requerimentos, pareceres, indicações e ofícios internos filtrados em SQL antes da camada de IA."),
        ]
        for titulo, desc in itens_leg:
            st.markdown(f'<div class="glossario-card"><h4>{titulo}</h4><p>{desc}</p></div>', unsafe_allow_html=True)

    with col2:
        st.subheader("Engenharia, IA & FinOps")
        itens_ia = [
            ("Taxa de Redução de Ruído (%)", "Percentual de registros descartados em SQL antes do envio à IA: (Total Bruto - Projetos Relevantes) / Total Bruto."),
            ("Score de Similaridade (0 a 1)", "Similaridade de cosseno entre o vetor da ementa e o tema de referência via gemini-embedding-001."),
            ("FinOps (Custo Zero)", "Execução em lote controlado (97 projetos = 15.559 tokens) + carga incremental segura (ON CONFLICT DO NOTHING)."),
            ("Camada Gold (Views SQL)", "9 views analíticas no Supabase prontas para consumo por dashboards (Streamlit) e automações (n8n + Telegram)."),
        ]
        for titulo, desc in itens_ia:
            st.markdown(f'<div class="glossario-card"><h4>{titulo}</h4><p>{desc}</p></div>', unsafe_allow_html=True)