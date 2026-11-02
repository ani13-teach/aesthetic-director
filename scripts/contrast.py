#!/usr/bin/env python3
"""Small dependency-free WCAG contrast ratio check for two hex colors.

Usage: python scripts/contrast.py '#111827' '#FFFFFF'
Optional: python scripts/contrast.py 111827 ffffff

Supports #RGB, #RRGGBB. Does not handle alpha blending.
"""
import argparse


def parse_color(value: str) -> tuple[float, float, float]:
    value = value.strip().lstrip('#')
    if len(value) == 3:
        value = ''.join(ch * 2 for ch in value)
    if len(value) != 6:
        raise argparse.ArgumentTypeError('Use #RGB or #RRGGBB hex color')
    try:
        rgb = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    except ValueError as exc:
        raise argparse.ArgumentTypeError('Invalid hex color') from exc
    return tuple(rgb)


def luminance(color: tuple[float, float, float]) -> float:
    def to_linear(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (to_linear(c) for c in color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('foreground', type=parse_color, help='Foreground text hex color')
    parser.add_argument('background', type=parse_color, help='Background hex color')
    args = parser.parse_args()
    l1, l2 = sorted([luminance(args.foreground), luminance(args.background)], reverse=True)
    ratio = (l1 + 0.05) / (l2 + 0.05)
    print(f'Contrast ratio: {ratio:.2f}:1')
    print(f'WCAG AA normal text (>=4.5:1): {"PASS" if ratio >= 4.5 else "FAIL"}')
    print(f'WCAG AA large text / critical non-text (>=3:1): {"PASS" if ratio >= 3 else "FAIL"}')
    print(f'WCAG AAA normal text (>=7:1): {"PASS" if ratio >= 7 else "FAIL"}')


if __name__ == '__main__':
    main()
