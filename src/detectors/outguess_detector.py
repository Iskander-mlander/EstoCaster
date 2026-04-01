import subprocess
import shutil
import re
from typing import Dict, Any, Optional


class OutguessDetector:

    def __init__(self):
        self._available = None

    @property
    def is_available(self) -> bool:
        if self._available is None:
            self._available = shutil.which('outguess') is not None
        return self._available

    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'OutGuess Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        if not self.is_available:
            results['error'] = 'outguess not found'
            return results

        try:
            probe = self._probe_file(filepath)
            results['details']['probe'] = probe

            if probe.get('has_embedded', False):
                results['suspicious'] = True
                results['confidence'] = 0.9
                results['details']['embedded_bits'] = probe.get('embedded_bits', 0)

            extracted = self._extract(filepath)
            if extracted:
                results['extracted_data'] = extracted
                results['suspicious'] = True
                results['confidence'] = 0.95
                results['details']['extracted_size'] = len(extracted)

        except Exception as e:
            results['error'] = str(e)

        return results

    def _probe_file(self, filepath: str) -> Dict[str, Any]:
        result = {}
        try:
            proc = subprocess.run(
                ['outguess', '-r', filepath, '/dev/null'],
                capture_output=True, text=True, timeout=30,
            )
            output = proc.stdout + proc.stderr
            result['raw_output'] = output[:1000]

            bits_m = re.search(r'(\d+)\s*bits?\s*(?:hidden|embedded|storing)', output, re.I)
            if bits_m:
                result['has_embedded'] = True
                result['embedded_bits'] = int(bits_m.group(1))

            if 'extracting' in output.lower() or 'embedded' in output.lower():
                result['has_embedded'] = True

            if proc.returncode == 0:
                result['extraction_ok'] = True

        except subprocess.TimeoutExpired:
            result['error'] = 'timeout'
        except Exception as e:
            result['error'] = str(e)
        return result

    def _extract(self, filepath: str, passphrase: str = '') -> Optional[bytes]:
        import tempfile, os
        try:
            with tempfile.NamedTemporaryFile(delete=False) as tf:
                outpath = tf.name

            cmd = ['outguess', '-r', filepath, outpath]
            if passphrase:
                cmd = ['outguess', '-k', passphrase, '-r', filepath, outpath]

            proc = subprocess.run(cmd, capture_output=True, timeout=30)

            if proc.returncode == 0 and os.path.exists(outpath):
                with open(outpath, 'rb') as f:
                    data = f.read()
                os.unlink(outpath)
                return data if data else None

            if os.path.exists(outpath):
                os.unlink(outpath)

        except Exception:
            pass
        return None

    def extract_with_key(self, filepath: str, key: str = '') -> Optional[bytes]:
        return self._extract(filepath, key)

    def try_common_keys(self, filepath: str) -> Dict[str, bytes]:
        if not self.is_available:
            return {}
        results = {}
        for key in ['', 'password', 'secret', 'key', 'hidden', 'steg']:
            data = self._extract(filepath, key)
            if data and len(data) > 0:
                results[key or '(empty)'] = data
        return results

    def get_supported_formats(self) -> list:
        return ['.jpg', '.jpeg', '.ppm', '.pgm']
