"""Central paths and environment configuration. No network services required."""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[2]))
load_dotenv(ROOT / '.env')
DATA = Path(os.getenv('CHURN_DATA_PATH', ROOT / 'data/raw/telco.csv'))
MODELS = Path(os.getenv('CHURN_MODEL_DIR', ROOT / 'models'))
REPORTS = ROOT / 'reports'
DB = Path(os.getenv('CHURN_DB_PATH', ROOT / 'database/churn.sqlite3'))
MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 10_000
SEED = 42

def read_only():
    return os.getenv('CHURN_READ_ONLY', 'false').lower() == 'true'
