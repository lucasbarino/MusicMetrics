
import subprocess
import sys
import time
from pathlib import Path
from database import conectar

pasta = Path(__file__).parent
limite = 400 * 1024 * 1024


def verificar_espaco():
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute(
                "SELECT pg_database_size(current_database())"
            )
            tamanho = cursor.fetchone()[0]

    print(f"Banco de dados: {tamanho / 1024**2:.2f} MB")

    return tamanho < limite


with open(pasta / "monitorados.txt", encoding="utf-8") as arquivo:
    artistas = arquivo.read().splitlines()

falhas = 0

for artista in artistas:
    artista = artista.strip()

    if artista:
        if not verificar_espaco():
            raise SystemExit("Limite de segurança atingido!")

        print("\nColetando:", artista, flush=True)

        resultado = subprocess.run([
            sys.executable,
            str(pasta / "historico.py"),
            artista
        ])

        if resultado.returncode != 0:
            print("Falha na coleta:", artista)
            falhas += 1

        time.sleep(5)

print("\nColeta finalizada!")
sys.exit(1 if falhas else 0)
