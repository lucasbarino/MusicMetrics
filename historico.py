import sys
import pandas as pd
from catalogo import carregar_artistas, carregar_musicas
from database import conectar

artistas = carregar_artistas()

if len(sys.argv) > 1:
    pesquisa = " ".join(sys.argv[1:]).strip()
else:
    pesquisa = input("Digite o nome do artista: ").strip()          

resultados = [
    (url, nome)
    for url, nome in artistas.items()
    if nome.casefold() == pesquisa.casefold()
]

if len(resultados) != 1:
    raise SystemExit("Artista não encontrado ou nome ambíguo.")

url, nome = resultados[0]

id_artista = url.split("/")[-1].replace("_songs.html", "")

df = carregar_musicas(url)
data = df.attrs.get("atualizacao")

if not data:
    raise SystemExit("Data de atualização indisponível.")

data = data.replace("/", "-")

musicas = []
registros = []

for _, linha in df.iterrows():
    if pd.isna(linha["ID"]) or pd.isna(linha["Streams"]):
        continue

    id_musica = linha["ID"]
    titulo = linha["Musica"]
    streams = int(linha["Streams"])
    daily = None if pd.isna(linha["Daily"]) else int(linha["Daily"])
    tipo = linha["Tipo"]

    musicas.append((id_musica, titulo))

    registros.append((
        id_artista, id_musica, data,
        streams, daily, tipo
    ))

with conectar() as conexao:
    with conexao.cursor() as cursor:

        cursor.execute("""
            INSERT INTO artista (id_artista, nome)
            VALUES (%s, %s)
            ON CONFLICT DO NOTHING
        """, (id_artista, nome))

        cursor.executemany("""
            INSERT INTO musica (id_musica, titulo)
            VALUES (%s, %s)
            ON CONFLICT DO NOTHING
        """, musicas)

        cursor.executemany("""
            INSERT INTO historico_spotify
            (id_artista, id_musica, data_atualizacao,
             streams, daily, tipo)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
        """, registros)

        quantidade = cursor.rowcount

print("Artista:", nome)
print("Data:", data)
print("Novos registros salvos:", quantidade)
