from datetime import date, datetime
from html import escape
import unicodedata

import pandas as pd
import plotly.express as px
import streamlit as st

from catalogo import carregar_artistas, carregar_musicas
from consulta import consultar_historico


st.set_page_config(page_title="MusicMetrics | Music intelligence",
                   page_icon="🎧", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1250px; padding-top: 2rem; padding-bottom: 3rem;}
[data-testid="stAppViewContainer"] {background: radial-gradient(ellipse at 75% 0%, #172a29 0%, #10151e 32%, #0c1119 72%);}
[data-testid="stHeader"] {background: transparent;}
.mm-brand {font-size: 25px; font-weight: 800; letter-spacing: -1.2px; color: #eef4fb;}
.mm-brand span {color: #61e7be;}
.mm-kicker {color: #70e8c1; font-size: 11px; letter-spacing: 2px; font-weight: 700; text-transform: uppercase;}
.mm-hero {border: 1px solid #30453f; background: linear-gradient(115deg, #172b2b, #182030 75%); border-radius: 22px; padding: clamp(22px, 4vw, 46px); margin: 20px 0 22px;}
.mm-hero h1 {font-size: clamp(30px, 5vw, 58px); line-height: 1.07; letter-spacing: -2px; margin: 9px 0 14px; padding: 0; color: #f3f7fc;}
.mm-hero p {color: #bac8d5; font-size: 16px; max-width: 620px; margin: 0;}
.mm-artist {display: flex; align-items: center; gap: 18px; padding: 23px; margin: 12px 0; border-radius: 18px; border: 1px solid #2b3949; background: linear-gradient(110deg, #203630, #192335 75%);}
.mm-avatar {display: flex; align-items: center; justify-content: center; flex: 0 0 68px; height: 68px; border-radius: 18px; background: #63e6bc; color: #10221e; font-size: 30px; font-weight: 800;}
.mm-artist h2 {color: #f1f6fc; padding: 0; margin: 3px 0; font-size: clamp(26px, 4vw, 40px); letter-spacing: -1px; overflow-wrap: anywhere;}
.mm-artist small {color: #aabac9;}
[data-testid="stMetric"] {border: 1px solid #29384a; background: #172130; padding: 17px; border-radius: 16px; min-height: 105px;}
[data-testid="stMetricValue"] {font-weight: 750; font-size: clamp(20px, 3vw, 30px);}
[data-testid="stDataFrame"] {border: 1px solid #29384a; border-radius: 12px; overflow: hidden;}
.stButton button, .stDownloadButton button {border-radius: 10px; font-weight: 650;}
.mm-footer {margin-top: 24px; border-top: 1px solid #283748; padding-top: 16px; color: #92a2b4; font-size: 12px;}
</style>
<div class="mm-brand">◉ Music<span>Metrics</span></div>
<div class="mm-hero">
  <div class="mm-kicker">Music intelligence · Spotify</div>
  <h1>O universo da música,<br>em números.</h1>
  <p>Explore artistas, descubra suas faixas mais ouvidas e acompanhe o desempenho musical em um só lugar.</p>
</div>
""", unsafe_allow_html=True)


@st.cache_data(ttl=86400, show_spinner=False)
def obter_catalogo():
    return carregar_artistas()


@st.cache_data(ttl=900, max_entries=100, show_spinner=False)
def obter_musicas(url):
    df = carregar_musicas(url)
    return df, df.attrs.get("atualizacao")


@st.cache_data(ttl=300, max_entries=20, show_spinner=False)
def obter_historico(id_artista):
    return consultar_historico(id_artista)


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def formatar_numero(valor):
    if pd.isna(valor):
        return "—"
    return f"{int(valor):,}".replace(",", ".")


def formatar_variacao(valor):
    if pd.isna(valor):
        return "—"
    sinal = "+" if valor > 0 else ""
    return sinal + formatar_numero(valor)


def crescimento(historico, dias):
    ultima_data = historico["data_atualizacao"].max()
    data_anterior = ultima_data - pd.Timedelta(days=dias)
    atual = historico.loc[historico["data_atualizacao"] == ultima_data, "streams"]
    anterior = historico.loc[historico["data_atualizacao"] == data_anterior, "streams"]

    if atual.empty or anterior.empty:
        return None, None

    if pd.isna(atual.iloc[0]) or pd.isna(anterior.iloc[0]):
        return None, None

    valor_atual = int(atual.iloc[0])
    valor_anterior = int(anterior.iloc[0])
    diferenca = valor_atual - valor_anterior
    percentual = diferenca / valor_anterior * 100 if valor_anterior > 0 else None
    return diferenca, percentual


def grafico_historico(dados, coluna, rotulo, cor):
    dados = dados.sort_values("data_atualizacao").copy()
    dados[coluna] = dados[coluna].astype(float)

    fig = px.line(
        dados, x="data_atualizacao", y=coluna, markers=True,
        labels={"data_atualizacao": "Data da fonte", coluna: rotulo},
        color_discrete_sequence=[cor]
    )
    fig.update_layout(
        height=320, paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=15, t=15, b=10),
        font=dict(color="#c6d4e2"),
        xaxis=dict(gridcolor="#29384a", tickformat="%d/%m/%Y"),
        yaxis=dict(gridcolor="#29384a", tickformat="~s")
    )
    fig.update_traces(
        connectgaps=False,
        hovertemplate="%{x|%d/%m/%Y}<br>%{y:,.0f}<extra></extra>"
    )
    st.plotly_chart(fig, theme=None, use_container_width=True,
                    config={"displaylogo": False}, key=f"historico_{coluna}")


def mostrar_historico(url, nome):
    st.markdown("### Histórico de streams")
    st.caption("Registros reais armazenados no MusicMetrics. As datas correspondem às atualizações do Kworb, não ao horário da coleta.")

    id_artista = url.split("/")[-1].replace("_songs.html", "")

    if st.button("Consultar histórico", key=f"carregar_historico_{id_artista}"):
        st.session_state["historico_aberto"] = id_artista

    if st.session_state.get("historico_aberto") != id_artista:
        st.info("Clique em Consultar histórico para carregar os dados salvos deste artista.")
        return

    try:
        with st.spinner(f"Carregando histórico de {nome}..."):
            historico = obter_historico(id_artista)
    except Exception:
        st.warning("Não foi possível acessar o histórico neste momento. A consulta atual do Spotify continua disponível.")
        return

    if historico.empty:
        st.info("Ainda não há registros históricos armazenados para este artista. A pesquisa de dados atuais continua disponível na aba Spotify.")
        return

    historico["data_atualizacao"] = pd.to_datetime(historico["data_atualizacao"], errors="coerce")
    for coluna in ["streams", "daily"]:
        historico[coluna] = pd.to_numeric(historico[coluna], errors="coerce").astype("Int64")

    historico = historico.dropna(subset=["data_atualizacao"]).sort_values("data_atualizacao")
    if historico.empty:
        st.info("Nenhuma data de atualização válida foi encontrada no histórico.")
        return

    faixas = historico.drop_duplicates(subset=["id_musica"], keep="last")
    faixas = faixas.sort_values("streams", ascending=False, na_position="last")
    titulos = faixas.set_index("id_musica")["titulo"].to_dict()
    repetidos = set(faixas.loc[faixas["titulo"].duplicated(keep=False), "titulo"])

    def rotulo_faixa(id_musica):
        titulo = titulos[id_musica]
        return f"{titulo} ({id_musica})" if titulo in repetidos else titulo

    c1, c2 = st.columns([2, 1])
    with c1:
        id_musica = st.selectbox(
            "Escolha a música", faixas["id_musica"].tolist(),
            format_func=rotulo_faixa, key=f"faixa_historico_{id_artista}"
        )
    with c2:
        periodo = st.selectbox(
            "Período", ["Todo o histórico", "Últimos 7 dias", "Últimos 30 dias", "Últimos 90 dias"],
            key=f"periodo_historico_{id_artista}"
        )

    faixa = historico[historico["id_musica"] == id_musica].sort_values("data_atualizacao").copy()
    ultima = faixa.iloc[-1]
    ultima_data = ultima["data_atualizacao"]
    janelas = {"Últimos 7 dias": 7, "Últimos 30 dias": 30, "Últimos 90 dias": 90}
    dados = faixa.copy()
    if periodo in janelas:
        inicio = ultima_data - pd.Timedelta(days=janelas[periodo] - 1)
        dados = dados[dados["data_atualizacao"] >= inicio].copy()

    st.markdown(f"#### {titulos[id_musica]}")
    st.caption(f"Último registro: {ultima_data:%d/%m/%Y} • {len(dados)} data(s) no período. Os filtros usam a última data disponível como referência.")

    m1, m2, m3 = st.columns(3)
    m1.metric("Streams acumulados", formatar_numero(ultima["streams"]))
    m2.metric("Último daily", formatar_numero(ultima["daily"]))
    m3.metric("Maior daily no período", formatar_numero(dados["daily"].max()))

    c7, c30 = st.columns(2)
    for coluna, dias in [(c7, 7), (c30, 30)]:
        diferenca, percentual = crescimento(faixa, dias)
        delta = None if percentual is None else f"{percentual:+.2f}%".replace(".", ",")
        coluna.metric(f"Crescimento em {dias} dias", formatar_variacao(diferenca), delta=delta)

    st.caption("O crescimento compara os streams acumulados com os valores de exatamente 7 ou 30 dias antes do último registro. Um traço indica que a comparação ainda não está disponível.")

    if len(dados) < 2:
        st.info("Há apenas uma data registrada neste período. O primeiro ponto já está disponível; a evolução aparecerá conforme novas atualizações forem armazenadas.")

    st.markdown("#### Evolução dos streams acumulados")
    grafico_historico(dados, "streams", "Streams acumulados", "#61e7be")

    st.markdown("#### Evolução dos streams diários")
    if dados["daily"].notna().any():
        grafico_historico(dados, "daily", "Streams diários", "#70a9ff")
    else:
        st.info("Não há dados de streams diários disponíveis neste período.")

    st.caption("Os pontos representam observações reais. Datas sem coleta não são preenchidas nem tratadas como zero.")
    tabela = dados[["data_atualizacao", "streams", "daily", "tipo"]].sort_values("data_atualizacao", ascending=False)
    tabela = tabela.rename(columns={"data_atualizacao": "Data", "streams": "Streams", "daily": "Daily", "tipo": "Crédito"})
    st.dataframe(tabela, hide_index=True, use_container_width=True, column_config={
        "Data": st.column_config.DateColumn("Data da fonte", format="DD/MM/YYYY"),
        "Streams": st.column_config.NumberColumn("Streams acumulados", format="localized"),
        "Daily": st.column_config.NumberColumn("Daily", format="localized")
    })
    st.download_button("Baixar histórico CSV", tabela.to_csv(index=False).encode("utf-8-sig"),
                       file_name="musicmetrics_historico.csv", mime="text/csv", key="download_historico")


def rodape():
    st.markdown('<div class="mm-footer">MUSICMETRICS / V0.2 &nbsp;·&nbsp; Dados: Kworb &nbsp;·&nbsp; Projeto independente, sem vínculo com o Spotify.</div>', unsafe_allow_html=True)


try:
    with st.spinner("Carregando catálogo de artistas..."):
        artistas = obter_catalogo()
except Exception as erro:
    st.error(f"Não foi possível carregar o catálogo: {erro}")
    st.stop()

st.caption(f"{formatar_numero(len(artistas))} artistas no catálogo • Fonte: Kworb")
pesquisa = st.text_input("Buscar artista", placeholder="Ex.: Anitta, Taylor Swift, Ludmilla...", key="busca")

if pesquisa.strip():
    termo = normalizar(pesquisa.strip())
    resultados = [url for url, nome in artistas.items() if termo in normalizar(nome)]
    resultados.sort(key=lambda url: (normalizar(artistas[url]) != termo, not normalizar(artistas[url]).startswith(termo), normalizar(artistas[url])))
    if resultados:
        st.caption(f"{len(resultados)} resultado(s). Selecione o artista desejado.")
        # URLs como valores para distinguir artistas de mesmo nome.
        selecionado = st.selectbox("Resultados", resultados,
                                   format_func=lambda url: artistas[url], key="resultado")
        if st.button("Abrir perfil", type="primary"):
            st.session_state["artista_url"] = selecionado
    else:
        st.info("Artista não encontrado neste catálogo. A cobertura depende da fonte.")
else:
    st.caption("Pesquise pelo nome para abrir um perfil.")

url = st.session_state.get("artista_url")
if not url or url not in artistas:
    st.markdown("#### Explore os dados")
    c1, c2, c3 = st.columns(3)
    c1.metric("Plataforma ativa", "Spotify")
    c2.metric("Artistas no catálogo", formatar_numero(len(artistas)))
    c3.metric("Fonte", "Kworb")
    st.info("Os perfis do YouTube e os charts da Apple Music serão integrados em versões futuras.")
    rodape()
    st.stop()

nome = artistas[url]
try:
    with st.spinner(f"Consultando {nome}..."):
        df, atualizacao = obter_musicas(url)
except Exception as erro:
    st.error(f"Não foi possível consultar o artista: {erro}")
    st.stop()

if atualizacao:
    try:
        data_fonte = datetime.strptime(atualizacao, "%Y/%m/%d").date()
        data_texto = data_fonte.strftime("%d/%m/%Y")
        dias = (date.today() - data_fonte).days
    except ValueError:
        data_texto, dias = atualizacao, None
else:
    data_texto, dias = "Indisponível", None

st.markdown(f'<div class="mm-artist"><div class="mm-avatar">{escape(nome[:1].upper())}</div><div><div class="mm-kicker">Perfil do artista / Spotify</div><h2>{escape(nome)}</h2><small>Dados da fonte: {escape(data_texto)}</small></div></div>', unsafe_allow_html=True)
if dias is not None and dias > 2:
    st.warning(f"A fonte está há {dias} dias sem atualizar este artista. Os dados não representam necessariamente o desempenho atual.")
if df.empty:
    st.warning("Nenhuma faixa encontrada na página do artista.")
    rodape()
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Faixas listadas", formatar_numero(len(df)))
c2.metric("Maior total em uma faixa", formatar_numero(df["Streams"].max()))
c3.metric("Maior daily em uma faixa", formatar_numero(df["Daily"].max()))
c4.metric("Como principal", formatar_numero((df["Tipo"] == "Principal").sum()))

spotify, historico_tab, youtube, apple = st.tabs(["Spotify", "Histórico Spotify", "YouTube", "Apple Music"])
with spotify:
    st.markdown("### Desempenho das faixas")
    col_a, col_b = st.columns([2, 1])
    with col_a:
        tipo = st.radio("Crédito do artista", ["Todas", "Principal", "Participação"], horizontal=True)
    with col_b:
        metrica = st.selectbox("Ordenar por", ["Streams", "Daily"], format_func=lambda x: "Streams acumulados" if x == "Streams" else "Streams diários")
    dados = df.copy()
    if tipo != "Todas":
        dados = dados[dados["Tipo"] == tipo]
    dados = dados.sort_values(metrica, ascending=False, na_position="last")

    top = dados.dropna(subset=[metrica]).head(10).copy()
    if not top.empty:
        # A posição diferencia títulos iguais sem somar gravações distintas.
        top["Faixa"] = [f"{i+1}. {m}" for i, m in enumerate(top["Musica"])]
        top[metrica] = top[metrica].astype(float)
        fig = px.bar(top.iloc[::-1], x=metrica, y="Faixa", orientation="h",
                     labels={metrica: "Reproduções", "Faixa": ""},
                     color_discrete_sequence=["#61e7be"])
        fig.update_layout(height=380, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          margin=dict(l=10, r=20, t=10, b=15), font=dict(color="#c6d4e2"),
                          xaxis=dict(gridcolor="#29384a", tickformat="~s"), yaxis=dict(automargin=True),
                          bargap=0.28, showlegend=False)
        fig.update_traces(hovertemplate="%{y}<br>%{x:,.0f}<extra></extra>")
        st.plotly_chart(fig, theme=None, use_container_width=True, config={"displaylogo": False})
    else:
        st.info("Não há valores disponíveis para esta métrica e filtro.")

    st.markdown("### Discografia em números")
    faixa = st.text_input("Filtrar por título", placeholder="Encontre uma música...", key="busca_faixa")
    if faixa.strip():
        dados = dados[dados["Musica"].map(normalizar).str.contains(normalizar(faixa.strip()), regex=False)]
    tabela = dados[["Musica", "Streams", "Daily", "Tipo"]].rename(columns={"Musica": "Música", "Tipo": "Crédito"})
    st.dataframe(tabela, hide_index=True, height=450, use_container_width=True, column_config={
        "Streams": st.column_config.NumberColumn("Streams acumulados", format="localized"),
        "Daily": st.column_config.NumberColumn("Daily", format="localized")
    })
    st.caption(f"{len(tabela)} registros exibidos. Células vazias indicam dados indisponíveis, não zero. Títulos repetidos são preservados; os totais gerais ainda não são calculados.")
    st.download_button("Baixar tabela CSV", tabela.to_csv(index=False).encode("utf-8-sig"), file_name="musicmetrics_faixas.csv", mime="text/csv")
    st.markdown(f"[Consultar página original no Kworb]({url})")
with historico_tab:
    mostrar_historico(url, nome)
with youtube:
    st.info("Em desenvolvimento: visualizações de vídeos, totais e diárias, separadas dos streams do Spotify.")
with apple:
    st.info("Em desenvolvimento: posições nos charts da Apple Music por país. Posições não serão somadas a reproduções.")

rodape()
