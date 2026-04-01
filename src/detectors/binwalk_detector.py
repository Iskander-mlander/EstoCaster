import subprocess
import shutil
import os
import tempfile
import re
from typing import Dict, Any, Optional, List


class BinwalkDetector:

    def __init__(self):
        self._available = None

    @property
    def is_available(self) -> bool:
        if self._available is None:
            self._available = shutil.which('binwalk') is not None
        return self._available

    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Binwalk Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        if not self.is_available:
            results['error'] = 'binwalk not found'
            return results

        try:
            signatures = self._scan_signatures(filepath)
            results['details']['signatures'] = signatures[:30]

            if signatures:
                results['suspicious'] = True
                results['confidence'] = min(len(signatures) * 0.25, 1.0)
                results['details']['embedded_count'] = len(signatures)

                types = set(s.get('description', '').split()[0] if s.get('description') else 'unknown' for s in signatures)
                results['details']['embedded_types'] = list(types)

        except Exception as e:
            results['error'] = str(e)

        return results

    def _scan_signatures(self, filepath: str) -> List[Dict[str, Any]]:
        signatures = []
        try:
            proc = subprocess.run(
                ['binwalk', filepath],
                capture_output=True, text=True, timeout=60,
            )
            for line in proc.stdout.strip().split('\n'):
                line = line.strip()
                if not line or line.startswith('DECIMAL') or line.startswith('---'):
                    continue
                parts = line.split(None, 2)
                if len(parts) >= 2:
                    try:
                        offset = int(parts[0])
                        desc = parts[2] if len(parts) > 2 else ''
                        signatures.append({
                            'offset': offset,
                            'hex_offset': hex(offset),
                            'description': desc.strip(),
                        })
                    except ValueError:
                        pass
        except Exception:
            pass
        return signatures

    def _scan_entropy(self, filepath: str) -> Dict[str, Any]:
        result = {}
        try:
            proc = subprocess.run(
                ['binwalk', '-E', filepath],
                capture_output=True, text=True, timeout=60,
            )
            output = proc.stdout
            if 'entropy' in output.lower():
                result['has_entropy_data'] = True
                result['raw_output'] = output[:500]
        except Exception:
            pass
        return result

    def _extract_embedded(self, filepath: str) -> List[Dict[str, Any]]:
        extracted = []
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                proc = subprocess.run(
                    ['binwalk', '-e', '-C', tmpdir, filepath],
                    capture_output=True, text=True, timeout=120,
                )
                for root, dirs, files in os.walk(tmpdir):
                    for fname in files:
                        fpath = os.path.join(root, fname)
                        relpath = os.path.relpath(fpath, tmpdir)
                        try:
                            fsize = os.path.getsize(fpath)
                            with open(fpath, 'rb') as f:
                                header = f.read(16)
                            extracted.append({
                                'filename': relpath,
                                'size': fsize,
                                'header_hex': header.hex(),
                            })
                        except Exception:
                            pass
        except Exception:
            pass
        return extracted

    def get_signatures_only(self, filepath: str) -> List[Dict[str, Any]]:
        if not self.is_available:
            return []
        return self._scan_signatures(filepath)

    def get_supported_formats(self) -> list:
        return ['*']
