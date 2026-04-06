from pathlib import Path

from poster_tools import DEFAULT_XLSX, create_sample_excel


def main() -> None:
    path = create_sample_excel(DEFAULT_XLSX)
    print(f"Excel created: {Path(path).resolve()}")


if __name__ == "__main__":
    main()
