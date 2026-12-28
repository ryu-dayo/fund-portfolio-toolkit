from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
POSITIONS_PATH = BASE_DIR / "data" / "positions.csv"
TRANSACTIONS_PATH = BASE_DIR / "data" / "transactions.csv"

OUTPUT_DIR = BASE_DIR / "output"

TRANSACTION_POSITIONS_PATH = OUTPUT_DIR / "transaction_positions.csv"
