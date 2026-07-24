import time
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db_with_retry():
    print("Waiting for database connection...")
    retries = 10
    while retries > 0:
        try:
            # Test connection
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("Database connection established.")
            break
        except Exception as e:
            print(f"Database connection failed: {e}. Retrying in 3 seconds... ({retries} left)")
            retries -= 1
            time.sleep(3)
    else:
        raise Exception("Could not connect to database.")

    # Create tables
    Base.metadata.create_base_all = Base.metadata.create_all(bind=engine)
    
    # Add migrations for network_name column
    with engine.begin() as conn:
        for table in ["metrics", "disconnect_events", "speedtests"]:
            try:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS network_name VARCHAR(100);"))
            except Exception as e:
                print(f"Migration error for table {table}: {e}")
    
    # Setup TimescaleDB hypertables & continuous aggregates
    with engine.begin() as conn:
        # Enable TimescaleDB extension if not already done
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;"))
        
        # Check if metrics is a hypertable
        res = conn.execute(text("""
            SELECT * FROM timescaledb_information.hypertables WHERE hypertable_name = 'metrics'
        """)).fetchone()
        
        if not res:
            try:
                # Convert metrics to hypertable
                # Note: target column should be part of the table before running this.
                # Since SQLAlchemy created the tables, they exist.
                conn.execute(text("SELECT create_hypertable('metrics', 'timestamp', if_not_exists => TRUE);"))
                print("Converted metrics table to TimescaleDB hypertable.")
            except Exception as e:
                print(f"Hypertable creation info/warning: {e}")

        # Create Continuous Aggregate for hourly metrics if not exists
        try:
            conn.execute(text("""
                CREATE MATERIALIZED VIEW IF NOT EXISTS metrics_hourly_agg
                WITH (timescaledb.continuous) AS
                SELECT time_bucket('1 hour', timestamp) AS hour,
                       target,
                       avg(latency_ms) AS avg_latency,
                       max(latency_ms) AS max_latency,
                       avg(jitter_ms) AS avg_jitter,
                       (count(*) FILTER (WHERE packet_lost) * 100.0 / count(*)) AS packet_loss_pct
                FROM metrics
                GROUP BY hour, target;
            """))
            
            # Add continuous aggregate policy (refresh automatically every 1 hour)
            conn.execute(text("""
                SELECT add_continuous_aggregate_policy('metrics_hourly_agg',
                    start_offset => INTERVAL '3 hours',
                    end_offset => INTERVAL '1 hour',
                    schedule_interval => INTERVAL '1 hour',
                    if_not_exists => TRUE);
            """))
            print("Created hourly continuous aggregate and policy.")
        except Exception as e:
            print(f"Continuous aggregate creation info/warning: {e}")
