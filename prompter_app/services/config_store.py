import json
from pathlib import Path

from prompter_app.models import AppConfig


class ConfigStore:
    def __init__(self, root: Path) -> None:
        self._path = root / ".prompter_config.json"

    def load(self) -> AppConfig:
        if not self._path.exists():
            return AppConfig()
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            return AppConfig(
                base_url=data.get("base_url", "https://api.openai.com/v1"),
                model=data.get("model", "gpt-4.1-mini"),
                api_key=data.get("api_key", ""),
                language=data.get("language", "zh"),
            )
        except Exception:
            return AppConfig()

    def save(self, config: AppConfig) -> None:
        self._path.write_text(
            json.dumps(config.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
