import subprocess
import re
import shutil
from typing import Dict, Any, Optional, List


class ZStegDetector:

    def __init__(self):
        self._available = None

    @property
    def is_available(self) -> bool:
        if self._available is None:
            self._available = shutil.which('zsteg') is not None
        return self._available

    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'zsteg Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
            'extracted_data': None,
        }

        if not self.is_available:
            results['error'] = 'zsteg not found in PATH'
            return results

        try:
            quick_scan = self._run_zsteg(filepath, verbose=False, timeout=30)
            results['details']['quick_scan'] = quick_scan

            findings = quick_scan.get('findings', [])
            results['details']['finding_count'] = len(findings)

            if findings:
                results['suspicious'] = True
                results['confidence'] = min(len(findings) * 0.15, 1.0)

                best = max(findings, key=lambda f: len(f.get('data', '')))
                results['details']['best_finding'] = {
                    'params': best.get('params', ''),
                    'data_preview': best.get('data', '')[:500],
                    'data_size': len(best.get('data', '')),
                }

                strings = []
                for f in findings:
                    data = f.get('data', '')
                    printable = ''.join(c for c in data if 32 <= ord(c) < 127)
                    if len(printable) >= 8:
                        strings.append({
                            'params': f.get('params', ''),
                            'string': printable[:200],
                        })
                if strings:
                    results['details']['strings_found'] = strings[:10]

            if not findings:
                verbose_scan = self._run_zsteg(filepath, verbose=True, timeout=60)
                findings_v = verbose_scan.get('findings', [])
                if findings_v:
                    results['details']['verbose_findings'] = len(findings_v)
                    results['suspicious'] = True
                    results['confidence'] = min(len(findings_v) * 0.12, 1.0)

            stderr = quick_scan.get('stderr', '')
            if 'error' in stderr.lower() or 'warning' in stderr.lower():
                results['details']['warnings'] = stderr[:500]

        except Exception as e:
            results['error'] = str(e)

        return results

    def extract(self, filepath: str, params: str) -> Optional[bytes]:
        if not self.is_available:
            return None

        try:
            cmd = ['zsteg', '-E', params, filepath]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                timeout=120,
            )
            if proc.returncode == 0 and proc.stdout:
                return proc.stdout
        except Exception:
            pass

        return None

    def extract_all_strings(self, filepath: str) -> List[Dict[str, str]]:
        if not self.is_available:
            return []

        results = []

        try:
            cmd = ['zsteg', '-a', '--strings', 'all', '-n', '4', filepath]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
            )

            output = proc.stdout
            for line in output.strip().split('\n'):
                parsed = self._parse_finding_line(line)
                if parsed:
                    results.append(parsed)

        except Exception:
            pass

        return results

    def _run_zsteg(self, filepath: str, verbose: bool = False, timeout: int = 60) -> Dict[str, Any]:
        cmd = ['zsteg']

        if verbose:
            cmd.extend(['-a', '-v', '--strings', 'all', '-n', '6'])
        else:
            cmd.extend(['-b', '1-4', '--strings', 'first', '-n', '8'])

        cmd.append(filepath)

        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

        findings = []
        for line in proc.stdout.strip().split('\n'):
            parsed = self._parse_finding_line(line)
            if parsed:
                findings.append(parsed)

        return {
            'command': ' '.join(cmd),
            'returncode': proc.returncode,
            'stdout': proc.stdout[:5000],
            'stderr': proc.stderr[:2000],
            'findings': findings,
        }

    def _parse_finding_line(self, line: str) -> Optional[Dict[str, str]]:
        line = line.strip()
        if not line:
            return None

        m = re.match(
            r'^\[?\s*(\d+[a-z]*(?:,[a-z0-9]+)*(?:,(?:lsb|msb))?(?:,(?:xy|yx|XY|YX|xY|Xy|bY))?)\s*\]?\s*'
            r'(?:(\d+)\s*bytes?\s*)?'
            r'(.*)$',
            line,
        )
        if m:
            params = m.group(1)
            size = m.group(2) or ''
            data = m.group(3).strip()
            return {
                'params': params,
                'size': size,
                'data': data,
                'raw_line': line,
            }

        if any(kw in line.lower() for kw in ['file:', 'string:', 'text:', 'data:']):
            return {
                'params': 'general',
                'data': line,
                'raw_line': line,
            }

        return None

    def get_supported_formats(self) -> List[str]:
        return ['.png', '.bmp']


class ZStegExtractor:

    @staticmethod
    def extract_all(filepath: str) -> List[Dict[str, Any]]:
        detector = ZStegDetector()
        if not detector.is_available:
            return []

        results = []

        try:
            cmd = ['zsteg', '-b', '1-4', '--strings', 'first', '-n', '8', filepath]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )

            for line in proc.stdout.strip().split('\n'):
                parsed = detector._parse_finding_line(line)
                if parsed and parsed.get('data'):
                    data = parsed['data']

                    if any(skip in data.lower() for skip in ['0x00 0x00', '\\x00\\x00']):
                        continue

                    printable = ''.join(c for c in data if 32 <= ord(c) < 127)
                    if len(printable) >= 8:
                        results.append({
                            'method': f"zsteg [{parsed.get('params', '?')}]",
                            'data': printable,
                            'raw_size': len(data),
                        })

            for params in ['1b,rgb,lsb', '1b,bgr,lsb',
                           '1b,r,lsb', '1b,g,lsb', '1b,b,lsb']:
                try:
                    extracted = detector.extract(filepath, params)
                    if extracted and len(extracted) > 16:
                        printable = ''.join(
                            chr(b) if 32 <= b < 127 else '.'
                            for b in extracted[:2000]
                        )
                        if sum(c != '.' for c in printable) > len(printable) * 0.5:
                            results.append({
                                'method': f"zsteg extract [{params}]",
                                'data': printable.rstrip('.'),
                                'raw_size': len(extracted),
                            })
                except Exception:
                    continue

        except Exception:
            pass

        return results
