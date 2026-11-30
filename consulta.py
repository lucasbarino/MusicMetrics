
import pandas as pd
from database import conectar


def consultar_historico(id_artista):
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute("""
                SELECT
                    m.titulo,
                    h.id_musica,
                    h.data_atualizacao,
                    h.streams,
                    h.daily,
                    h.tipo
                FROM historico_spotify h
                INNER JOIN musica m
                    ON h.id_musica = m.id_musica
                WHERE h.id_artista = %s
                ORDER BY h.data_atualizacao
            """, (id_artista,))

            dados = cursor.fetchall()
            colunas = [c.name for c in cursor.description]

    return pd.DataFrame(dados, columns=colunas)


if __name__ == "__main__":
    df = consultar_historico("4F4pp8NUW08JuXwnoxglpN")
    print(df.head(10))
