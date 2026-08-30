"""
更新检查模块
提供版本检查和更新检测功能
"""

import json
import os
from datetime import datetime

from core.app_paths import get_resource_path


class UpdateChecker:
    """更新检查器"""

    CURRENT_VERSION = "2.0.0"

    def __init__(self):
        self._last_check = None
        self._latest_version = None

    def check_update(self) -> dict:
        """检查更新"""
        self._last_check = datetime.now().isoformat()

        # 检查本地版本文件
        version_file = get_resource_path("version.json")
        try:
            if os.path.exists(version_file):
                with open(version_file, 'r', encoding='utf-8') as f:
                    version_info = json.load(f)
                self._latest_version = version_info.get("latest_version", self.CURRENT_VERSION)
            else:
                self._latest_version = self.CURRENT_VERSION
        except Exception:
            self._latest_version = self.CURRENT_VERSION

        has_update = self._compare_versions(self._latest_version, self.CURRENT_VERSION) > 0

        return {
            "current_version": self.CURRENT_VERSION,
            "latest_version": self._latest_version,
            "has_update": has_update,
            "last_check": self._last_check,
            "update_url": "https://example.com/updates",
            "release_notes": self._get_release_notes() if has_update else ""
        }

    def get_current_version(self) -> str:
        """获取当前版本"""
        return self.CURRENT_VERSION

    def _compare_versions(self, v1: str, v2: str) -> int:
        """比较版本号，v1 > v2 返回1"""
        try:
            parts1 = [int(x) for x in v1.split('.')]
            parts2 = [int(x) for x in v2.split('.')]
            for i in range(max(len(parts1), len(parts2))):
                a = parts1[i] if i < len(parts1) else 0
                b = parts2[i] if i < len(parts2) else 0
                if a > b:
                    return 1
                elif a < b:
                    return -1
            return 0
        except Exception:
            return 0

    def _get_release_notes(self) -> str:
        return "新版本更新内容请查看更新日志"
