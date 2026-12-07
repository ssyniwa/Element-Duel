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
        self.optimize_enabled = optimize_enabled
        self.target_size = target_size
        self.max_colors = max_colors
        self.frame_step = max(1, frame_step)
        self._cache: dict[tuple, Optional[str]] = {}

    def _compress_gif_bytes(self, file_path: Path) -> bytes:
        """共通パレットを使って色滲みを抑えつつGIFを軽量化する"""
        with Image.open(file_path) as im:
            resized_frames = []
            durations = []

            for idx, frame in enumerate(ImageSequence.Iterator(im)):
                if idx % self.frame_step != 0:
                    continue

                dur = int(frame.info.get("duration", 80)) * self.frame_step
                durations.append(max(30, dur))

                rgba = frame.convert("RGBA").resize(
                    self.target_size, Image.Resampling.LANCZOS
                )
                resized_frames.append(rgba)

            if not resized_frames:
                return file_path.read_bytes()

            # 1フレーム目からパレット画像（Pモード）を作成し、その .palette 属性を取り出す
            base_palette_img = resized_frames[0].quantize(
                colors=self.max_colors,
                method=Image.Quantize.FASTOCTREE,
                dither=Image.Dither.NONE,
            )
            palette_obj = base_palette_img.palette

            quantized_frames = []
            for rgba in resized_frames:
                # RGBA（非Pモード）画像に対して palette_obj を指定して量子化
                q_frame = rgba.quantize(
                    palette=palette_obj,
                    dither=Image.Dither.FLOYDSTEINBERG,
                )
                quantized_frames.append(q_frame)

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
