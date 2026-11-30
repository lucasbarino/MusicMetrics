import requests
import pandas as pd
import re
import json
from pathlib import Path
import time
from bs4 import BeautifulSoup
from urllib.parse import urljoin


def baixar_artistas():
    urls = ["https://kworb.net/spotify/artists.html",
            "https://kworb.net/spotify/listeners.html"]

    for i in range(2, 12):
        urls.append(f"https://kworb.net/spotify/listeners{i}.html")

    artistas = {}

    for url in urls:
        print("Carregando:", url)

        resposta = requests.get(url, timeout=30)
        resposta.raise_for_status()
        resposta.encoding = "utf-8"

        soup = BeautifulSoup(resposta.text, "html.parser")

        for link in soup.select("table a[href]"):
            endereco = link["href"]

            if endereco.endswith("_songs.html"):
                nome = link.get_text(strip=True)
                artistas[urljoin(url, endereco)] = nome

        time.sleep(2)

    return artistas


def carregar_artistas():
    arquivo = Path(__file__).with_name("catalogo_cache.json")

    if arquivo.exists():
        idade = time.time() - arquivo.stat().st_mtime

        if idade < 86400:
            with open(arquivo, "r", encoding="utf-8") as f:
                print("Carregando catálogo salvo...")
                return json.load(f)

    artistas = baixar_artistas()

    with open(arquivo, "w", encoding="utf-8") as f:
        json.dump(artistas, f, ensure_ascii=False)

    return artistas


def carregar_musicas(url):
    resposta = requests.get(url, timeout=30)
    resposta.raise_for_status()
    resposta.encoding = "utf-8"

    soup = BeautifulSoup(resposta.text, "html.parser")
    musicas = []

    data = re.search(r"Last updated:\s*(\d{4}/\d{2}/\d{2})", soup.get_text(" "))
    atualizacao = data.group(1) if data else None

    if data:
        print("Última atualização:", atualizacao)
    else:
        print("Data de atualização indisponível")

    for tabela in soup.find_all("table"):
        cabecalho = [th.get_text(strip=True)
                     for th in tabela.find_all("th")]

        if "Song Title" not in cabecalho:
            continue

        for linha in tabela.find_all("tr"):
            colunas = linha.find_all("td")

            if len(colunas) == 3:
                musica = colunas[0].get_text(strip=True)
                streams = colunas[1].get_text(strip=True)
                daily = colunas[2].get_text(strip=True)

                if musica.startswith("*"):
                    tipo = "Participação"
                    musica = musica[1:].strip()
                else:
                    tipo = "Principal"

                link = colunas[0].find("a", href=True)
                id_musica = None

                if link:
                    id_encontrado = re.search(
                        r"/track/([a-zA-Z0-9]{22})",
                        link["href"]
                    )

                    if id_encontrado:
                        id_musica = id_encontrado.group(1)

                musicas.append([musica, streams, daily, tipo, id_musica])

    df = pd.DataFrame(
        musicas,
        columns=["Musica", "Streams", "Daily", "Tipo", "ID"]
    )

    for coluna in ["Streams", "Daily"]:
        df[coluna] = pd.to_numeric(
            df[coluna].str.replace(",", ""),
            errors="coerce"
        ).astype("Int64")

    df["Duplicada"] = df.duplicated(subset=["Musica"], keep=False)
    df.attrs["atualizacao"] = atualizacao

    return df


if __name__ == "__main__":
    artistas = carregar_artistas()

    print("Artistas encontrados:", len(artistas))
    pesquisa = input("Pesquise um artista: ").strip()

    resultados = [
        (url, nome)
        for url, nome in artistas.items()
        if pesquisa and pesquisa.casefold() in nome.casefold()
    ]

    if not resultados:
        print("Nenhum artista encontrado.")
    else:
        for i, (url, nome) in enumerate(resultados, 1):
            print(i, "-", nome)

        escolha = int(input("Escolha o artista: "))

        if 1 <= escolha <= len(resultados):
            url, nome = resultados[escolha - 1]
            df = carregar_musicas(url)
            print("\nArtista:", nome)
            print("Musicas encontradas:", len(df))
            print(df.head(20).to_string(index=False))
        else:
            print("Opcao invalida.")
