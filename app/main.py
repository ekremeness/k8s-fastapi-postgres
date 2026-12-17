import os
import socket
import psycopg2
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Kubernetes FastAPI + PostgreSQL Demo")


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "postgres-service"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "devopsdb"),
        user=os.getenv("POSTGRES_USER", "devops"),
        password=os.getenv("POSTGRES_PASSWORD", "devops123"),
    )


@app.on_event("startup")
def init_db():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS visits (
                    id SERIAL PRIMARY KEY,
                    pod_name TEXT NOT NULL,
                    visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.commit()
    finally:
        conn.close()


@app.get("/")
def root():
    return {
        "message": "Kubernetes FastAPI + PostgreSQL calisiyor!",
        "served_by_pod": socket.gethostname(),
        "endpoints": ["/health", "/visits"],
    }


@app.get("/health")
def health():
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
        conn.close()
        return {"status": "healthy", "pod": socket.gethostname()}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}")


@app.get("/visits")
def record_visit():
    pod = socket.gethostname()
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO visits (pod_name) VALUES (%s);", (pod,))
            cur.execute("SELECT COUNT(*) FROM visits;")
            total = cur.fetchone()[0]
            conn.commit()
        return {"total_visits": total, "served_by_pod": pod}
    finally:
        conn.close()
