from typing import Dict, Any, Optional, List
from pathlib import Path


class ImageAnalyzer:
    
    def __init__(self):
        from ..detectors.lsb_detector import LSBDetector
        from ..detectors.frequency_detector import FrequencyDetector, FourierAnalyzer, WaveletDetector
        from ..detectors.chi_square_detector import ChiSquareDetector
        from ..detectors.statistical_detector import StatisticalDetector, PaletteAnalyzer
        from ..detectors.zsteg_detector import ZStegDetector, ZStegExtractor
        from ..detectors.steghide_detector import StegHideDetector
        from ..detectors.outguess_detector import OutguessDetector
        from ..detectors.exiftool_detector import ExifToolDetector
        from ..extractors.message_extractor import MetadataExtractor
        
        self.lsb_detector = LSBDetector()
        self.frequency_detector = FrequencyDetector()
        self.fourier_analyzer = FourierAnalyzer()
        self.wavelet_detector = WaveletDetector()
        self.chi_square_detector = ChiSquareDetector()
        self.statistical_detector = StatisticalDetector()
        self.palette_analyzer = PaletteAnalyzer()
        self.zsteg_detector = ZStegDetector()
        self.zsteg_extractor = ZStegExtractor()
        self.steghide_detector = StegHideDetector()
        self.outguess_detector = OutguessDetector()
        self.exiftool_detector = ExifToolDetector()
        self.metadata_extractor = MetadataExtractor()
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'file': filepath,
            'category': 'image',
            'analyses': {},
            'extracted_messages': [],
            'suspicious': False,
            'confidence': 0.0,
            'summary': '',
        }
        
        try:
            results['metadata'] = self.metadata_extractor.extract_image_metadata(filepath)
            
            lsb_result = self.lsb_detector.analyze(filepath)
            results['analyses']['lsb'] = lsb_result
            
            freq_result = self.frequency_detector.analyze(filepath)
            results['analyses']['frequency'] = freq_result
            
            fourier_result = self.fourier_analyzer.analyze(filepath)
            results['analyses']['fourier'] = fourier_result
            
            chi_result = self.chi_square_detector.analyze_image(filepath)
            results['analyses']['chi_square'] = chi_result
            
            stat_result = self.statistical_detector.analyze_image(filepath)
            results['analyses']['statistical'] = stat_result
            
            palette_result = self.palette_analyzer.analyze(filepath)
            results['analyses']['palette'] = palette_result
            
            try:
                wavelet_result = self.wavelet_detector.analyze(filepath)
                results['analyses']['wavelet'] = wavelet_result
            except Exception:
                pass
            
            try:
                ext = Path(filepath).suffix.lower()
                if ext in ('.png', '.bmp'):
                    zsteg_result = self.zsteg_detector.analyze(filepath)
                    results['analyses']['zsteg'] = zsteg_result
                    if zsteg_result.get('suspicious', False):
                        results['suspicious'] = True
                        results['confidence'] = max(results['confidence'],
                                                    zsteg_result['confidence'])
            except Exception:
                pass
            
            try:
                ext = Path(filepath).suffix.lower()
                if ext in ('.jpg', '.jpeg', '.bmp') and self.steghide_detector.is_available:
                    sh_result = self.steghide_detector.analyze(filepath)
                    results['analyses']['steghide'] = sh_result
                    if sh_result.get('suspicious', False):
                        results['suspicious'] = True
                        results['confidence'] = max(results['confidence'],
                                                    sh_result['confidence'])
                        extracted = sh_result.get('extracted_data')
                        if extracted:
                            decoded = self._try_decode_extracted(extracted)
                            if decoded:
                                results['extracted_messages'].append({
                                    'method': 'StegHide Extraction',
                                    'data': decoded,
                                    'raw_size': len(extracted),
                                })
                            else:
                                results['extracted_messages'].append({
                                    'method': 'StegHide Extraction (binary)',
                                    'data': extracted.hex()[:500],
                                    'raw_size': len(extracted),
                                })
            except Exception:
                pass
            
            try:
                ext = Path(filepath).suffix.lower()
                if ext in ('.jpg', '.jpeg', '.ppm', '.pgm') and self.outguess_detector.is_available:
                    og_result = self.outguess_detector.analyze(filepath)
                    results['analyses']['outguess'] = og_result
                    if og_result.get('suspicious', False):
                        results['suspicious'] = True
                        results['confidence'] = max(results['confidence'],
                                                    og_result['confidence'])
                        extracted = og_result.get('extracted_data')
                        if extracted:
                            decoded = self._try_decode_extracted(extracted)
                            if decoded:
                                results['extracted_messages'].append({
                                    'method': 'OutGuess Extraction',
                                    'data': decoded,
                                    'raw_size': len(extracted),
                                })
            except Exception:
                pass
            
            try:
                if self.exiftool_detector.is_available:
                    exif_result = self.exiftool_detector.analyze(filepath)
                    results['analyses']['exiftool'] = exif_result
                    if exif_result.get('suspicious', False):
                        results['suspicious'] = True
                        results['confidence'] = max(results['confidence'],
                                                    exif_result['confidence'])
            except Exception:
                pass
            
            from ..extractors.message_extractor import MetadataExtractor
            from ..detectors.lsb_detector import LSBExtractor
            from ..utils.format_detector import extract_embedded_files
            
            for channel in range(3):
                for bit in range(2):
                    extracted = LSBExtractor.extract(filepath, channel=channel, bit=bit, max_bytes=65536)
                    if extracted and len(extracted) > 8:
                        decoded = self._try_decode_extracted(extracted)
                        if decoded:
                            results['extracted_messages'].append({
                                'method': f'LSB Channel {channel} Bit {bit}',
                                'data': decoded,
                                'raw_size': len(extracted),
                            })
            
            embedded = extract_embedded_files(filepath)
            if embedded:
                results['analyses']['embedded_files'] = embedded
                results['extracted_messages'].append({
                    'method': 'Embedded File Signatures',
                    'data': f"Found {len(embedded)} potential embedded file signatures",
                    'raw_size': 0,
                })
            
            try:
                ext = Path(filepath).suffix.lower()
                if ext in ('.png', '.bmp') and self.zsteg_detector.is_available:
                    zsteg_msgs = self.zsteg_extractor.extract_all(filepath)
                    added = 0
                    for msg in zsteg_msgs:
                        if added >= 20:
                            break
                        if msg.get('data') and len(msg['data']) >= 8:
                            already = any(
                                m.get('data', '')[:50] == msg['data'][:50]
                                for m in results['extracted_messages']
                            )
                            if not already:
                                results['extracted_messages'].append(msg)
                                added += 1
            except Exception:
                pass
            
            total_confidence = 0.0
            n_analyses = 0
            
            for name, analysis in results['analyses'].items():
                if isinstance(analysis, dict) and 'confidence' in analysis:
                    total_confidence += analysis['confidence']
                    n_analyses += 1
            
            if n_analyses > 0:
                results['confidence'] = total_confidence / n_analyses
                results['suspicious'] = results['confidence'] > 0.3
            
            results['summary'] = self._generate_summary(results)
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _try_decode_extracted(self, data: bytes) -> Optional[str]:
        from ..utils.crypto_utils import try_decode_raw, detect_encoding, find_text_patterns
        
        decodings = try_decode_raw(data)
        
        if decodings:
            for key in ['utf8', 'ascii', 'base64_decoded']:
                if key in decodings:
                    val = decodings[key]
                    if isinstance(val, dict):
                        for sub_key, sub_val in val.items():
                            if isinstance(sub_val, str) and len(sub_val) > 4:
                                return sub_val
                    elif isinstance(val, (str, bytes)):
                        if isinstance(val, bytes):
                            try:
                                return val.decode('utf-8', errors='ignore')[:1000]
                            except Exception:
                                return val.hex()[:1000]
                        return val[:1000]
        
        printable = ''.join(chr(b) if 32 <= b < 127 else '.' for b in data[:500])
        if sum(1 for c in printable if c != '.') > len(printable) * 0.7:
            return printable
        
        return None
    
    def _generate_summary(self, results: Dict[str, Any]) -> str:
        parts = []
        
        if results['suspicious']:
            parts.append(f"SUSPICIOUS (confidence: {results['confidence']:.1%})")
        else:
            parts.append(f"CLEAN (confidence: {1-results['confidence']:.1%})")
        
        flags = []
        for name, analysis in results['analyses'].items():
            if isinstance(analysis, dict) and analysis.get('suspicious', False):
                flags.append(name)
        
        if flags:
            parts.append(f"Flagged by: {', '.join(flags)}")
        
        if results['extracted_messages']:
            parts.append(f"Extracted {len(results['extracted_messages'])} potential messages")
        
        return ' | '.join(parts)
