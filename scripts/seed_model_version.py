import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import SessionLocal
from app.repositories import model_versions


def seed() -> None:
    with SessionLocal() as db:
        if model_versions.get_active(db) is not None:
            print("active model already exists")
            return

        model_versions.create(
            db,
            name="sgd_huber_rate_history",
            version="1.0",
            algorithm="SGDRegressor + Huber",
            feature_count=21,
            artifact_path="models/sgd_huber_rate_history.joblib",
            macro_f1_train=0.689,
            macro_f1_test=0.771,
            is_active=True,
        )
        db.commit()
        print("seeded active model version")


if __name__ == "__main__":
    seed()
