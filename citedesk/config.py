from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EMBEDDING = "sentence-transformers/all-MiniLM-L6-v2"
GENERATOR = "mlx-community/Qwen3-1.7B-4bit"
GENERATOR_REVISION = "3b1b1768f8f8cf8351c712464f906e86c2b8269e"


@dataclass(frozen=True)
class Settings:
    port: int = 8792
    data_dir: Path = ROOT / ".citedesk"
    model_dir: Path = ROOT / ".models"
    generator: bool = False
    max_file_bytes: int = 4 * 1024 * 1024
    max_documents: int = 25
    max_pages: int = 80
    max_characters: int = 160000

    @property
    def origin(self):
        return f"http://127.0.0.1:{self.port}"
