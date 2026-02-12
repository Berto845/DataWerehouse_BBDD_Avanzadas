import pandas as pd
import MySQLdb as mysql
from dotenv import load_dotenv
import os

# Cargar variables de entorno
load_dotenv()

# Leer todos los archivos CSV de la carpeta archive
appearances = pd.read_csv('archive/appearances.csv')
club_games = pd.read_csv('archive/club_games.csv')
clubs = pd.read_csv('archive/clubs.csv')
competitions = pd.read_csv('archive/competitions.csv')
game_events = pd.read_csv('archive/game_events.csv')
game_lineups = pd.read_csv('archive/game_lineups.csv')
games = pd.read_csv('archive/games.csv')
player_valuations = pd.read_csv('archive/player_valuations.csv')
players = pd.read_csv('archive/players.csv')
transfers = pd.read_csv('archive/transfers.csv')

# Función para conectar a MySQL
def conectar_mysql():
    try:
        conexion = mysql.connect(
            host=os.getenv('DB_HOST'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            database=os.getenv('DB_NAME')
        )
        return conexion
    except mysql.Error as e:
        print(f"Error al conectar: {e}")
        return None

# Conectar y guardar
conexion = conectar_mysql()
if conexion:

    print("Conexion exitosa.")
    
    conexion.close()