import os, requests, psycopg2
from dateutil.parser import isoparse

LAT=float(os.getenv("WEATHER_CITY_LAT","40.7549"))
LON=float(os.getenv("WEATHER_CITY_LON","-73.9840"))
START=os.getenv("WEATHER_START_DATE","2018-09-18")
END=os.getenv("WEATHER_END_DATE","2018-09-20")
CITY="nyc"
PG_DSN=f"dbname={os.getenv('POSTGRES_DB','traf')} user={os.getenv('POSTGRES_USER','traf')} password={os.getenv('POSTGRES_PASSWORD','change-me')} host={os.getenv('POSTGRES_HOST','timescaledb')} port={os.getenv('POSTGRES_PORT','5432')}"

URL=f"https://archive-api.open-meteo.com/v1/archive?latitude={LAT}&longitude={LON}&start_date={START}&end_date={END}&hourly=precipitation,wind_speed_10m,visibility"

def main():
    r=requests.get(URL,timeout=30); r.raise_for_status()
    js=r.json(); H=js.get("hourly",{})
    times=H.get("time",[]); rain=H.get("precipitation",[]); wind=H.get("wind_speed_10m",[]); vis=H.get("visibility",[])
    rows=[(isoparse(t), CITY, float(rain[i] or 0), float(wind[i] or 0), float(vis[i] or 0)) for i,t in enumerate(times)]
    with psycopg2.connect(PG_DSN) as conn, conn.cursor() as cur:
        cur.executemany("INSERT INTO weather_now (ts,city,rain,wind,visibility) VALUES (%s,%s,%s,%s,%s)", rows)
        conn.commit()
    print(f"weather rows inserted: {len(rows)}")

if __name__=="__main__":
    main()
