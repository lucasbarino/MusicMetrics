
import pandas as pd
import unicodedata

from catalogo import carregar_artistas, carregar_musicas
from albuns import obter_albuns
from faixas_album import obter_faixas


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())

    texto = "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )

    return " ".join(texto.split())


def calcular_album(faixas, df):
    df = df.copy()
    df["Normalizado"] = df["Musica"].map(normalizar)

    resultados = []
    utilizados = set()

    for faixa in faixas:
        titulo = faixa["titulo"]

        encontrados = df[
            df["Normalizado"] == normalizar(titulo)
        ]

        streams = None
        daily = None

        if len(encontrados) == 1:
            musica = encontrados.iloc[0]
            id_musica = musica["ID"]

            if pd.notna(id_musica) and id_musica not in utilizados:
                streams = musica["Streams"]
                daily = musica["Daily"]
                utilizados.add(id_musica)

        resultados.append({
            "Numero": faixa["numero"],
            "Musica": titulo,
            "Streams": streams,
            "Daily": daily
        })

    tabela = pd.DataFrame(resultados)

    for coluna in ["Streams", "Daily"]:
        tabela[coluna] = tabela[coluna].astype("Int64")

    return tabela


if __name__ == "__main__":
    id_artista = "4F4pp8NUW08JuXwnoxglpN"

    artistas = carregar_artistas()

    url = next(
        url for url in artistas
        if url.endswith(f"{id_artista}_songs.html")
    )

    df = carregar_musicas(url)
    albuns = obter_albuns(id_artista)

    if albuns:
        for album in albuns:
            if album["titulo"] == "Más Cara":
                faixas = obter_faixas(album["id"])

                if not faixas:
                    print("Faixas indisponiveis.")
                    break

                tabela = calcular_album(faixas, df)

                print("\nAlbum:", album["titulo"])
                print(tabela.to_string(index=False))

                print("\nFaixas com streams:",
                      tabela["Streams"].count(),
                      "de", len(tabela))

                print("Faixas com daily:",
                      tabela["Daily"].count(),
                      "de", len(tabela))

                print("Streams encontrados:",
                      tabela["Streams"].sum(min_count=1))

                print("Daily encontrado:",
                      tabela["Daily"].sum(min_count=1))

                break
