import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    for key in ("JWT_SECRET", "POSTGRES_PASSWORD"):
        template = template.replace(f"{key}=\n", f"{key}={secrets.token_hex(32)}\n")
    try:
        fd = os.open(ROOT / ".env", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        print(".env уже существует. Текущие настройки сохранены.")
        return
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        file.write(template)
    print("Создан локальный .env")


if __name__ == "__main__":
    main()
