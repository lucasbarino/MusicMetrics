
import requests
import time

headers = {
    "User-Agent": "MusicMetrics/0.2 (https://github.com/lucasbarino/MusicMetrics)"
}


def consultar_api(url, parametros):
    for tentativa in range(3):
        time.sleep(2)

        resposta = requests.get(
            url,
            params=parametros,
            headers=headers,
            timeout=30
        )

        if resposta.status_code == 404:
            return None

        if resposta.status_code in [429, 502, 503, 504]:
            espera = 10 * (tentativa + 1)

            print("Servidor temporariamente indisponível.")

            if tentativa < 2:
                print(f"Nova tentativa em {espera} segundos...")
                time.sleep(espera)

            continue

        resposta.raise_for_status()

        return resposta.json()

    raise RuntimeError("MusicBrainz indisponível após 3 tentativas.")


def buscar_artista(id_spotify):
    dados = consultar_api(
        "https://musicbrainz.org/ws/2/url",
        {
            "resource": f"https://open.spotify.com/artist/{id_spotify}",
            "inc": "artist-rels",
            "fmt": "json"
        }
    )

    if not dados:
        return None

    artistas = [
        relacao["artist"]
        for relacao in dados.get("relations", [])
        if "artist" in relacao
    ]

    if len(artistas) != 1:
        return None

    id_musicbrainz = artistas[0]["id"]

    return consultar_api(
        f"https://musicbrainz.org/ws/2/artist/{id_musicbrainz}",
        {
            "inc": "url-rels",
            "fmt": "json"
        }
    )


if __name__ == "__main__":
    try:
        artista = buscar_artista("4F4pp8NUW08JuXwnoxglpN")

        if artista:
            print("Nome:", artista.get("name"))
            print("MusicBrainz ID:", artista.get("id"))
            print("Pais:", artista.get("country"))

            for relacao in artista.get("relations", []):
                if relacao["type"] == "wikidata":
                    print("Wikidata:", relacao["url"]["resource"])
        else:
            print("Artista nao encontrado.")

    except (requests.RequestException, RuntimeError) as erro:
        print("Não foi possível consultar o MusicBrainz:", erro)
