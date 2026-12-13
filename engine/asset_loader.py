import base64
import io
from pathlib import Path
from typing import Optional
from PIL import Image, ImageSequence


class AssetLoader:
    """Geminiで生成したGIFアニメーション画像を軽量化・Base64変換して提供するローダー"""

    def __init__(
        self,
        base_dir: str | Path = "assets/gifs",
        optimize_enabled: bool = True,
        target_size: tuple[int, int] = (256, 256),
        max_colors: int = 128,
        frame_step: int = 2,
    ):
        self.base_dir = Path(base_dir)
        self.idle_dir = self.base_dir / "idle"
        self.action_dir = self.base_dir / "action"
        self.optimize_enabled = bool(optimize_enabled)

        if isinstance(target_size, (list, tuple)) and len(target_size) == 2:
            self.target_size = (int(target_size[0]), int(target_size[1]))
        else:
            self.target_size = (256, 256)

        self.max_colors = int(max_colors)
        self.frame_step = max(1, int(frame_step))
        self._cache: dict[tuple, Optional[str]] = {}

    def _compress_gif_bytes(self, file_path: Path) -> bytes:
        """実写風GIFの色滲みを抑えつつ、リサイズ・減色・間引きを行う"""
        bg_color = (15, 23, 42, 255)  # バトル背景に合わせた暗色 (#0f172a)

        with Image.open(file_path) as im:
            quantized_frames = []
            durations = []

            for idx, frame in enumerate(ImageSequence.Iterator(im)):
                if idx % self.frame_step != 0:
                    continue

                dur = int(frame.info.get("duration", 80)) * self.frame_step
                durations.append(max(30, dur))

                rgba = frame.convert("RGBA")
                canvas = Image.new("RGBA", rgba.size, bg_color)
                composited = Image.alpha_composite(canvas, rgba)

                resized = composited.resize(
                    self.target_size, Image.Resampling.LANCZOS
                )
                q_frame = resized.quantize(
                    colors=self.max_colors,
                    method=Image.Quantize.FASTOCTREE,
                    dither=Image.Dither.FLOYDSTEINBERG,
                )
                quantized_frames.append(q_frame)

            if not quantized_frames:
                return file_path.read_bytes()

            buf = io.BytesIO()
            quantized_frames[0].save(
                buf,
                format="GIF",
                save_all=True,
                append_images=quantized_frames[1:],
                duration=durations,
                loop=0,
                optimize=True,
                disposal=2,
            )
            return buf.getvalue()

    def _encode_gif(self, file_path: Path) -> Optional[str]:
        cache_key = (
            str(file_path.resolve()),
            self.optimize_enabled,
            self.target_size,
            self.max_colors,
            self.frame_step,
        )
        if cache_key in self._cache:
            return self._cache[cache_key]

        if not file_path.exists() or not file_path.is_file():
            self._cache[cache_key] = None
            return None

        if self.optimize_enabled:
            raw_bytes = self._compress_gif_bytes(file_path)
        else:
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
    def _resolve_images_dir(self) -> Path:
        base = Path(self.base_dir)
        if not base.is_absolute():
            project_root = Path(__file__).resolve().parent.parent
            base = project_root / base
        return base.resolve().parent / "images"
    
    def _encode_image_file(self, file_path: Path) -> Optional[str]:
        resolved = file_path.resolve()
        cache_key = ("img", str(resolved))
        if cache_key in self._cache:
            return self._cache[cache_key]
    
        if not resolved.exists() or not resolved.is_file():
            self._cache[cache_key] = None
            return None
    
        ext = resolved.suffix.lower()
        mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
        encoded = base64.b64encode(resolved.read_bytes()).decode("ascii")
        data_uri = f"data:{mime};base64,{encoded}"
        self._cache[cache_key] = data_uri
        return data_uri
    
    def get_player_image(self, filename: str = "player.jpg") -> Optional[str]:
        return self._encode_image_file(self._resolve_images_dir() / filename)
    
    def get_enemy_image(self, stage_id: int, filename: Optional[str] = None) -> Optional[str]:
        target_name = filename or f"stage_{int(stage_id):02d}.jpg"
        return self._encode_image_file(self._resolve_images_dir() / "enemies" / target_name)
    
    def get_enemy_card_image(self, filename: Optional[str]) -> Optional[str]:
        if not filename:
            return None
        return self._encode_image_file(self._resolve_images_dir() / "enemy_cards" / filename)
