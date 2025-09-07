import os, json, math
import pandas as pd
from datetime import datetime, timezone
from kafka import KafkaProducer
import psycopg2, psycopg2.extras

CSV_PATH = os.getenv("COLLISIONS_CSV_PATH")
BATCH = int(os.getenv("COLLISIONS_BATCH","10000"))
TOPIC = os.getenv("COLLISIONS_KAFKA_TOPIC","incidents_raw")
BROKERS = os.getenv("KAFKA_BROKERS","kafka:9092")

PG_DSN = f"dbname={os.getenv('POSTGRES_DB','traf')} user={os.getenv('POSTGRES_USER','traf')} password={os.getenv('POSTGRES_PASSWORD','change-me')} host={os.getenv('POSTGRES_HOST','timescaledb')} port={os.getenv('POSTGRES_PORT','5432')}"

def utcnow(): return datetime.now(timezone.utc).isoformat()

def normalize_row(r):
    # schema from NYC Open Data "Motor Vehicle Collisions - Crashes" (h9gi-nx95)
    # parse date/time to ts, add minimal fields
    lat = pd.to_numeric(r.get('LATITUDE'), errors='coerce')
    lon = pd.to_numeric(r.get('LONGITUDE'), errors='coerce')
    # combine date/time if present, else skip
    date = str(r.get('CRASH DATE') or r.get('CRASH_DATE') or "")
    time_ = str(r.get('CRASH TIME') or r.get('CRASH_TIME') or "")
    try:
        ts = pd.to_datetime(f"{date} {time_}", errors='coerce', format="%m/%d/%Y %H:%M")
        if isinstance(ts, pd.Timestamp) and not pd.isna(ts):
            try:
                ts_utc = ts.tz_localize("America/New_York", ambiguous='infer').tz_convert("UTC")
            except:
                # Fallback for problematic timestamps
                ts_utc = ts.tz_localize("UTC")
            ts_str = ts_utc.isoformat()
        else:
            ts_str = utcnow()
    except Exception:
        ts_str = utcnow()
    return {
        "ts": ts_str,
        "city": "nyc",
        "lat": None if math.isnan(lat) else float(lat) if lat is not None else None,
        "lon": None if math.isnan(lon) else float(lon) if lon is not None else None,
        "type": (r.get('CONTRIBUTING FACTOR VEHICLE 1') or r.get('CONTRIBUTING_FACTOR_VEHICLE_1') or "Unspecified"),
        "severity": "injury" if (pd.to_numeric(r.get('NUMBER OF PERSONS INJURED',0), errors='coerce') or 0) > 0 else "other",
        "source": "nyc_h9gi-nx95",
        "text": f"{r.get('ON STREET NAME','')}/{r.get('CROSS STREET NAME','')}".strip()
    }

def upsert_batch_pg(rows):
    if not rows: return
    with psycopg2.connect(PG_DSN) as conn, conn.cursor() as cur:
        psycopg2.extras.execute_batch(cur, """
            INSERT INTO incidents (ts, city, lat, lon, type, severity, source, text)
            VALUES (%(ts)s,%(city)s,%(lat)s,%(lon)s,%(type)s,%(severity)s,%(source)s,%(text)s)
        """, rows, page_size=2000)
        conn.commit()

def main():
    assert os.path.exists(CSV_PATH), f"CSV not found: {CSV_PATH}"
    prod = KafkaProducer(bootstrap_servers=BROKERS,
                         value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                         linger_ms=50, acks="all")

    reader = pd.read_csv(CSV_PATH, dtype=str, chunksize=BATCH, low_memory=False)
    for chunk in reader:
        out = [normalize_row(r) for r in chunk.to_dict(orient="records")]
        for m in out:
            prod.send(TOPIC, m)
        upsert_batch_pg(out)
        print(f"ingested + published {len(out)} rows")

if __name__ == "__main__":
    main()
