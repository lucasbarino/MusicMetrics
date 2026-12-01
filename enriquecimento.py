
import requests

from cache import consultar_cache, salvar_cache
from metadados import buscar_artista
from fotos import buscar_foto
from musicas_mb import buscar_musica
from capas import buscar_capa


def obter_com_cache(tipo, id_spotify, funcao, *args):
    dados = consultar_cache(tipo, id_spotify)

    if dados:
        print(f"Cache encontrado: {tipo}")
        return dados

    print(f"Consultando API: {tipo}")

    try:
        dados = funcao(*args)
    except requests.RequestException:
        print(f"API temporariamente indisponivel: {tipo}")
        return None

    if dados:
        salvar_cache(tipo, id_spotify, dados)

    return dados


def obter_artista(id_spotify):
    return obter_com_cache(
        "artista", id_spotify,
        buscar_artista, id_spotify
    )


def obter_foto(id_spotify):
    artista = obter_artista(id_spotify)

    if not artista:
        return None

    for relacao in artista.get("relations", []):
        if relacao["type"] == "wikidata":
            url = relacao["url"]["resource"]
            id_wikidata = url.rstrip("/").split("/")[-1]

            return obter_com_cache(
                "foto", id_spotify,
                buscar_foto, id_wikidata
            )

    return None


def obter_capa(id_spotify, titulo, id_artista_mb):
    capa = consultar_cache("capa", id_spotify)

    if capa:
        print("Cache encontrado: capa")
        return capa

    musica = obter_com_cache(
        "gravacao", id_spotify,
        buscar_musica,
        id_spotify, titulo, id_artista_mb
    )

    if not musica:
        return None

    return obter_com_cache(
        "capa", id_spotify,
        buscar_capa, musica["id"], titulo
    )


if __name__ == "__main__":
    foto = obter_foto("4F4pp8NUW08JuXwnoxglpN")

    if foto:
        for chave, valor in foto.items():
            print(chave, ":", valor)
    else:
        print("Foto indisponivel.")

    capa = obter_capa(
        "3FkeNbs9Zeiqkr3WkbOiGp",
        "Envolver",
        "d606b860-cc03-4959-a3fd-3a24bccf2560"
    )

    if capa:
        for chave, valor in capa.items():
            print(chave, ":", valor)
    else:
        print("Capa indisponivel.")