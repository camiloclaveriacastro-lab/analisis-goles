import streamlit as st
import pandas as pd
import math
from pathlib import Path

# Set the title and favicon that appear in the Browser's tab bar.
st.set_page_config(
    page_title='GDP dashboard',
    page_icon=':earth_americas:', # This is an emoji shortcode. Could be a URL too.
)

# -----------------------------------------------------------------------------
# Declare some useful functions.

@st.cache_data
def get_gdp_data():
    """Grab GDP data from a CSV file.

    This uses caching to avoid having to read the file every time. If we were
    reading from an HTTP endpoint instead of a file, it's a good idea to set
    a maximum age to the cache with the TTL argument: @st.cache_data(ttl='1d')
    """

    # Instead of a CSV on disk, you could read from an HTTP endpoint here too.
    DATA_FILENAME = Path(__file__).parent/'data/gdp_data.csv'
    raw_gdp_df = pd.read_csv(DATA_FILENAME)

    MIN_YEAR = 1960
    MAX_YEAR = 2022

    # The data above has columns like:
    # - Country Name
    # - Country Code
    # - [Stuff I don't care about]
    # - GDP for 1960
    # - GDP for 1961
    # - GDP for 1962
    # - ...
    # - GDP for 2022
    #
    # ...but I want this instead:
    # - Country Name
    # - Country Code
    # - Year
    # - GDP
    #
    # So let's pivot all those year-columns into two: Year and GDP
    gdp_df = raw_gdp_df.melt(
        ['Country Code'],
        [str(x) for x in range(MIN_YEAR, MAX_YEAR + 1)],
        'Year',
        'GDP',
    )

    # Convert years from string to integers
    gdp_df['Year'] = pd.to_numeric(gdp_df['Year'])

    return gdp_df

gdp_df = get_gdp_data()

# -----------------------------------------------------------------------------
# Draw the actual page

# Set the title that appears at the top of the page.
'''
# :earth_americas: GDP dashboard

Browse GDP data from the [World Bank Open Data](https://data.worldbank.org/) website. As you'll
notice, the data only goes to 2022 right now, and datapoints for certain years are often missing.
But it's otherwise a great (and did I mention _free_?) source of data.
'''

# Add some spacing
''
''

min_value = gdp_df['Year'].min()
max_value = gdp_df['Year'].max()

from_year, to_year = st.slider(
    'Which years are you interested in?',
    min_value=min_value,
    max_value=max_value,
    value=[min_value, max_value])

countries = gdp_df['Country Code'].unique()

if not len(countries):
    st.warning("Select at least one country")

selected_countries = st.multiselect(
    'Which countries would you like to view?',
    countries,
    ['DEU', 'FRA', 'GBR', 'BRA', 'MEX', 'JPN'])

''
''
''

# Filter the data
filtered_gdp_df = gdp_df[
    (gdp_df['Country Code'].isin(selected_countries))
    & (gdp_df['Year'] <= to_year)
    & (from_year <= gdp_df['Year'])
]

st.header('GDP over time', divider='gray')

''

st.line_chart(
    filtered_gdp_df,
    x='Year',
    y='GDP',
    color='Country Code',
)

''
''


first_year = gdp_df[gdp_df['Year'] == from_year]
last_year = gdp_df[gdp_df['Year'] == to_year]

st.header(f'GDP in {to_year}', divider='gray')

''

cols = st.columns(4)

for i, country in enumerate(selected_countries):
    col = cols[i % len(cols)]

    with col:
        first_gdp = first_year[first_year['Country Code'] == country]['GDP'].iat[0] / 1000000000
        last_gdp = last_year[last_year['Country Code'] == country]['GDP'].iat[0] / 1000000000

        if math.isnan(first_gdp):
            growth = 'n/a'
            delta_color = 'off'
        else:
            growth = f'{last_gdp / first_gdp:,.2f}x'
            delta_color = 'normal'

        st.metric(
            label=f'{country} GDP',
            value=f'{last_gdp:,.0f}B',
            delta=growth,
            delta_color=delta_color
        )
# streamlit_app.py (versión ligera móvil)
import os
import requests
import pandas as pd
import streamlit as st
from datetime import date

# Configuración
st.set_page_config(page_title="Goles por Minuto", page_icon="⚽", layout="centered")
API_KEY = os.getenv("API_FOOTBALL_KEY", "")
BASE = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}

LEAGUES = {
    "Primera División (CHI)": 71,
    "Premier League (ENG)": 39,
    "La Liga (ESP)": 140,
    "Serie A (ITA)": 135,
    "Bundesliga (GER)": 78,
    "Ligue 1 (FRA)": 61
}

# Funciones
def get_fixtures(league_id, the_date, season):
    url = f"{BASE}/fixtures"
    params = {"league": league_id, "date": the_date, "season": season}
    r = requests.get(url, headers=HEADERS, params=params, timeout=20)
    return r.json().get("response", [])

def get_events(fixture_id):
    url = f"{BASE}/fixtures/events"
    params = {"fixture": fixture_id}
    r = requests.get(url, headers=HEADERS, params=params, timeout=20)
    data = r.json().get("response", [])
    return [
        {
            "minuto": ev["time"]["elapsed"],
            "equipo": ev["team"]["name"],
            "jugador": ev["player"]["name"],
            "tipo": ev["detail"]
        }
        for ev in data if ev.get("type") == "Goal"
    ]

# UI
st.title("⚽ Análisis de Goles por Minuto")
if not API_KEY:
    st.error("Falta la API Key. Configúrala en Streamlit Cloud (Secrets).")
    st.stop()

col1, col2 = st.columns(2)
with col1:
    liga = st.selectbox("Liga", list(LEAGUES.keys()))
with col2:
    fecha = st.date_input("Fecha", value=date.today())

temporada = st.number_input("Temporada", value=fecha.year, step=1)

if st.button("Analizar"):
    with st.spinner("Cargando datos..."):
        fixtures = get_fixtures(LEAGUES[liga], fecha.strftime("%Y-%m-%d"), temporada)

        if not fixtures:
            st.warning("No hay partidos para esa fecha.")
            st.stop()

        goles_totales = []
        for f in fixtures:
            fixture_id = f["fixture"]["id"]
            home = f["teams"]["home"]["name"]
            away = f["teams"]["away"]["name"]
            goles = get_events(fixture_id)
            for g in goles:
                g["partido"] = f"{home} vs {away}"
            goles_totales.extend(goles)

        if not goles_totales:
            st.info("No hubo goles en estos partidos.")
            st.stop()

        df = pd.DataFrame(goles_totales)
        df["Tardío >=80"] = df["minuto"].apply(lambda m: m >= 80)
        df["Tardío >=90"] = df["minuto"].apply(lambda m: m >= 90)

        st.subheader("📋 Lista de goles")
        st.dataframe(df, use_container_width=True)

        st.subheader("📊 Resumen")
        colA, colB, colC = st.columns(3)
        colA.metric("Goles Totales", len(df))
        colB.metric("Goles >=80'", df["Tardío >=80"].sum())
        colC.metric("Goles >=90'", df["Tardío >=90"].sum())

st.caption("Fuente: API-Football | Optimizado para móvil 📱")
