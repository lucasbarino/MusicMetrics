
import requests
import pandas as pd
import re
from bs4 import BeautifulSoup


def carregar_videos(url):
    resposta = requests.get(url, timeout=30)
    resposta.raise_for_status()
    resposta.encoding = "utf-8"

    soup = BeautifulSoup(resposta.text, "html.parser")
    videos = []

    for tabela in soup.find_all("table"):
        cabecalho = [th.get_text(strip=True)
                     for th in tabela.find_all("th")]

        if "Video" not in cabecalho:
            continue

        for linha in tabela.find_all("tr"):
            colunas = linha.find_all("td")

            if len(colunas) != 4:
                continue

            titulo = colunas[0].get_text(strip=True)
            views = colunas[1].get_text(strip=True)
            daily = colunas[2].get_text(strip=True)
            publicado = colunas[3].get_text(strip=True)

            if titulo.startswith("*"):
                tipo = "Participação"
                titulo = titulo[1:].strip()
            else:
                tipo = "Principal"

            link = colunas[0].find("a", href=True)
            id_video = None

            if link:
                encontrado = re.search(
                    r"video/([a-zA-Z0-9_-]{11})\.html",
                    link["href"]
                )

                if encontrado:
                    id_video = encontrado.group(1)

            videos.append([
                titulo, views, daily,
                publicado, tipo, id_video
            ])

    df = pd.DataFrame(
        videos,
        columns=[
            "Video", "Views", "Daily",
            "Publicado", "Tipo", "ID"
        ]
    )

    for coluna in ["Views", "Daily"]:
        df[coluna] = pd.to_numeric(
            df[coluna].str.replace(",", ""),
            errors="coerce"
        ).astype("Int64")

    return df


if __name__ == "__main__":
    url = "https://kworb.net/youtube/artist/anitta.html"

    df = carregar_videos(url)

    print("Videos encontrados:", len(df))
    print(df.head(20).to_string(index=False))
