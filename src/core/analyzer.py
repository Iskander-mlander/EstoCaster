from typing import Dict, Any, Optional, List
from pathlib import Path
import os


class Analyzer:
    
    def __init__(self):
        from .image_analyzer import ImageAnalyzer
        from .audio_analyzer import AudioAnalyzer
        from .text_analyzer import TextAnalyzer
        from ..detectors.binwalk_detector import BinwalkDetector
        from ..detectors.foremost_detector import ForemostDetector
        from ..detectors.strings_extractor import StringsExtractor
        from ..detectors.exiftool_detector import ExifToolDetector
        from ..utils.file_utils import get_file_category, collect_files, get_file_metadata
        from ..utils.format_detector import detect_file_format, compute_file_hashes
        from ..utils.crypto_utils import analyze_entropy
        
        self.image_analyzer = ImageAnalyzer()
        self.audio_analyzer = AudioAnalyzer()
        self.text_analyzer = TextAnalyzer()
        self.binwalk_detector = BinwalkDetector()
        self.foremost_detector = ForemostDetector()
        self.strings_extractor = StringsExtractor()
        self.exiftool_detector = ExifToolDetector()
    
    def analyze_file(self, filepath: str) -> Dict[str, Any]:
        from ..utils.file_utils import get_file_category, get_file_metadata
        from ..utils.format_detector import detect_file_format, compute_file_hashes
        from ..utils.crypto_utils import analyze_entropy
        
        result = {
            'file': filepath,
            'metadata': {},
            'format_info': {},
            'hashes': {},
            'analysis': {},
            'extracted_messages': [],
            'file_entropy': 0.0,
            'overall_suspicious': False,
            'overall_confidence': 0.0,
            'errors': [],
        }
        
        try:
            result['metadata'] = get_file_metadata(filepath)
            result['format_info'] = detect_file_format(filepath)
            result['hashes'] = compute_file_hashes(filepath)
            
            with open(filepath, 'rb') as f:
                raw_data = f.read(10485760)
            result['file_entropy'] = analyze_entropy(raw_data)
            
            category = result['format_info'].get('category', 'unknown')
            
            if category == 'unknown':
                from ..utils.file_utils import get_file_category
                category = get_file_category(filepath)
            
            if result['format_info'].get('extension_mismatch', False):
                result['analysis']['extension_mismatch'] = {
                    'method': 'Extension Mismatch Detection',
                    'suspicious': True,
                    'confidence': 0.7,
                    'details': {
                        'magic_format': result['format_info']['magic_format'],
                        'extension_format': result['format_info']['extension_format'],
                    }
                }
                result['overall_suspicious'] = True
                result['overall_confidence'] = 0.7
            
            if category == 'image':
                img_result = self.image_analyzer.analyze(filepath)
                result['analysis'].update(img_result.get('analyses', {}))
                result['extracted_messages'] = img_result.get('extracted_messages', [])
                result['overall_confidence'] = max(result['overall_confidence'], img_result.get('confidence', 0))
                result['overall_suspicious'] = result['overall_suspicious'] or img_result.get('suspicious', False)
                result['image_metadata'] = img_result.get('metadata', {})
                result['image_summary'] = img_result.get('summary', '')
                
            elif category == 'audio':
                audio_result = self.audio_analyzer.analyze(filepath)
                result['analysis'].update(audio_result.get('analyses', {}))
                result['extracted_messages'] = audio_result.get('extracted_messages', [])
                result['overall_confidence'] = max(result['overall_confidence'], audio_result.get('confidence', 0))
                result['overall_suspicious'] = result['overall_suspicious'] or audio_result.get('suspicious', False)
                result['audio_metadata'] = audio_result.get('metadata', {})
                result['audio_summary'] = audio_result.get('summary', '')
                
            elif category == 'text':
                text_result = self.text_analyzer.analyze(filepath)
                result['analysis'].update(text_result.get('analyses', {}))
                result['extracted_messages'] = text_result.get('extracted_messages', [])
                result['overall_confidence'] = max(result['overall_confidence'], text_result.get('confidence', 0))
                result['overall_suspicious'] = result['overall_suspicious'] or text_result.get('suspicious', False)
                result['text_summary'] = text_result.get('summary', '')
            
            elif category == 'video':
                from ..utils.file_utils import get_file_extension
                ext = get_file_extension(filepath)
                result['analysis']['video_note'] = {
                    'method': 'Video Analysis',
                    'suspicious': False,
                    'confidence': 0.0,
                    'details': {'note': f'Video format {ext} detected - frame-by-frame analysis not yet implemented'},
                }
            
            elif category == 'unknown':
                with open(filepath, 'rb') as f:
                    data = f.read()
                
                from ..utils.format_detector import extract_embedded_files
                embedded = extract_embedded_files(filepath)
                if embedded:
                    result['analysis']['embedded_signatures'] = {
                        'method': 'Embedded File Signatures',
                        'suspicious': True,
                        'confidence': 0.5,
                        'details': {'embeddings': embedded},
                    }
                    result['overall_suspicious'] = True
                    result['overall_confidence'] = 0.5
                
                result['analysis']['binary_entropy'] = {
                    'method': 'Binary Entropy',
                    'entropy': analyze_entropy(data),
                    'suspicious': analyze_entropy(data) > 7.5,
                    'confidence': max(0, (analyze_entropy(data) - 7.0)) if analyze_entropy(data) > 7.0 else 0.0,
                }
            
            self._run_universal_tools(filepath, result)
            
        except Exception as e:
            result['errors'].append(str(e))
        
        return result
    
    def _run_universal_tools(self, filepath: str, result: dict):
        try:
            if self.binwalk_detector.is_available:
                bw = self.binwalk_detector.analyze(filepath)
                if bw.get('suspicious', False) or bw.get('details', {}).get('signatures'):
                    result['analysis']['binwalk'] = bw
                    if bw.get('suspicious', False):
                        result['overall_suspicious'] = True
                        result['overall_confidence'] = max(result['overall_confidence'],
                                                           bw['confidence'])
        except Exception:
            pass
        
        try:
            if self.foremost_detector.is_available:
                fm = self.foremost_detector.analyze(filepath)
                if fm.get('suspicious', False):
                    result['analysis']['foremost'] = fm
                    result['overall_suspicious'] = True
                    result['overall_confidence'] = max(result['overall_confidence'],
                                                       fm['confidence'])
        except Exception:
            pass
        
        try:
            if self.strings_extractor.is_available:
                st = self.strings_extractor.analyze(filepath)
                if st.get('suspicious', False):
                    result['analysis']['strings'] = st
                    result['overall_suspicious'] = True
                    result['overall_confidence'] = max(result['overall_confidence'],
                                                       st['confidence'])
                    for s in st.get('details', {}).get('suspicious_strings', [])[:5]:
                        result['extracted_messages'].append({
                            'method': f'Strings [{s.get("keyword", "?")}]',
                            'data': s.get('string', ''),
                            'raw_size': 0,
                        })
        except Exception:
            pass
    
    def analyze_path(self, path: str, recursive: bool = True, 
                     progress_callback=None) -> List[Dict[str, Any]]:
        from ..utils.file_utils import collect_files
        
        files = collect_files(path, recursive=recursive)
        results = []
        total = len(files)
        
        for idx, filepath in enumerate(files):
            if progress_callback:
                progress_callback(idx, total, filepath)
            
            result = self.analyze_file(filepath)
            results.append(result)
        
        return results
    
    def get_statistics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        stats = {
            'total_files': len(results),
            'suspicious_files': 0,
            'clean_files': 0,
            'error_files': 0,
            'by_category': {},
            'by_suspicion_level': {
                'high': 0,
                'medium': 0,
                'low': 0,
                'none': 0,
            },
            'extracted_messages_count': 0,
            'avg_confidence': 0.0,
            'total_extracted_bytes': 0,
        }
        
        total_confidence = 0.0
        
        for result in results:
            if result.get('errors'):
                stats['error_files'] += 1
            
            if result.get('overall_suspicious', False):
                stats['suspicious_files'] += 1
            else:
                stats['clean_files'] += 1
            
            category = result.get('format_info', {}).get('category', 'unknown')
            stats['by_category'][category] = stats['by_category'].get(category, 0) + 1
            
            confidence = result.get('overall_confidence', 0)
            total_confidence += confidence
            
            if confidence > 0.7:
                stats['by_suspicion_level']['high'] += 1
            elif confidence > 0.4:
                stats['by_suspicion_level']['medium'] += 1
            elif confidence > 0.1:
                stats['by_suspicion_level']['low'] += 1
            else:
                stats['by_suspicion_level']['none'] += 1
            
            messages = result.get('extracted_messages', [])
            stats['extracted_messages_count'] += len(messages)
            
            for msg in messages:
                stats['total_extracted_bytes'] += msg.get('raw_size', 0)
        
        if len(results) > 0:
            stats['avg_confidence'] = total_confidence / len(results)
        
        return stats
