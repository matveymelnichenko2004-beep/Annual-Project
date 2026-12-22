import os

import psycopg
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Key Rate Prediction API")


@app.get("/health")
def health() -> dict[str, str]:
    try:
        with psycopg.connect(
            host=os.environ["DB_HOST"],
            port=os.environ["DB_PORT"],
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=3,
            options="-c statement_timeout=1000",
        ) as connection:
            connection.execute("SELECT 1")

        return {"status": "ok", "database": "connected"}

    except psycopg.Error as error:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from error
