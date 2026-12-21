"""依次运行所有答案文件的自检。"""

import subprocess
import sys
from pathlib import Path


def main() -> None:
    base_dir = Path(__file__).parent
    answer_files = sorted(base_dir.glob("*_answer.py"))

    for answer_file in answer_files:
        print(f"== {answer_file.name} ==")
        subprocess.run([sys.executable, str(answer_file)], check=True)


if __name__ == "__main__":
    main()
