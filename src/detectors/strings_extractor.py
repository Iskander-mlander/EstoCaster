import subprocess
import shutil
from typing import Dict, Any, List


class StringsExtractor:

    def __init__(self):
        self._available = None

    @property
    def is_available(self) -> bool:
        if self._available is None:
            self._available = shutil.which('strings') is not None
        return self._available

    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Strings Extraction',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        if not self.is_available:
            results['error'] = 'strings not found'
            return results

        try:
            strings_data = self._extract_strings(filepath, min_length=8)
            results['details']['string_count'] = len(strings_data)

            suspicious = self._find_suspicious_strings(strings_data)
            results['details']['suspicious_strings'] = suspicious

            if suspicious:
                results['suspicious'] = True
                results['confidence'] = min(len(suspicious) * 0.15, 1.0)

            categories = self._categorize_strings(strings_data)
            results['details']['categories'] = categories

            long_strings = [s for s in strings_data if len(s) > 50]
            if long_strings:
                results['details']['long_strings'] = long_strings[:10]
                results['details']['long_string_count'] = len(long_strings)

        except Exception as e:
            results['error'] = str(e)

        return results

    def _extract_strings(self, filepath: str, min_length: int = 8) -> List[str]:
        strings = []
        try:
            proc = subprocess.run(
                ['strings', '-n', str(min_length), filepath],
                capture_output=True, text=True, timeout=30,
            )
            strings = [s.strip() for s in proc.stdout.split('\n') if s.strip()]
        except Exception:
            pass
        return strings

    def _find_suspicious_strings(self, strings: List[str]) -> List[Dict[str, str]]:
        suspicious = []
        keywords = [
            'password', 'secret', 'hidden', 'flag', 'ctf', 'key',
            'token', 'credential', 'admin', 'root', 'shell',
            'backdoor', 'exploit', 'payload', 'inject', 'overflow',
            '/bin/sh', '/bin/bash', 'cmd.exe', 'powershell',
            'http://', 'https://', 'ftp://', 'ssh://',
            'BEGIN RSA', 'BEGIN PRIVATE', 'BEGIN CERTIFICATE',
        ]
        for s in strings:
            s_lower = s.lower()
            for kw in keywords:
                if kw in s_lower:
                    suspicious.append({
                        'string': s[:200],
                        'keyword': kw,
                    })
                    break
        return suspicious[:30]

    def _categorize_strings(self, strings: List[str]) -> Dict[str, int]:
        categories = {
            'urls': 0,
            'paths': 0,
            'emails': 0,
            'ips': 0,
            'hex_strings': 0,
            'base64_candidates': 0,
        }
        import re
        for s in strings:
            if re.search(r'https?://', s):
                categories['urls'] += 1
            if re.search(r'^/[a-zA-Z]', s) or re.search(r'[A-Z]:\\', s):
                categories['paths'] += 1
            if re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', s):
                categories['emails'] += 1
            if re.search(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', s):
                categories['ips'] += 1
            if re.search(r'^[0-9a-fA-F]{16,}$', s):
                categories['hex_strings'] += 1
            if re.search(r'^[A-Za-z0-9+/]{20,}={0,2}$', s):
                categories['base64_candidates'] += 1
        return categories

    def get_strings(self, filepath: str, min_length: int = 8) -> List[str]:
        if not self.is_available:
            return []
        return self._extract_strings(filepath, min_length)

    def get_supported_formats(self) -> list:
        return ['*']
