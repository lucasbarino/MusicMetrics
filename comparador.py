import pandas as pd

from catalogo import carregar_artistas, carregar_musicas
from ranking_artistas import ranking_streams, ranking_ouvintes


def localizar_artista(nome, artistas):
    resultados = [
        url for url, artista in artistas.items()
        if artista.casefold() == nome.casefold()
    ]

    if len(resultados) == 1:
        return resultados[0]

    return None


def buscar_valor(tabela, nome, coluna):
    resultado = tabela[
        tabela["Artista"].str.casefold() == nome.casefold()
    ]

    if len(resultado) == 1:
        return resultado.iloc[0][coluna]

    return None


def comparar_artistas(nome1, nome2):
    artistas = carregar_artistas()
    streams = ranking_streams()
    ouvintes = ranking_ouvintes()

    resultados = {}

    for nome in [nome1, nome2]:
        url = localizar_artista(nome, artistas)

        if not url:
            print("Artista nao encontrado ou ambiguo:", nome)
            return None

        df = carregar_musicas(url)
        atualizacao = df.attrs.get("atualizacao")

        faixas = df.dropna(subset=["ID"])
        faixas = faixas.drop_duplicates(subset=["ID"])

        resultados[nome] = {
            "Streams acumulados": buscar_valor(
                streams, nome, "Streams"
            ),
            "Streams diarios": buscar_valor(
                streams, nome, "Daily"
            ),
            "Ouvintes mensais": buscar_valor(
                ouvintes, nome, "Ouvintes"
            ),
            "Recorde de ouvintes": buscar_valor(
                ouvintes, nome, "Recorde"
            ),
            "Faixas listadas": len(faixas),
            "Faixas acima de 100M": (
                faixas["Streams"] >= 100000000
            ).sum(),
            "Faixas acima de 1B": (
                faixas["Streams"] >= 1000000000
            ).sum(),
            "Atualizacao das faixas": atualizacao
        }

    return pd.DataFrame(resultados)


if __name__ == "__main__":
    nome1 = input("Primeiro artista: ").strip()
    nome2 = input("Segundo artista: ").strip()

    tabela = comparar_artistas(nome1, nome2)

    if tabela is not None:
        print("\nCOMPARACAO DE ARTISTAS")
        print(tabela.to_string())
