
from musicas_mb import consultar_api
from enriquecimento import obter_com_cache
from albuns import obter_albuns


def buscar_faixas(id_album):
    dados = consultar_api("release", {
        "release-group": id_album,
        "status": "official",
        "inc": "media",
        "limit": 100,
        "fmt": "json"
    })

    if not dados:
        return None

    lancamentos = dados.get("releases", [])

    if not lancamentos:
        return None

    lancamentos.sort(
        key=lambda r: r.get("date") or "9999"
    )

    escolhido = lancamentos[0]

    dados = consultar_api(
        f"release/{escolhido['id']}",
        {
            "inc": "recordings",
            "fmt": "json"
        }
    )

    if not dados:
        return None

    faixas = []

    for disco in dados.get("media", []):
        for faixa in disco.get("tracks", []):
            faixas.append({
                "disco": disco["position"],
                "numero": faixa["position"],
                "titulo": faixa["title"],
                "id_gravacao": faixa["recording"]["id"],
                "duracao": faixa.get("length")
            })

    return faixas


def obter_faixas(id_album):
    return obter_com_cache(
        "faixas_album",
        id_album,
        buscar_faixas,
        id_album
    )


if __name__ == "__main__":
    albuns = obter_albuns("4F4pp8NUW08JuXwnoxglpN")

    if albuns:
        for album in albuns:
            if album["titulo"] == "Más Cara":
                faixas = obter_faixas(album["id"])

                if faixas:
                    print("\nAlbum:", album["titulo"])
                    print("Total de faixas:", len(faixas))

                    for faixa in faixas:
                        print(faixa["numero"], faixa["titulo"])
                else:
                    print("Faixas indisponiveis.")

                break
