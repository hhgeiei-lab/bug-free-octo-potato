from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

import edge_tts


async def synthesize(text_path: Path, output_path: Path, voice: str = "en-US-AndrewNeural") -> Path:
    text = text_path.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError("Narration text file is empty.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(output_path))
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create clean spoken narration from reviewed text.")
    parser.add_argument("--text", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--voice", default="en-US-AndrewNeural")
    args = parser.parse_args()
    print(asyncio.run(synthesize(args.text, args.output, args.voice)))
