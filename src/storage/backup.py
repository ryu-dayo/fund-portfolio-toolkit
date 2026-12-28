import filecmp
import shutil
import tempfile
from pathlib import Path

from app_paths import POSITIONS_PATH, TRANSACTIONS_PATH
from storage.readers import read_positions, read_transactions
from transactions.analysis import analyze_transactions


def backup_ledgers(
    backup_dir: Path,
    transactions_path: Path = TRANSACTIONS_PATH,
    positions_path: Path = POSITIONS_PATH,
) -> None:
    """Validate both copies before replacing either backup."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=backup_dir) as tmp:
        copies = []
        for source in (transactions_path, positions_path):
            target = backup_dir / f"{source.stem}_backup.csv"
            size = source.stat().st_size
            if size == 0 or (target.exists() and size < target.stat().st_size * 0.8):
                raise ValueError(
                    f"Backup cancelled: {source.name} is empty or unexpectedly small"
                )
            copy = Path(tmp) / source.name
            shutil.copy2(source, copy)
            copies.append((source, copy, target))

        analyze_transactions(read_transactions(Path(tmp) / transactions_path.name))
        read_positions(Path(tmp) / positions_path.name)
        for source, copy, _ in copies:
            if not filecmp.cmp(source, copy, shallow=False):
                raise OSError(f"Backup cancelled: {source.name} changed during backup")

        for _, copy, target in copies:
            copy.replace(target)
            print(f"Backed up to {target}")


if __name__ == "__main__":
    from config import BACKUP_DIR

    if not BACKUP_DIR:
        raise SystemExit("Set BACKUP_DIR in config.py first.")
    backup_ledgers(Path(BACKUP_DIR))
