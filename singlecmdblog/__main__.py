"""Entry point for SingleCmdBlog when run as a module."""

from __future__ import annotations

import sys

from .cli import parse_args, validate_args
from .builder import build


def main() -> int:
    """Main entry point."""
    args = parse_args()

    # Validate arguments
    errors = validate_args(args)
    if errors:
        for error in errors:
            print(f"[ERROR] {error}")
        return 1

    # Run build
    try:
        result = build(args)

        if result.errors:
            for error in result.errors:
                print(f"[ERROR] {error}")
            return 1

        if result.warnings:
            for warning in result.warnings:
                print(f"[WARN] {warning}")

        return 0

    except KeyboardInterrupt:
        print("\n[STOP] Build interrupted")
        return 130
    except Exception as e:
        print(f"[ERROR] Build failed: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
