"""Create the demo recording used in the README's usage example.

Usage:
    uv run python examples/make_demo_vocal.py demo.wav
"""

import sys

from vocalis_analyzer.core.demo import write_demo


def main() -> int:
    path = write_demo(sys.argv[1] if len(sys.argv) > 1 else "demo.wav")
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
