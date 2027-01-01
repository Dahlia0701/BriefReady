import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_env_file() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.strip().partition("=")
        if sep and not name.startswith("#"):
            os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


if not os.getenv("BRIEFREADY_TESTING"):
    _load_env_file()


@dataclass
class Settings:
    gemini_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    gemini_models: list[str] = field(default_factory=lambda: [
        m.strip() for m in os.getenv("GEMINI_MODELS", "gemini-3.5-flash-lite,gemini-3.1-flash-lite").split(",") if m.strip()])
    gemini_use: str = field(default_factory=lambda: os.getenv("GEMINI_USE", "leftovers"))
    ai_timeout: float = field(default_factory=lambda: float(os.getenv("AI_TIMEOUT", "30")))
    supabase_url: str = field(default_factory=lambda: os.getenv("SUPABASE_URL", "").rstrip("/"))
    supabase_key: str = field(default_factory=lambda: os.getenv("SUPABASE_ANON_KEY", ""))
    local_mode: bool = field(default_factory=lambda: os.getenv("LOCAL_MODE", "") == "1")
    local_db: str = field(default_factory=lambda: os.getenv("LOCAL_DB", str(ROOT / "local.db")))
    rate_limit: int = field(default_factory=lambda: int(os.getenv("RATE_LIMIT", "20")))

    @property
    def accounts(self) -> str:
        if self.supabase_url and self.supabase_key:
            return "supabase"
        return "local" if self.local_mode else "off"


settings = Settings()
