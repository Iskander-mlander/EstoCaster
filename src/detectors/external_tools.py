import shutil
import subprocess
import re
from typing import Dict, Any, Optional, List


class ExternalToolsManager:
    _instance = None
    _tools_cache = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._scan_tools()
        return cls._instance

    def _scan_tools(self):
        tools = {
            'zsteg': '/usr/local/bin/zsteg',
            'steghide': None,
            'outguess': None,
            'exiftool': None,
            'binwalk': None,
            'foremost': None,
            'strings': None,
        }
        for name in tools:
            self._tools_cache[name] = shutil.which(name) is not None

    def is_available(self, tool: str) -> bool:
        return self._tools_cache.get(tool, False)

    def get_available_tools(self) -> Dict[str, bool]:
        return dict(self._tools_cache)

    def get_available_list(self) -> List[str]:
        return [name for name, avail in self._tools_cache.items() if avail]

    def get_version(self, tool: str) -> str:
        if not self.is_available(tool):
            return 'N/A'
        try:
            version_cmds = {
                'zsteg': ['zsteg', '--version'],
                'steghide': ['steghide', '--version'],
                'outguess': ['outguess', '--version'],
                'exiftool': ['exiftool', '-ver'],
                'binwalk': ['binwalk', '--version'],
                'foremost': ['foremost', '-V'],
                'strings': ['strings', '--version'],
            }
            cmd = version_cmds.get(tool, [tool, '--version'])
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            output = (proc.stdout + proc.stderr).strip()
            first_line = output.split('\n')[0][:120]
            return first_line
        except Exception:
            return 'unknown'

    def get_system_info(self) -> Dict[str, Any]:
        info = {
            'available_tools': {},
            'missing_tools': [],
        }
        for name, avail in self._tools_cache.items():
            if avail:
                info['available_tools'][name] = self.get_version(name)
            else:
                info['missing_tools'].append(name)
        return info
