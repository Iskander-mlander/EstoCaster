import os
import time
from datetime import datetime
from typing import Dict, Any, Optional, List, Callable
from pathlib import Path


class ForensicWorkflow:
    PHASES = [
        'preparation',
        'identification',
        'structural_analysis',
        'steganography_tests',
        'statistical_analysis',
        'bit_plane_analysis',
        'bruteforce',
        'extracted_data_analysis',
        'report_generation',
        'preservation',
    ]

    PHASE_LABELS = {
        'preparation': 'FASE 0: Preparación y Contexto',
        'identification': 'FASE 1: Identificación y Caracterización',
        'structural_analysis': 'FASE 2: Análisis Estructural',
        'steganography_tests': 'FASE 3: Pruebas de Esteganografía',
        'statistical_analysis': 'FASE 4: Análisis Estadístico',
        'bit_plane_analysis': 'FASE 5: Análisis de Planos de Bits',
        'bruteforce': 'FASE 6: Fuerza Bruta / Diccionario',
        'extracted_data_analysis': 'FASE 7: Análisis de Datos Extraídos',
        'report_generation': 'FASE 8: Generación de Informe',
        'preservation': 'FASE 9: Preservación y Archivo',
    }

    def __init__(self, case, progress_callback: Callable = None):
        self.case = case
        self.progress_callback = progress_callback
        self.results: Dict[str, Any] = {}
        self.timings: Dict[str, float] = {}

    def run_full(self, filepath: str, origin: str = '') -> Dict[str, Any]:
        file_record = self.case.add_file(filepath, origin)
        file_idx = len(self.case.files) - 1

        for phase in self.PHASES:
            self._update_progress(phase, 0, f"Iniciando {self.PHASE_LABELS[phase]}")
            start = time.time()

            try:
                method = getattr(self, f'_phase_{phase}', None)
                if method:
                    method(filepath, file_record, file_idx)
                self.case.complete_phase(phase)
            except Exception as e:
                self.case.add_finding(
                    phase, file_idx, 'workflow', f'Error: {str(e)}', 0.0
                )

            elapsed = time.time() - start
            self.timings[phase] = elapsed
            self._update_progress(phase, 100,
                                  f"Completado en {elapsed:.1f}s")

        report_gen = __import__(
            'src.core.report_generator', fromlist=['ForensicReportGenerator']
        ).ForensicReportGenerator(self.case)
        report = report_gen.generate()

        return {
            'case_summary': self.case.get_summary(),
            'timings': self.timings,
            'report_path': os.path.join(
                self.case.get_phase_dir('informe'),
                f'FORENSIC_REPORT_{self.case.case_id}.md'
            ),
        }

    def _phase_preparation(self, filepath: str, file_record: dict,
                            file_idx: int):
        integrity = self.case.verify_integrity(file_idx)
        self.case.add_finding(
            'preparation', file_idx, 'integrity_check',
            'Integridad verificada' if integrity else 'INTEGRIDAD COMPROMETIDA',
            1.0 if integrity else 0.0,
        )

        from ..detectors.external_tools import ExternalToolsManager
        mgr = ExternalToolsManager()
        tools_info = mgr.get_system_info()
        self.case.save_phase_output(
            'original', 'tools_available.json',
            str(tools_info)
        )

    def _phase_identification(self, filepath: str, file_record: dict,
                               file_idx: int):
        from ..utils.format_detector import detect_file_format, compute_file_hashes
        from ..utils.file_utils import get_file_metadata
        import subprocess

        fmt = detect_file_format(filepath)
        self.case.add_finding(
            'identification', file_idx, 'file',
            f"Formato: {fmt['format']}, Categoría: {fmt['category']}",
            1.0
        )

        hashes = compute_file_hashes(filepath)
        self.case.save_phase_output(
            'metadata', 'hashes.json', str(hashes)
        )

        try:
            proc = subprocess.run(
                ['file', filepath], capture_output=True, text=True, timeout=10
            )
            self.case.save_phase_output(
                'metadata', 'file_command.txt', proc.stdout
            )
            self.case.add_finding(
                'identification', file_idx, 'file', proc.stdout.strip(), 1.0
            )
        except Exception:
            pass

        try:
            proc = subprocess.run(
                ['xxd', filepath], capture_output=True, text=True, timeout=10
            )
            header = '\n'.join(proc.stdout.split('\n')[:20])
            self.case.save_phase_output('metadata', 'header_hex.txt', header)
        except Exception:
            pass

        try:
            from ..detectors.exiftool_detector import ExifToolDetector
            et = ExifToolDetector()
            if et.is_available:
                meta = et.get_all_tags(filepath)
                meta_str = '\n'.join(f'{k}: {v}' for k, v in meta.items())
                self.case.save_phase_output('metadata', 'exiftool.txt', meta_str)

                anomalies = et._detect_anomalies(meta)
                for a in anomalies:
                    self.case.add_finding(
                        'identification', file_idx, 'exiftool',
                        f"Anomalía: {a.get('type', '?')} en {a.get('tag', '?')}",
                        0.6
                    )
        except Exception:
            pass

    def _phase_structural_analysis(self, filepath: str, file_record: dict,
                                    file_idx: int):
        from ..detectors.binwalk_detector import BinwalkDetector
        from ..detectors.foremost_detector import ForemostDetector

        bw = BinwalkDetector()
        if bw.is_available:
            result = bw.analyze(filepath)
            self.case.save_phase_output(
                'binwalk', 'scan.txt',
                str(result.get('details', {}))
            )
            for sig in result.get('details', {}).get('signatures', []):
                self.case.add_finding(
                    'structural_analysis', file_idx, 'binwalk',
                    f"Firma @ {sig['hex_offset']}: {sig['description']}",
                    0.8
                )
            if result.get('suspicious', False):
                self.case.add_finding(
                    'structural_analysis', file_idx, 'binwalk',
                    f"{result['details'].get('embedded_count', 0)} archivos embebidos",
                    result['confidence']
                )

        fm = ForemostDetector()
        if fm.is_available:
            result = fm.analyze(filepath)
            self.case.save_phase_output(
                'foremost', 'carved.txt',
                str(result.get('details', {}))
            )
            if result.get('suspicious', False):
                self.case.add_finding(
                    'structural_analysis', file_idx, 'foremost',
                    f"{result['details'].get('carved_count', 0)} archivos recuperados",
                    result['confidence']
                )

        from ..detectors.strings_extractor import StringsExtractor
        se = StringsExtractor()
        if se.is_available:
            strings = se.get_strings(filepath, min_length=8)
            self.case.save_phase_output(
                'strings', 'strings.txt', '\n'.join(strings)
            )

            suspicious = se._find_suspicious_strings(strings)
            for s in suspicious[:10]:
                self.case.add_finding(
                    'structural_analysis', file_idx, 'strings',
                    f"Sospechosa [{s['keyword']}]: {s['string'][:80]}",
                    0.5
                )

    def _phase_steganography_tests(self, filepath: str, file_record: dict,
                                    file_idx: int):
        ext = Path(filepath).suffix.lower()

        from ..detectors.zsteg_detector import ZStegDetector
        from ..detectors.steghide_detector import StegHideDetector
        from ..detectors.outguess_detector import OutguessDetector

        if ext in ('.png', '.bmp'):
            zsteg = ZStegDetector()
            if zsteg.is_available:
                result = zsteg.analyze(filepath)
                self.case.save_phase_output(
                    'steganography', 'zsteg.txt',
                    str(result.get('details', {}))
                )
                if result.get('suspicious', False):
                    self.case.add_finding(
                        'steganography_tests', file_idx, 'zsteg',
                        f"Datos ocultos detectados",
                        result['confidence']
                    )
                    best = result.get('details', {}).get('best_finding', {})
                    if best:
                        self.case.add_finding(
                            'steganography_tests', file_idx, 'zsteg',
                            f"Mejor hallazgo: {best.get('params', '?')}",
                            result['confidence'],
                            best.get('data_preview', '')
                        )

        if ext in ('.jpg', '.jpeg', '.bmp'):
            steghide = StegHideDetector()
            if steghide.is_available:
                result = steghide.analyze(filepath)
                self.case.save_phase_output(
                    'steganography', 'steghide.txt',
                    str(result.get('details', {}))
                )
                if result.get('suspicious', False):
                    self.case.add_finding(
                        'steganography_tests', file_idx, 'steghide',
                        f"Datos embebidos detectados",
                        result['confidence']
                    )

        if ext in ('.jpg', '.jpeg', '.ppm', '.pgm'):
            outguess = OutguessDetector()
            if outguess.is_available:
                result = outguess.analyze(filepath)
                self.case.save_phase_output(
                    'steganography', 'outguess.txt',
                    str(result.get('details', {}))
                )
                if result.get('suspicious', False):
                    self.case.add_finding(
                        'steganography_tests', file_idx, 'outguess',
                        f"Datos ocultos detectados",
                        result['confidence']
                    )

        if ext in ('.png', '.bmp'):
            from ..detectors.zsteg_detector import ZStegExtractor
            msgs = ZStegExtractor.extract_all(filepath)
            if msgs:
                for m in msgs[:5]:
                    self.case.add_finding(
                        'steganography_tests', file_idx, 'zsteg_extract',
                        f"Cadena extraída: {str(m.get('data', ''))[:80]}",
                        0.7,
                        m.get('data', '')
                    )

    def _phase_statistical_analysis(self, filepath: str, file_record: dict,
                                     file_idx: int):
        from ..utils.crypto_utils import analyze_entropy

        with open(filepath, 'rb') as f:
            data = f.read()
        entropy = analyze_entropy(data)

        self.case.save_phase_output(
            'entropy', 'entropy.txt',
            f"File: {filepath}\nEntropy: {entropy:.4f} bits\n"
            f"Max: 8.0\nSuspicious: {entropy > 7.5}"
        )

        if entropy > 7.5:
            self.case.add_finding(
                'statistical_analysis', file_idx, 'entropy',
                f"Entropía alta: {entropy:.4f} bits",
                min((entropy - 7.0) / 1.0, 1.0)
            )

        ext = Path(filepath).suffix.lower()

        if ext in ('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.gif'):
            from ..detectors.chi_square_detector import ChiSquareDetector
            cs = ChiSquareDetector()
            result = cs.analyze_image(filepath)
            if result.get('suspicious', False):
                self.case.add_finding(
                    'statistical_analysis', file_idx, 'chi_square',
                    f"Chi-Square sospechoso",
                    result['confidence']
                )

            from ..detectors.statistical_detector import StatisticalDetector
            sd = StatisticalDetector()
            result = sd.analyze_image(filepath)
            if result.get('suspicious', False):
                self.case.add_finding(
                    'statistical_analysis', file_idx, 'statistical',
                    f"Análisis estadístico sospechoso",
                    result['confidence']
                )

    def _phase_bit_plane_analysis(self, filepath: str, file_record: dict,
                                   file_idx: int):
        ext = Path(filepath).suffix.lower()
        if ext not in ('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.gif'):
            return

        from ..detectors.bitplane_analyzer import BitPlaneAnalyzer
        bp = BitPlaneAnalyzer()
        output_dir = self.case.get_phase_dir('bit_planes')

        result = bp.analyze(filepath, output_dir=output_dir)

        if result.get('suspicious', False):
            self.case.add_finding(
                'bit_plane_analysis', file_idx, 'bit_plane',
                f"LSB sospechoso detectado",
                result['confidence']
            )

            details = result.get('details', {})
            for key, stats in details.get('plane_stats', {}).items():
                if 'bit0' in key and stats.get('entropy', 0) > 0.95:
                    self.case.add_finding(
                        'bit_plane_analysis', file_idx, 'bit_plane',
                        f"{key}: entropía={stats['entropy']:.4f}",
                        result['confidence']
                    )

    def _phase_bruteforce(self, filepath: str, file_record: dict,
                           file_idx: int):
        has_protection = False
        for f in self.case.findings:
            if f.get('tool') == 'steghide' and 'encrypted' in f.get('result', '').lower():
                has_protection = True
                break

        if not has_protection:
            return

        from ..core.brute_force import BruteForceEngine
        bf = BruteForceEngine()
        dictionary = bf.generate_context_dictionary(filepath)

        result = bf.crack_all(filepath, dictionary=dictionary, max_attempts=200)

        self.case.save_phase_output(
            'bruteforce', 'results.json', str(result)
        )

        if result.get('any_success'):
            for tool in ('steghide', 'outguess'):
                tool_result = result.get(tool, {})
                if tool_result.get('success'):
                    self.case.add_finding(
                        'bruteforce', file_idx, f'bruteforce_{tool}',
                        f"Contraseña: {tool_result['password']}",
                        0.95,
                        tool_result
                    )

    def _phase_extracted_data_analysis(self, filepath: str, file_record: dict,
                                        file_idx: int):
        extracted_dir = self.case.get_phase_dir('extracted')

        from ..utils.format_detector import extract_embedded_files
        embedded = extract_embedded_files(filepath)
        if embedded:
            for emb in embedded[:5]:
                self.case.add_finding(
                    'extracted_data_analysis', file_idx, 'embedded',
                    f"Firma {emb['format']} @ {emb['hex_offset']}",
                    0.6
                )

        for f in self.case.findings:
            data = f.get('data')
            if data and isinstance(data, (str, bytes)):
                if isinstance(data, str) and len(data) > 20:
                    self.case.save_phase_output(
                        'extracted', f'extracted_{f["tool"]}.txt', data
                    )
                elif isinstance(data, bytes) and len(data) > 20:
                    self.case.save_phase_binary(
                        'extracted', f'extracted_{f["tool"]}.bin', data
                    )

    def _phase_report_generation(self, filepath: str, file_record: dict,
                                  file_idx: int):
        pass

    def _phase_preservation(self, filepath: str, file_record: dict,
                             file_idx: int):
        import hashlib
        case_dir = self.case.case_dir
        for root, dirs, files in os.walk(case_dir):
            for fname in files:
                fpath = os.path.join(root, fname)
                with open(fpath, 'rb') as f:
                    file_hash = hashlib.sha256(f.read()).hexdigest()
                hash_path = fpath + '.sha256'
                with open(hash_path, 'w') as f:
                    f.write(f'{file_hash}  {fname}\n')

    def _update_progress(self, phase: str, percent: int, message: str):
        if self.progress_callback:
            self.progress_callback(
                self.PHASES.index(phase) if phase in self.PHASES else 0,
                len(self.PHASES),
                phase,
                percent,
                message
            )
