import subprocess
import shutil
import re
from typing import Dict, Any, Optional, List


class StegHideDetector:

    def __init__(self):
        self._available = None

    @property
    def is_available(self) -> bool:
        if self._available is None:
            self._available = shutil.which('steghide') is not None
        return self._available

    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'StegHide Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
            'extracted_data': None,
        }

        if not self.is_available:
            results['error'] = 'steghide not found in PATH'
            return results

        try:
            info = self._get_info(filepath)
            results['details']['info'] = info

            if info.get('has_embedded_data', False):
                results['suspicious'] = True
                results['confidence'] = 0.9
                results['details']['embedded_size'] = info.get('embedded_size', 0)

            if info.get('has_encryption', False):
                results['details']['encrypted'] = True
                results['confidence'] = max(results['confidence'], 0.7)

            extracted = self._try_extract(filepath)
            if extracted:
                results['extracted_data'] = extracted
                results['suspicious'] = True
                results['confidence'] = max(results['confidence'], 0.95)
                results['details']['extracted_size'] = len(extracted)

        except Exception as e:
            results['error'] = str(e)

        return results

    def _get_info(self, filepath: str) -> Dict[str, Any]:
        result = {
            'has_embedded_data': False,
            'has_encryption': False,
            'raw_output': '',
        }

        try:
            cmd = ['steghide', 'info', filepath]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                input='\n',
            )

            output = proc.stdout + proc.stderr
            result['raw_output'] = output[:2000]

            if 'embedded file' in output.lower():
                result['has_embedded_data'] = True

                size_m = re.search(r'embedded file.*?(\d+)\s*bytes', output, re.IGNORECASE)
                if size_m:
                    result['embedded_size'] = int(size_m.group(1))

                if 'encrypted' in output.lower():
                    result['has_encryption'] = True

                algo_m = re.search(r'algorithm:\s*(\S+)', output, re.IGNORECASE)
                if algo_m:
                    result['algorithm'] = algo_m.group(1)

                mode_m = re.search(r'encryption mode:\s*(\S+)', output, re.IGNORECASE)
                if mode_m:
                    result['encryption_mode'] = mode_m.group(1)

        except subprocess.TimeoutExpired:
            result['error'] = 'timeout'
        except Exception as e:
            result['error'] = str(e)

        return result

    def _try_extract(self, filepath: str, passphrase: str = '') -> Optional[bytes]:
        import tempfile
        import os

        try:
            with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as tf:
                outpath = tf.name

            cmd = ['steghide', 'extract', '-sf', filepath, '-xf', outpath, '-p', passphrase, '-f']
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )

            if proc.returncode == 0 and os.path.exists(outpath):
                with open(outpath, 'rb') as f:
                    data = f.read()
                os.unlink(outpath)
                if data:
                    return data

            if os.path.exists(outpath):
                os.unlink(outpath)

        except Exception:
            pass

        return None

    def extract_with_passphrase(self, filepath: str, passphrase: str = '') -> Optional[bytes]:
        return self._try_extract(filepath, passphrase)

    def try_common_passphrases(self, filepath: str) -> Dict[str, bytes]:
        if not self.is_available:
            return {}

        results = {}

        passphrases = [
            '', 'password', '123456', 'admin', 'secret', 'steghide',
            'hidden', 'test', 'root', 'pass', 'letmein', 'welcome',
        ]

        for pw in passphrases:
            extracted = self._try_extract(filepath, pw)
            if extracted and len(extracted) > 0:
                results[pw or '(empty)'] = extracted

        return results

    def get_supported_formats(self) -> List[str]:
        return ['.jpg', '.jpeg', '.bmp']
