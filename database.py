import os
import psycopg
from dotenv import load_dotenv

load_dotenv(interpolate=False)

def conectar():
    return psycopg.connect(
        os.getenv("DATABASE_URL"),
        password=os.getenv("DATABASE_PASSWORD"),
        sslmode="require"
    )

if __name__ == "__main__":
    with conectar() as conexao:
        print("Conexão realizada com sucesso!")