
from database import conectar
from psycopg.types.json import Jsonb


def consultar_cache(tipo, id_spotify):
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute("""
                SELECT dados
                FROM cache_metadados
                WHERE tipo = %s AND id_spotify = %s
            """, (tipo, id_spotify))

            resultado = cursor.fetchone()

    if resultado:
        return resultado[0]

    return None


def salvar_cache(tipo, id_spotify, dados):
    if not dados:
        return

    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute("""
                SELECT pg_database_size(current_database())
            """)

            if cursor.fetchone()[0] >= 400 * 1024 * 1024:
                print("Limite de armazenamento atingido.")
                return

            cursor.execute("""
                INSERT INTO cache_metadados
                    (tipo, id_spotify, dados)
                VALUES (%s, %s, %s)
                ON CONFLICT (tipo, id_spotify)
                DO UPDATE SET
                    dados = EXCLUDED.dados,
                    atualizado_em = NOW()
            """, (tipo, id_spotify, Jsonb(dados)))


if __name__ == "__main__":
    from metadados import buscar_artista

    id_artista = "4F4pp8NUW08JuXwnoxglpN"

    dados = consultar_cache("artista", id_artista)

    if dados:
        print("Dados recuperados do cache!")
    else:
        print("Consultando MusicBrainz...")
        dados = buscar_artista(id_artista)

        if dados:
            salvar_cache("artista", id_artista, dados)
            print("Consulta concluida.")
        else:
            print("Metadados indisponiveis.")

    if dados:
        print("Artista:", dados["name"])
        print("MusicBrainz ID:", dados["id"])
