"""Gera um ícone .ico simples sem dependências externas além de Pillow (opcional).
Execute uma vez antes de fazer o build: python create_icon.py
"""
import struct
import zlib
from pathlib import Path


def _create_simple_ico() -> bytes:
    """Cria um .ico 32x32 com um joystick estilizado em azul usando apenas stdlib."""
    # PNG 32x32 desenhado como bytes raw (círculo azul com cruz branca)
    size = 32
    pixels = []
    cx, cy, r = 16, 16, 13
    for y in range(size):
        row = []
        for x in range(size):
            dx, dy = x - cx, y - cy
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= r:
                if abs(dx) <= 2 or abs(dy) <= 2:
                    row.extend([255, 255, 255, 255])  # branco
                else:
                    row.extend([60, 110, 200, 255])   # azul
            else:
                row.extend([0, 0, 0, 0])              # transparente
        pixels.append(bytes(row))

    def png_chunk(tag: bytes, data: bytes) -> bytes:
        c = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", c)

    raw = b""
    for row in pixels:
        raw += b"\x00" + row  # filtro None por linha

    compressed = zlib.compress(raw, 9)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + png_chunk(b"IDAT", compressed)
        + png_chunk(b"IEND", b"")
    )

    # formato ICO: 1 imagem PNG embutida
    num_images = 1
    png_offset = 6 + num_images * 16
    ico_header = struct.pack("<HHH", 0, 1, num_images)
    ico_dir = struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(png), png_offset)
    return ico_header + ico_dir + png


def main() -> None:
    dest = Path(__file__).parent / "assets" / "icon.ico"
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(_create_simple_ico())
    print(f"Ícone criado: {dest}")


if __name__ == "__main__":
    main()
