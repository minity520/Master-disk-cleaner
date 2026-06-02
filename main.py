"""
C盘清理工具 - 主入口
"""

import sys
import os

# 确保脚本路径在 sys.path 中
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

from ui import CdriveCleanerUI


def main():
    app = CdriveCleanerUI()
    app.run()


if __name__ == '__main__':
    main()
