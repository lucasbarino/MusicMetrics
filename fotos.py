
import requests
from bs4 import BeautifulSoup

headers = {
    "User-Agent": "MusicMetrics/0.2 (https://github.com/lucasbarino/MusicMetrics)"
}


def buscar_foto(id_wikidata):
    url = f"https://www.wikidata.org/wiki/Special:EntityData/{id_wikidata}.json"

    resposta = requests.get(url, headers=headers, timeout=30)
    resposta.raise_for_status()

    dados = resposta.json()
    propriedades = dados["entities"][id_wikidata]["claims"]

    imagens = propriedades.get("P18", [])

    if not imagens:
        return None

    arquivo = imagens[0]["mainsnak"]["datavalue"]["value"]

    resposta = requests.get(
        "https://commons.wikimedia.org/w/api.php",
        params={
            "action": "query",
            "titles": f"File:{arquivo}",
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": 500,
            "format": "json"
        },
        headers=headers,
        timeout=30
    )

    resposta.raise_for_status()

    paginas = resposta.json()["query"]["pages"]
    pagina = next(iter(paginas.values()))

    if "imageinfo" not in pagina:
        return None

    imagem = pagina["imageinfo"][0]
    metadados = imagem.get("extmetadata", {})

    autor = metadados.get("Artist", {}).get("value", "")

    return {
        "foto": imagem.get("thumburl", imagem["url"]),
        "fonte": imagem["descriptionurl"],
        "autor": BeautifulSoup(autor, "html.parser").get_text(),
        "licenca": metadados.get("LicenseShortName", {}).get("value"),
        "licenca_url": metadados.get("LicenseUrl", {}).get("value")
    }


if __name__ == "__main__":
    foto = buscar_foto("Q25432114")

    if foto:
        for chave, valor in foto.items():
            print(chave, ":", valor)
    else:
        print("Fotografia indisponível.")
