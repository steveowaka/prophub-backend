import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./prophub.db")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_phase2_columns(target_engine=engine):
    inspector = inspect(target_engine)
    tables = inspector.get_table_names()

    with target_engine.begin() as conn:
        if "users" in tables:
            user_cols = {col["name"] for col in inspector.get_columns("users")}
            if "role" not in user_cols:
                conn.execute(
                    text(
                        "ALTER TABLE users ADD COLUMN role VARCHAR NOT NULL DEFAULT 'landlord'"
                    )
                )

        if "tenants" in tables:
            tenant_cols = {col["name"] for col in inspector.get_columns("tenants")}
            if "email" not in tenant_cols:
                conn.execute(text("ALTER TABLE tenants ADD COLUMN email VARCHAR"))
                conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_tenants_email ON tenants (email)"
                    )
                )
            if "notice_given_on" not in tenant_cols:
                conn.execute(
                    text("ALTER TABLE tenants ADD COLUMN notice_given_on DATE")
                )
            if "planned_move_out" not in tenant_cols:
                conn.execute(
                    text("ALTER TABLE tenants ADD COLUMN planned_move_out DATE")
                )

        if "payments" in tables:
            payment_cols = {col["name"] for col in inspector.get_columns("payments")}
            if "paystack_reference" not in payment_cols:
                conn.execute(
                    text("ALTER TABLE payments ADD COLUMN paystack_reference VARCHAR")
                )
                conn.execute(
                    text(
                        "CREATE UNIQUE INDEX IF NOT EXISTS ix_payments_paystack_reference "
                        "ON payments (paystack_reference)"
                    )
                )
