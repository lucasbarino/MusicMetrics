from datetime import date, datetime
from html import escape
import unicodedata

import pandas as pd
import plotly.express as px
import streamlit as st

from catalogo import carregar_artistas, carregar_musicas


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


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def formatar_numero(valor):
    if pd.isna(valor):
        return "—"
    return f"{int(valor):,}".replace(",", ".")


def rodape():
    st.markdown('<div class="mm-footer">MUSICMETRICS / V0.1 &nbsp;·&nbsp; Dados: Kworb &nbsp;·&nbsp; Projeto independente, sem vínculo com o Spotify.</div>', unsafe_allow_html=True)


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

spotify, youtube, apple = st.tabs(["Spotify", "YouTube", "Apple Music"])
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
    tabela = dados.rename(columns={"Musica": "Música", "Tipo": "Crédito", "Duplicada": "Título repetido"})
    st.dataframe(tabela, hide_index=True, height=450, use_container_width=True, column_config={
        "Streams": st.column_config.NumberColumn("Streams acumulados", format="localized"),
        "Daily": st.column_config.NumberColumn("Daily", format="localized"),
        "Título repetido": st.column_config.CheckboxColumn("Título repetido"),
    })
    st.caption(f"{len(tabela)} registros exibidos. Células vazias indicam dados indisponíveis, não zero. Títulos repetidos são preservados; os totais gerais ainda não são calculados.")
    st.download_button("Baixar tabela CSV", tabela.to_csv(index=False).encode("utf-8-sig"), file_name="musicmetrics_faixas.csv", mime="text/csv")
    st.markdown(f"[Consultar página original no Kworb]({url})")
with youtube:
    st.info("Em desenvolvimento: visualizações de vídeos, totais e diárias, separadas dos streams do Spotify.")
with apple:
    st.info("Em desenvolvimento: posições nos charts da Apple Music por país. Posições não serão somadas a reproduções.")

rodape()
