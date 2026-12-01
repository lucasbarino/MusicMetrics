
from musicas_mb import consultar_api
from enriquecimento import obter_artista, obter_com_cache


def buscar_albuns(id_artista_mb):
    albuns = {}
    offset = 0

    while True:
        dados = consultar_api("release-group", {
            "artist": id_artista_mb,
            "limit": 100,
            "offset": offset,
            "fmt": "json"
        })

        if dados is None:
            return None

        grupos = dados.get("release-groups", [])

        for grupo in grupos:
            tipo = grupo.get("primary-type")

            if tipo not in ["Album", "Single", "EP"]:
                continue

            albuns[grupo["id"]] = {
                "id": grupo["id"],
                "titulo": grupo["title"],
                "tipo": tipo,
                "data": grupo.get("first-release-date"),
                "categorias": grupo.get("secondary-types", [])
            }

        offset += len(grupos)

        if not grupos or offset >= dados.get("release-group-count", 0):
            break

    return sorted(
        albuns.values(),
        key=lambda album: album["data"] or "",
        reverse=True
    )


def obter_albuns(id_spotify):
    artista = obter_artista(id_spotify)

    if not artista:
        return None

    return obter_com_cache(
        "albuns",
        id_spotify,
        buscar_albuns,
        artista["id"]
    )


if __name__ == "__main__":
    albuns = obter_albuns("4F4pp8NUW08JuXwnoxglpN")

    if albuns:
        print("\nLancamentos encontrados:", len(albuns))

        for album in albuns:
            print(
                album["data"],
                "|",
                album["tipo"],
                "|",
                album["titulo"]
            )
    else:
        print("Discografia indisponivel.")
