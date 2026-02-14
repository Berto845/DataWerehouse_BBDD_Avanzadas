import pandas as pd
from sqlalchemy import create_engine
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
        engine = create_engine(
            f"mysql+mysqlconnector://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}")
        print("Conexión exitosa.")
        return engine
    except Exception as e:
        print(f"Error al conectar: {e}")
        return None

engine = conectar_mysql()

# ---------------------------------------------------------
# 1. CREACIÓN DE DIMENSIONES
# ---------------------------------------------------------

# DIM COMPETICIONES
dim_competiciones = competitions.copy()

# Selecciona las columnas descriptivas necesarias
dim_competiciones = dim_competiciones.drop(columns=['competition_code', 'url', 'country_id', 
                                                    'is_major_national_league', 'domestic_league_code'])
print(dim_competiciones.columns)  # Ver las columnas disponibles después de la limpieza

# DIM CLUBES
dim_clubes = clubs.copy()

# Selecciona las columnas descriptivas necesarias
dim_clubes = dim_clubes.drop(columns=['club_code', 'domestic_competition_id', 'total_market_value', 'stadium_seats',
                                     'net_transfer_record', 'coach_name', 'last_season', 'filename', 'url'])
print(dim_clubes.columns)  # Ver las columnas disponibles después de la limpieza

# DIM JUGADORES (Hacemos un JOIN con sus valoraciones para enriquecer la dimensión)
# Tomamos la valoración más reciente o un promedio, asumiendo que df_valuations tiene 'player_id' y 'market_value'
ultimas_valoraciones = player_valuations.sort_values('date').drop_duplicates(subset=['player_id'], keep='last')
dim_jugadores = pd.merge(players, ultimas_valoraciones[['player_id', 'market_value_in_eur']], on='player_id', how='left')

dim_jugadores = dim_jugadores.drop(columns=['first_name', 'player_code', 'city_of_birth', 'current_club_id', 'date_of_birth'
                                            , 'contract_expiration_date', 'agent_name', 'image_url', 'url', 'current_club_domestic_competition_id', 'market_value_in_eur_y',])
dim_jugadores = dim_jugadores.rename(columns={'market_value_in_eur_x': 'market_value_in_eur'})

print(dim_jugadores.columns)  # Ver las columnas disponibles después de la limpieza

# DIM JUEGOS
dim_juegos = games.copy()
# Nos aseguramos de que la fecha sea formato datetime
dim_juegos['date'] = pd.to_datetime(dim_juegos['date']) 
dim_juegos = dim_juegos.drop(columns=['competition_type', 'away_club_name', 'home_club_name', 'away_club_formation', 'home_club_formation', 'url', 'referee', 'stadium', 'away_club_manager_name'
                                      , 'home_club_manager_name'])
print(dim_juegos.columns)  # Ver las columnas disponibles después de la limpieza

# DIM TIEMPO (Extraída de las fechas de los juegos)
# Asumiendo que df_games tiene una columna 'date'
fechas_unicas = pd.to_datetime(dim_juegos['date']).dropna().drop_duplicates().reset_index(drop=True)
dim_tiempo = pd.DataFrame({
    'fecha_id': fechas_unicas.dt.strftime('%Y%m%d').astype(int), # Clave numérica YYYYMMDD
    'fecha': fechas_unicas,
    'anio': fechas_unicas.dt.year,
    'mes': fechas_unicas.dt.month,
    'dia': fechas_unicas.dt.day
})
print(dim_tiempo.columns)  # Ver las columnas disponibles después de la limpieza

# ---------------------------------------------------------
# 2. CREACIÓN DE LA TABLA DE HECHOS
# ---------------------------------------------------------

# Comenzamos con las apariciones
fact_apariciones = appearances.copy()
fact_apariciones = fact_apariciones.rename(columns={'player_club_id': 'club_id', 'date': 'fecha_id'})
print(fact_apariciones.columns)  # Ver las columnas disponibles antes de la limpieza

# Limpiamos y dejamos solo las IDs y las métricas (ej. goles, minutos)
# Supongamos que estas son las columnas finales:
columnas_fact = ['appearance_id', 'player_id', 'game_id', 'club_id', 'competition_id', 'fecha_id', 
                 'minutes_played', 'goals', 'assists', 'yellow_cards', 'red_cards']

# Filtramos el dataframe final
fact_apariciones = fact_apariciones[columnas_fact]

# ---------------------------------------------------------
# 3. CARGA A MYSQL
# ---------------------------------------------------------
print("Cargando dimensiones a MySQL...")
dim_competiciones.to_sql('dim_competiciones', engine, if_exists='replace', index=False, chunksize=10000)
dim_clubes.to_sql('dim_clubes', engine, if_exists='replace', index=False, chunksize=10000)
dim_jugadores.to_sql('dim_jugadores', engine, if_exists='replace', index=False, chunksize=10000)
dim_juegos.to_sql('dim_juegos', engine, if_exists='replace', index=False, chunksize=10000)
dim_tiempo.to_sql('dim_tiempo', engine, if_exists='replace', index=False, chunksize=10000)

print("Cargando tabla de hechos a MySQL...")
fact_apariciones.to_sql('fact_apariciones', engine, if_exists='replace', index=False, chunksize=10000)

print("Carga finalizada con éxito.")