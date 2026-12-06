import base64
from pathlib import Path
from typing import Optional


class AssetLoader:
    """Geminiで生成したGIFアニメーション画像を読み込み、Data URI（Base64）へ変換するローダー"""

    def __init__(self, base_dir: str | Path = "assets/gifs"):
        self.base_dir = Path(base_dir)
        self.idle_dir = self.base_dir / "idle"
        self.action_dir = self.base_dir / "action"
        self._cache: dict[str, Optional[str]] = {}

    def _encode_gif(self, file_path: Path) -> Optional[str]:
        cache_key = str(file_path.resolve())
        if cache_key in self._cache:
            return self._cache[cache_key]

        if not file_path.exists() or not file_path.is_file():
            self._cache[cache_key] = None
            return None

        raw_bytes = file_path.read_bytes()
        encoded = base64.b64encode(raw_bytes).decode("ascii")
        data_uri = f"data:image/gif;base64,{encoded}"
        self._cache[cache_key] = data_uri
        return data_uri

    def get_idle_gif(self, filename: str, use_placeholder: bool = False) -> Optional[str]:
        if use_placeholder or not filename:
            return None
        return self._encode_gif(self.idle_dir / filename)

    def get_action_gif(self, filename: str, use_placeholder: bool = False) -> Optional[str]:
        if use_placeholder or not filename:
            return None
        return self._encode_gif(self.action_dir / filename)

    def attach_card_gifs(self, card_dict: dict, use_placeholder: bool = False) -> dict:
        """カード辞書に gif_idle_data / gif_action_data を付与して返す"""
        enriched = dict(card_dict)
        enriched["gif_idle_data"] = self.get_idle_gif(
            enriched.get("gif_idle", ""), use_placeholder=use_placeholder
        )
        enriched["gif_action_data"] = self.get_action_gif(
            enriched.get("gif_action", ""), use_placeholder=use_placeholder
        )
        return enriched
