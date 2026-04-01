import subprocess
import shutil
import os
import tempfile
from typing import Dict, Any, List


class ForemostDetector:

    def __init__(self):
        self._available = None

    @property
    def is_available(self) -> bool:
        if self._available is None:
            self._available = shutil.which('foremost') is not None
        return self._available

    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Foremost File Carving',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        if not self.is_available:
            results['error'] = 'foremost not found'
            return results

        try:
            carved = self._carve_files(filepath)
            results['details']['carved_files'] = carved[:20]

            if carved:
                results['suspicious'] = True
                results['confidence'] = min(len(carved) * 0.3, 1.0)
                results['details']['carved_count'] = len(carved)

                total_size = sum(f.get('size', 0) for f in carved)
                results['details']['total_carved_size'] = total_size

                types = set(f.get('type', 'unknown') for f in carved)
                results['details']['carved_types'] = list(types)

        except Exception as e:
            results['error'] = str(e)

        return results

    def _carve_files(self, filepath: str) -> List[Dict[str, Any]]:
        carved = []
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                proc = subprocess.run(
                    ['foremost', '-i', filepath, '-o', tmpdir, '-T'],
                    capture_output=True, text=True, timeout=30,
                )
                audit = os.path.join(tmpdir, 'audit.txt')
                if os.path.exists(audit):
                    with open(audit, 'r') as f:
                        for line in f:
                            line = line.strip()
                            if not line or line.startswith('#'):
                                continue
                            parts = line.split()
                            if len(parts) >= 3:
                                try:
                                    carved.append({
                                        'type': parts[0],
                                        'offset': parts[1],
                                        'size': int(parts[2]) if parts[2].isdigit() else 0,
                                        'filename': parts[3] if len(parts) > 3 else '',
                                    })
                                except (ValueError, IndexError):
                                    pass

                for root, dirs, files in os.walk(tmpdir):
                    for fname in files:
                        if fname == 'audit.txt':
                            continue
                        fpath = os.path.join(root, fname)
                        relpath = os.path.relpath(fpath, tmpdir)
                        try:
                            fsize = os.path.getsize(fpath)
                            already = any(c.get('filename') == relpath for c in carved)
                            if not already:
                                with open(fpath, 'rb') as f:
                                    header = f.read(4)
                                ftype = self._guess_type(header)
                                carved.append({
                                    'type': ftype,
                                    'offset': '0',
                                    'size': fsize,
                                    'filename': relpath,
                                })
                        except Exception:
                            pass

        except Exception:
            pass
        return carved

    def _guess_type(self, header: bytes) -> str:
        signatures = {
            b'\xff\xd8\xff': 'jpg',
            b'\x89PNG': 'png',
            b'GIF8': 'gif',
            b'BM': 'bmp',
            b'PK': 'zip',
            b'\x1f\x8b': 'gz',
            b'\x50\x4b': 'zip',
            b'\x25\x50\x44\x46': 'pdf',
            b'\x7fELF': 'elf',
            b'MZ': 'exe',
        }
        for sig, ftype in signatures.items():
            if header[:len(sig)] == sig:
                return ftype
        return 'unknown'

    def get_carved_files(self, filepath: str) -> List[Dict[str, Any]]:
        if not self.is_available:
            return []
        return self._carve_files(filepath)

    def get_supported_formats(self) -> list:
        return ['*']
