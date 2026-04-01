import os
import json
import hashlib
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List


class ForensicCase:
    CASE_DIRS = [
        '00_original',
        '01_metadata',
        '02_strings',
        '03_binwalk',
        '04_foremost',
        '05_steganography',
        '06_bit_planes',
        '07_entropy',
        '08_bruteforce',
        '09_extracted',
        '10_recursive',
        '11_informe',
    ]

    def __init__(self, base_dir: str, case_id: str = None,
                 analyst: str = '', description: str = ''):
        self.base_dir = os.path.abspath(base_dir)
        self.case_id = case_id or datetime.now().strftime('%Y%m%d_%H%M%S')
        self.analyst = analyst
        self.description = description
        self.created_at = datetime.now().isoformat()
        self.files: List[Dict[str, Any]] = []
        self.phases_completed: List[str] = []
        self.findings: List[Dict[str, Any]] = []
        self.case_dir = os.path.join(self.base_dir, f'caso_{self.case_id}')

    def create(self) -> str:
        os.makedirs(self.case_dir, exist_ok=True)
        for d in self.CASE_DIRS:
            os.makedirs(os.path.join(self.case_dir, d), exist_ok=True)
        self._save_metadata()
        return self.case_dir

    def add_file(self, filepath: str, origin: str = '') -> Dict[str, Any]:
        filepath = os.path.abspath(filepath)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")

        with open(filepath, 'rb') as f:
            data = f.read()

        sha256 = hashlib.sha256(data).hexdigest()
        md5 = hashlib.md5(data).hexdigest()
        filename = os.path.basename(filepath)

        original_path = os.path.join(self.case_dir, '00_original', filename)
        shutil.copy2(filepath, original_path)

        file_record = {
            'filename': filename,
            'original_path': filepath,
            'case_copy': original_path,
            'size': len(data),
            'sha256': sha256,
            'md5': md5,
            'added_at': datetime.now().isoformat(),
            'origin': origin,
            'custody_chain': [{
                'action': 'received',
                'timestamp': datetime.now().isoformat(),
                'hash_verified': True,
            }, {
                'action': 'copied_to_case',
                'timestamp': datetime.now().isoformat(),
                'destination': original_path,
            }],
        }

        hash_path = os.path.join(self.case_dir, '00_original', f'{filename}.hash')
        with open(hash_path, 'w') as f:
            f.write(f'SHA-256: {sha256}\n')
            f.write(f'MD5:     {md5}\n')
            f.write(f'Date:    {datetime.now().isoformat()}\n')

        self.files.append(file_record)
        self._save_metadata()
        return file_record

    def add_finding(self, phase: str, file_idx: int, tool: str,
                    result: str, confidence: float, data: Any = None):
        finding = {
            'phase': phase,
            'file': self.files[file_idx]['filename'] if file_idx < len(self.files) else 'unknown',
            'tool': tool,
            'result': result,
            'confidence': confidence,
            'timestamp': datetime.now().isoformat(),
            'data': data,
        }
        self.findings.append(finding)
        self._save_metadata()
        return finding

    def complete_phase(self, phase_name: str):
        if phase_name not in self.phases_completed:
            self.phases_completed.append(phase_name)
            self._save_metadata()

    def get_phase_dir(self, phase: str) -> str:
        phase_dirs = {
            'original': '00_original',
            'metadata': '01_metadata',
            'strings': '02_strings',
            'binwalk': '03_binwalk',
            'foremost': '04_foremost',
            'steganography': '05_steganography',
            'bit_planes': '06_bit_planes',
            'entropy': '07_entropy',
            'bruteforce': '08_bruteforce',
            'extracted': '09_extracted',
            'recursive': '10_recursive',
            'informe': '11_informe',
        }
        dir_name = phase_dirs.get(phase, phase)
        path = os.path.join(self.case_dir, dir_name)
        os.makedirs(path, exist_ok=True)
        return path

    def save_phase_output(self, phase: str, filename: str, content: str):
        path = os.path.join(self.get_phase_dir(phase), filename)
        with open(path, 'w') as f:
            f.write(content)
        return path

    def save_phase_binary(self, phase: str, filename: str, data: bytes):
        path = os.path.join(self.get_phase_dir(phase), filename)
        with open(path, 'wb') as f:
            f.write(data)
        return path

    def verify_integrity(self, file_idx: int = 0) -> bool:
        if file_idx >= len(self.files):
            return False
        record = self.files[file_idx]
        copy_path = record['case_copy']
        if not os.path.exists(copy_path):
            return False
        with open(copy_path, 'rb') as f:
            data = f.read()
        current_hash = hashlib.sha256(data).hexdigest()
        return current_hash == record['sha256']

    def get_summary(self) -> Dict[str, Any]:
        return {
            'case_id': self.case_id,
            'analyst': self.analyst,
            'description': self.description,
            'created_at': self.created_at,
            'case_dir': self.case_dir,
            'files_count': len(self.files),
            'phases_completed': self.phases_completed,
            'findings_count': len(self.findings),
            'suspicious_findings': sum(
                1 for f in self.findings
                if f.get('confidence', 0) > 0.5
            ),
            'files': [{
                'filename': f['filename'],
                'sha256': f['sha256'][:16] + '...',
                'size': f['size'],
            } for f in self.files],
        }

    def _save_metadata(self):
        meta = {
            'case_id': self.case_id,
            'analyst': self.analyst,
            'description': self.description,
            'created_at': self.created_at,
            'files': self.files,
            'phases_completed': self.phases_completed,
            'findings': self.findings,
        }
        meta_path = os.path.join(self.case_dir, 'case_metadata.json')
        with open(meta_path, 'w') as f:
            json.dump(meta, f, indent=2, default=str)

    @classmethod
    def load(cls, case_dir: str) -> 'ForensicCase':
        meta_path = os.path.join(case_dir, 'case_metadata.json')
        if not os.path.exists(meta_path):
            raise FileNotFoundError(f"No case metadata found in {case_dir}")
        with open(meta_path, 'r') as f:
            meta = json.load(f)
        case = cls(
            base_dir=os.path.dirname(case_dir),
            case_id=meta['case_id'],
            analyst=meta.get('analyst', ''),
            description=meta.get('description', ''),
        )
        case.case_dir = case_dir
        case.created_at = meta.get('created_at', '')
        case.files = meta.get('files', [])
        case.phases_completed = meta.get('phases_completed', [])
        case.findings = meta.get('findings', [])
        return case
