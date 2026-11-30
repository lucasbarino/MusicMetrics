
import requests
from musicas_mb import consultar_api, headers


def buscar_capa(id_gravacao, titulo):
    lancamentos = []
    offset = 0

    while True:
        dados = consultar_api("release", {
            "recording": id_gravacao,
            "inc": "release-groups",
            "status": "official",
            "limit": 100,
            "offset": offset,
            "fmt": "json"
        })

        if dados is None:
            return None

        pagina = dados.get("releases", [])
        lancamentos.extend(pagina)
        offset += len(pagina)

        if not pagina or offset >= dados.get("release-count", 0):
            break

    grupos = {}

    for lancamento in lancamentos:
        grupo = lancamento.get("release-group", {})
        tipo = grupo.get("primary-type")
        secundarios = grupo.get("secondary-types") or []

        if tipo not in ["Single", "Album", "EP"]:
            continue

        if secundarios:
            continue

        if tipo == "Single" and grupo["title"].casefold() != titulo.casefold():
            continue

        grupos[grupo["id"]] = grupo

    prioridade = {"Single": 0, "Album": 1, "EP": 2}

    ordenados = sorted(
        grupos.values(),
        key=lambda g: (
            prioridade[g["primary-type"]],
            g.get("first-release-date") or "9999"
        )
    )

    for grupo in ordenados:
        url = f"https://coverartarchive.org/release-group/{grupo['id']}"

        try:
            resposta = requests.get(
                url, headers=headers, timeout=20
            )

            if resposta.status_code == 404:
                continue

            resposta.raise_for_status()

            for imagem in resposta.json().get("images", []):
                if imagem.get("front"):
                    return {
                        "lancamento": grupo["title"],
                        "tipo": grupo["primary-type"],
                        "data": grupo.get("first-release-date"),
                        "capa": imagem.get("thumbnails", {}).get(
                            "250", imagem["image"]
                        ),
                        "fonte": url
                    }

        except requests.RequestException:
            print("Cover Art Archive indisponivel.")
            return None

    return None


if __name__ == "__main__":
    capa = buscar_capa(
        "bd81109f-5975-45cd-8c1f-a577563eb72a",
        "Envolver"
    )

    if capa:
        for chave, valor in capa.items():
            print(chave, ":", valor)
    else:
        print("Capa indisponivel.")
