-- ============================================================================
-- CAMADA GOLD (INDICADORES ANALÍTICOS) — PROJETO BÚSSOLA PÚBLICA
-- Banco: Supabase (PostgreSQL)
-- ============================================================================

-- 1. KPI de Eficiência do Filtro (Redução de Ruído Legislativo)
CREATE OR REPLACE VIEW vw_kpi_eficiencia_filtro AS
SELECT
    COUNT(*) AS total_proposicoes_brutas,
    COUNT(*) FILTER (WHERE sigla_tipo IN ('PL', 'PLP', 'PDL')) AS total_projetos_relevantes,
    COUNT(*) FILTER (WHERE sigla_tipo NOT IN ('PL', 'PLP', 'PDL')) AS total_ruido_filtrado,
    ROUND(
        (COUNT(*) FILTER (WHERE sigla_tipo NOT IN ('PL', 'PLP', 'PDL'))::numeric / NULLIF(COUNT(*), 0)) * 100,
        2
    ) AS pct_reducao_ruido,
    COUNT(*) FILTER (WHERE resumo_executivo IS NOT NULL) AS total_com_resumo_ia
FROM fato_proposicoes;


-- 2. KPI de Distribuição e Confiança por Tema (Camada de IA)
CREATE OR REPLACE VIEW vw_kpi_temas_ia AS
SELECT
    COALESCE(tema_ia, 'Não Classificado') AS tema_ia,
    COUNT(*) AS qtd_projetos,
    ROUND(
        (COUNT(*)::numeric / NULLIF(SUM(COUNT(*)) OVER (), 0)) * 100,
        2
    ) AS pct_participacao,
    ROUND(AVG(score_similaridade)::numeric, 4) AS score_medio_ia,
    COUNT(*) FILTER (WHERE resumo_executivo IS NOT NULL) AS qtd_resumidos
FROM fato_proposicoes
WHERE sigla_tipo IN ('PL', 'PLP', 'PDL')
GROUP BY COALESCE(tema_ia, 'Não Classificado')
ORDER BY qtd_projetos DESC;


-- 3. KPI de Votações e Cobertura Temporal (Validação dos 30 dias)
CREATE OR REPLACE VIEW vw_kpi_votacoes_resumo AS
SELECT
    MIN(data_votacao) AS data_inicio,
    MAX(data_votacao) AS data_fim,
    (MAX(data_votacao) - MIN(data_votacao)) AS dias_cobertura,
    COUNT(*) AS total_votacoes,
    COUNT(*) FILTER (WHERE aprovacao = 1) AS total_aprovadas,
    COUNT(*) FILTER (WHERE aprovacao = 0) AS total_rejeitadas,
    ROUND(
        (COUNT(*) FILTER (WHERE aprovacao = 1)::numeric / NULLIF(COUNT(*) FILTER (WHERE aprovacao IN (0, 1)), 0)) * 100,
        2
    ) AS pct_taxa_aprovacao
FROM fato_votacoes;


-- 4. KPI de Votações por Órgão da Câmara (Top órgãos mais ativos)
CREATE OR REPLACE VIEW vw_kpi_votacoes_por_orgao AS
SELECT
    COALESCE(sigla_orgao, 'Não Informado') AS sigla_orgao,
    COUNT(*) AS total_votacoes,
    COUNT(*) FILTER (WHERE aprovacao = 1) AS aprovadas,
    COUNT(*) FILTER (WHERE aprovacao = 0) AS rejeitadas
FROM fato_votacoes
GROUP BY COALESCE(sigla_orgao, 'Não Informado')
ORDER BY total_votacoes DESC;


-- 5. KPI de Bancada por Partido (Relacionamento dim_deputados x dim_partidos)
CREATE OR REPLACE VIEW vw_kpi_bancada_partidos AS
SELECT
    p.sigla_partido,
    p.nome_partido,
    COUNT(d.id_deputado) AS qtd_deputados,
    COUNT(DISTINCT d.uf) AS qtd_estados_representados
FROM dim_partidos p
LEFT JOIN dim_deputados d ON p.sigla_partido = d.sigla_partido
GROUP BY p.sigla_partido, p.nome_partido
ORDER BY qtd_deputados DESC;

-- 6. Raio-X do Ruído (Top Tipos de Proposição)
CREATE OR REPLACE VIEW vw_kpi_tipos_proposicao AS
SELECT
    sigla_tipo,
    COUNT(*) AS qtd_proposicoes,
    CASE
        WHEN sigla_tipo IN ('PL', 'PLP', 'PDL') THEN 'Sinal (Projeto de Lei)'
        ELSE 'Ruído Burocrático'
    END AS classificacao
FROM fato_proposicoes
GROUP BY sigla_tipo
ORDER BY qtd_proposicoes DESC;

-- 7. Série Temporal Diária de Votações (Pulso da Câmara)
CREATE OR REPLACE VIEW vw_kpi_votacoes_diarias AS
SELECT
    data_votacao,
    COUNT(*) AS total_votacoes,
    COUNT(*) FILTER (WHERE aprovacao = 1) AS aprovadas,
    COUNT(*) FILTER (WHERE aprovacao = 0) AS rejeitadas
FROM fato_votacoes
WHERE data_votacao IS NOT NULL
GROUP BY data_votacao
ORDER BY data_votacao ASC;

-- 8. Faixas de Confiança Semântica (Governança de IA)
CREATE OR REPLACE VIEW vw_kpi_faixas_confianca_ia AS
SELECT
    CASE
        WHEN score_similaridade >= 0.75 THEN 'Alta (>= 0.75)'
        WHEN score_similaridade >= 0.60 THEN 'Média (0.60 a 0.74)'
        ELSE 'Baixa (< 0.60)'
    END AS faixa_confianca,
    COUNT(*) AS qtd_projetos
FROM fato_proposicoes
WHERE score_similaridade IS NOT NULL
GROUP BY 1
ORDER BY qtd_projetos DESC;

-- 9. Distribuição Geográfica de Deputados por UF
CREATE OR REPLACE VIEW vw_kpi_deputados_uf AS
SELECT
    uf,
    COUNT(*) AS qtd_deputados
FROM dim_deputados
WHERE uf IS NOT NULL
GROUP BY uf
ORDER BY qtd_deputados DESC;