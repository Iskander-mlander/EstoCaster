from typing import Dict, Any, Optional
from pathlib import Path
import numpy as np


class AudioAnalyzer:
    
    def __init__(self):
        from ..detectors.echo_detector import EchoDetector
        from ..detectors.chi_square_detector import ChiSquareDetector
        from ..detectors.statistical_detector import StatisticalDetector
        from ..extractors.message_extractor import MetadataExtractor, AudioLSBExtractor
        
        self.echo_detector = EchoDetector()
        self.chi_square_detector = ChiSquareDetector()
        self.statistical_detector = StatisticalDetector()
        self.metadata_extractor = MetadataExtractor()
        self.lsb_extractor = AudioLSBExtractor()
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'file': filepath,
            'category': 'audio',
            'analyses': {},
            'extracted_messages': [],
            'suspicious': False,
            'confidence': 0.0,
            'summary': '',
        }
        
        try:
            results['metadata'] = self.metadata_extractor.extract_audio_metadata(filepath)
            
            audio_data, sample_rate = self._load_audio(filepath)
            
            if audio_data is not None:
                echo_result = self.echo_detector.analyze(filepath, audio_data, sample_rate)
                results['analyses']['echo'] = echo_result
                
                chi_result = self.chi_square_detector.analyze_audio(filepath, audio_data)
                results['analyses']['chi_square'] = chi_result
                
                stat_result = self.statistical_detector.analyze_audio(filepath, audio_data, sample_rate)
                results['analyses']['statistical'] = stat_result
                
                from ..utils.crypto_utils import analyze_entropy
                with open(filepath, 'rb') as f:
                    raw_data = f.read()
                results['analyses']['file_entropy'] = {
                    'method': 'File Entropy',
                    'entropy': analyze_entropy(raw_data),
                    'suspicious': analyze_entropy(raw_data) > 7.5,
                    'confidence': max(0, (analyze_entropy(raw_data) - 7.0) / 1.0) if analyze_entropy(raw_data) > 7.0 else 0.0,
                }
                
                for bit in range(2):
                    extracted = self.lsb_extractor.extract(filepath, bit=bit, max_bytes=65536)
                    if extracted and len(extracted) > 8:
                        decoded = self._try_decode_extracted(extracted)
                        if decoded:
                            results['extracted_messages'].append({
                                'method': f'Audio LSB Bit {bit}',
                                'data': decoded,
                                'raw_size': len(extracted),
                            })
                
                if echo_result.get('details', {}).get('echo_parameters', {}).get('has_periodic_echo', False):
                    from ..detectors.echo_detector import EchoExtractor
                    echo_extracted = EchoExtractor.extract(filepath)
                    if echo_extracted and len(echo_extracted) > 8:
                        decoded = self._try_decode_extracted(echo_extracted)
                        if decoded:
                            results['extracted_messages'].append({
                                'method': 'Echo Hiding Extraction',
                                'data': decoded,
                                'raw_size': len(echo_extracted),
                            })
                
                try:
                    from ..extractors.message_extractor import AudioFrequencyExtractor
                    freq_extracted = AudioFrequencyExtractor.extract(filepath, max_bytes=65536)
                    if freq_extracted and len(freq_extracted) > 8:
                        decoded = self._try_decode_extracted(freq_extracted)
                        if decoded:
                            results['extracted_messages'].append({
                                'method': 'Frequency Domain Extraction',
                                'data': decoded,
                                'raw_size': len(freq_extracted),
                            })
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
    
    def _load_audio(self, filepath: str):
        try:
            import soundfile as sf
            return sf.read(filepath, dtype='float64')
        except Exception:
            pass
        
        try:
            import wave
            with wave.open(filepath, 'rb') as wf:
                n_frames = wf.getnframes()
                rate = wf.getframerate()
                n_channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                raw = wf.readframes(n_frames)
                
                if sampwidth == 1:
                    data = np.frombuffer(raw, dtype=np.uint8).astype(np.float64) / 128.0 - 1.0
                elif sampwidth == 2:
                    data = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
                elif sampwidth == 3:
                    data = np.zeros(n_frames * n_channels, dtype=np.float64)
                    for i in range(len(data)):
                        b = raw[i*3:i*3+3]
                        val = int.from_bytes(b, byteorder='little', signed=True)
                        data[i] = val / 8388608.0
                elif sampwidth == 4:
                    data = np.frombuffer(raw, dtype=np.int32).astype(np.float64) / 2147483648.0
                else:
                    return None, None
                
                if n_channels > 1:
                    data = data.reshape(-1, n_channels)
                
                return data, rate
        except Exception:
            return None, None
    
    def _try_decode_extracted(self, data: bytes) -> Optional[str]:
        from ..utils.crypto_utils import try_decode_raw
        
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
