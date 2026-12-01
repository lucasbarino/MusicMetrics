
import requests
import pandas as pd
import re
from bs4 import BeautifulSoup


def carregar_ranking(pais="global"):
    url = f"https://kworb.net/spotify/country/{pais}_daily.html"

    resposta = requests.get(url, timeout=30)
    resposta.raise_for_status()
    resposta.encoding = "utf-8"

    soup = BeautifulSoup(resposta.text, "html.parser")

    data = re.search(
        r"(\d{4}/\d{2}/\d{2})",
        soup.get_text(" ")
    )

    ranking = []

    for tabela in soup.find_all("table"):
        cabecalho = [
            th.get_text(strip=True)
            for th in tabela.find_all("th")
        ]

        if "Artist and Title" not in cabecalho:
            continue

        for linha in tabela.find_all("tr"):
            colunas = linha.find_all("td")

            if len(colunas) != 11:
                continue

            ranking.append([
                c.get_text(" ", strip=True)
                for c in colunas
            ])

    df = pd.DataFrame(ranking, columns=[
        "Posicao",
        "Variacao",
        "Artista e Musica",
        "Dias",
        "Pico",
        "Vezes no pico",
        "Streams",
        "Variacao streams",
        "Streams 7 dias",
        "Variacao 7 dias",
        "Total no chart"
    ])

    numericas = [
        "Posicao", "Dias", "Pico",
        "Streams", "Variacao streams",
        "Streams 7 dias", "Variacao 7 dias",
        "Total no chart"
    ]

    for coluna in numericas:
        df[coluna] = pd.to_numeric(
            df[coluna].str.replace(",", ""),
            errors="coerce"
        ).astype("Int64")

    df.attrs["atualizacao"] = data.group(1) if data else None

    return df


if __name__ == "__main__":
    df = carregar_ranking()

    print("Atualizacao:", df.attrs["atualizacao"])
    print("Musicas encontradas:", len(df))

    print(df.head(20).to_string(index=False))
