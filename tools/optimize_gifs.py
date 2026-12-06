from pathlib import Path
from PIL import Image, ImageSequence

def optimize_gif(
    input_path: Path,
    output_path: Path,
    size: tuple[int, int] = (256, 256),  # 横長にしたい場合は (300, 200)
    colors: int = 128,                   # 128〜256色
    frame_step: int = 2,                 # 2なら1枚おきに間引き（1なら全フレーム維持）
):
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(input_path) as im:
        frames = []
        durations = []

        # フレームを抽出して間引き・リサイズ・減色
        for idx, frame in enumerate(ImageSequence.Iterator(im)):
            if idx % frame_step != 0:
                continue

            # 元のフレーム表示時間(ms)を取得し、間引き倍率を掛ける
            dur = frame.info.get("duration", 80) * frame_step
            durations.append(max(30, dur))  # 速すぎ防止のため最低30ms

            # RGBA変換 → アスペクト比維持または指定サイズへリサイズ
            rgba = frame.convert("RGBA").resize(size, Image.Resampling.LANCZOS)

            # パレット化（色数削減）
            quantized = rgba.quantize(colors=colors, method=Image.Quantize.FASTOCTREE)
            frames.append(quantized)

        if not frames:
            return

        # 最適化フラグ付きでGIF保存
        frames[0].save(
            output_path,
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0,
            optimize=True,
            disposal=2,
        )

def batch_optimize(
    src_dir: str = "raw_gifs",
    dst_dir: str = "assets/gifs",
    size: tuple[int, int] = (256, 256),
    colors: int = 128,
    frame_step: int = 2,
):
    src_path = Path(src_dir)
    dst_path = Path(dst_dir)

    for gif_file in src_path.rglob("*.gif"):
        rel = gif_file.relative_to(src_path)
        out_file = dst_path / rel
        optimize_gif(gif_file, out_file, size=size, colors=colors, frame_step=frame_step)
        before_kb = gif_file.stat().st_size / 1024
        after_kb = out_file.stat().st_size / 1024
        print(f"{rel}: {before_kb:.1f} KB -> {after_kb:.1f} KB")

if __name__ == "__main__":
    # 例: raw_gifs/idle/ や raw_gifs/action/ を一括変換して assets/gifs/ へ出力
    batch_optimize(
        src_dir="raw_gifs",
        dst_dir="assets/gifs",
        size=(300, 200),  # カード枠（横長）に合わせる場合。正方形なら (256, 256)
        colors=128,
        frame_step=2,
    )
