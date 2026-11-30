
import requests
import time

headers = {
    "User-Agent": "MusicMetrics/0.2 (https://github.com/lucasbarino/MusicMetrics)"
}


def consultar_api(endpoint, parametros):
    for tentativa in range(3):
        time.sleep(1.2)

        resposta = requests.get(
            f"https://musicbrainz.org/ws/2/{endpoint}",
            params=parametros,
            headers=headers,
            timeout=30
        )

        if resposta.status_code == 404:
            return {}

        if resposta.status_code in [429, 503]:
            if tentativa == 2:
                print("MusicBrainz temporariamente indisponivel.")
                return None

            print("Servidor ocupado. Nova tentativa...")
            time.sleep(10 * (tentativa + 1))
            continue

        resposta.raise_for_status()
        return resposta.json()


def buscar_musica(id_spotify, titulo, id_artista):
    dados = consultar_api("url", {
        "resource": f"https://open.spotify.com/track/{id_spotify}",
        "inc": "recording-rels",
        "fmt": "json"
    })

    if dados is None:
        return None

    gravacoes = {
        r["recording"]["id"]: r["recording"]
        for r in dados.get("relations", [])
        if "recording" in r
    }

    if len(gravacoes) == 1:
        print("Encontrada pelo ID do Spotify.")
        return next(iter(gravacoes.values()))

    print("Buscando pelo titulo e artista...")

    dados = consultar_api("recording", {
        "query": f'recording:"{titulo}" AND arid:{id_artista}',
        "fmt": "json",
        "limit": 25
    })

    if dados is None:
        return None

    candidatos = {
        r["id"]: r
        for r in dados.get("recordings", [])
        if r["title"].casefold() == titulo.casefold()
    }

    if len(candidatos) > 1 and "mix" not in titulo.casefold():
        candidatos = {
            chave: musica
            for chave, musica in candidatos.items()
            if not (
                "dj" in (musica.get("disambiguation") or "").casefold()
                and "mix" in (musica.get("disambiguation") or "").casefold()
            )
        }

    if len(candidatos) == 1:
        print("Correspondencia por titulo e artista.")
        return next(iter(candidatos.values()))

    print("Correspondencias encontradas:", len(candidatos))

    for musica in candidatos.values():
        print("Titulo:", musica["title"])
        print("ID:", musica["id"])
        print("Duracao:", musica.get("length"))
        print("Descricao:", musica.get("disambiguation"))
        print("Lancamento:", musica.get("first-release-date"))

        for album in musica.get("releases", []):
            print("Album ou single:", album["title"])

    return None


if __name__ == "__main__":
    musica = buscar_musica(
        "3FkeNbs9Zeiqkr3WkbOiGp",
        "Envolver",
        "d606b860-cc03-4959-a3fd-3a24bccf2560"
    )

    if musica:
        print("Musica:", musica["title"])
        print("MusicBrainz ID:", musica["id"])
    else:
        print("Busca encerrada sem musica selecionada.")
