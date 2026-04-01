import subprocess
import shutil
import json
from typing import Dict, Any, Optional


class ExifToolDetector:

    def __init__(self):
        self._available = None

    @property
    def is_available(self) -> bool:
        if self._available is None:
            self._available = shutil.which('exiftool') is not None
        return self._available

    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'ExifTool Metadata Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        if not self.is_available:
            results['error'] = 'exiftool not found'
            return results

        try:
            metadata = self._extract_all_metadata(filepath)
            results['details']['metadata'] = metadata

            anomalies = self._detect_anomalies(metadata)
            results['details']['anomalies'] = anomalies

            if anomalies:
                results['suspicious'] = True
                results['confidence'] = min(len(anomalies) * 0.2, 1.0)

            maker_notes = self._extract_maker_notes(filepath)
            if maker_notes:
                results['details']['maker_notes_size'] = len(maker_notes)

        except Exception as e:
            results['error'] = str(e)

        return results

    def _extract_all_metadata(self, filepath: str) -> Dict[str, str]:
        result = {}
        try:
            proc = subprocess.run(
                ['exiftool', '-a', '-u', '-json', filepath],
                capture_output=True, text=True, timeout=30,
            )
            if proc.returncode == 0:
                data = json.loads(proc.stdout)
                if data and isinstance(data, list):
                    for key, value in data[0].items():
                        if isinstance(value, (str, int, float, bool)):
                            result[key] = str(value)
                        elif isinstance(value, list):
                            result[key] = ', '.join(str(v) for v in value)[:300]
                        elif isinstance(value, dict):
                            result[key] = str(value)[:300]
            else:
                proc2 = subprocess.run(
                    ['exiftool', '-a', '-u', filepath],
                    capture_output=True, text=True, timeout=30,
                )
                for line in proc2.stdout.strip().split('\n'):
                    if ':' in line:
                        key, _, value = line.partition(':')
                        result[key.strip()] = value.strip()
        except Exception:
            pass
        return result

    def _detect_anomalies(self, metadata: Dict[str, str]) -> list:
        anomalies = []

        suspicious_tags = [
            'Comment', 'UserComment', 'ImageDescription',
            'DocumentName', 'HostComputer', 'Software',
            'Artist', 'Copyright', 'XPComment',
            'XPAuthor', 'XPKeywords', 'XPSubject',
        ]
        for tag in suspicious_tags:
            for key, value in metadata.items():
                if tag.lower() in key.lower() and value and len(value) > 20:
                    printable = sum(1 for c in value if 32 <= ord(c) < 127 or c in '\n\r\t')
                    if printable / len(value) < 0.8:
                        anomalies.append({
                            'type': 'non_printable_in_tag',
                            'tag': key,
                            'value_preview': value[:100],
                        })

        if 'FileSize' in metadata:
            try:
                size = int(metadata['FileSize'])
                if size > 50_000_000:
                    anomalies.append({
                        'type': 'suspiciously_large',
                        'detail': f'File size: {size} bytes',
                    })
            except ValueError:
                pass

        for key, value in metadata.items():
            if value and len(value) > 500:
                anomalies.append({
                    'type': 'unusually_large_field',
                    'tag': key,
                    'size': len(value),
                })

        return anomalies

    def _extract_maker_notes(self, filepath: str) -> Optional[str]:
        try:
            proc = subprocess.run(
                ['exiftool', '-MakerNotes', '-b', filepath],
                capture_output=True, timeout=30,
            )
            if proc.stdout:
                return proc.stdout.hex()[:500]
        except Exception:
            pass
        return None

    def get_all_tags(self, filepath: str) -> Dict[str, str]:
        return self._extract_all_metadata(filepath)

    def get_supported_formats(self) -> list:
        return ['.jpg', '.jpeg', '.png', '.tiff', '.tif', '.gif', '.bmp',
                '.psd', '.raw', '.cr2', '.nef', '.dng', '.mp4', '.avi',
                '.mov', '.mp3', '.flac', '.wav', '.pdf', '.doc', '.docx']
