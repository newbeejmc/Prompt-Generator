from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class AppConfig:
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4.1-mini"
    api_key: str = ""
    language: str = "zh"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
