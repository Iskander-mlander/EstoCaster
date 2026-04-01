from typing import Dict, Any, Optional
from pathlib import Path


class TextAnalyzer:
    
    def __init__(self):
        from ..extractors.message_extractor import MetadataExtractor
        from ..utils.crypto_utils import (
            try_decode_raw, detect_encoding, analyze_entropy,
            find_text_patterns, try_common_xor_keys
        )
        
        self.metadata_extractor = MetadataExtractor()
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'file': filepath,
            'category': 'text',
            'analyses': {},
            'extracted_messages': [],
            'suspicious': False,
            'confidence': 0.0,
            'summary': '',
        }
        
        try:
            with open(filepath, 'rb') as f:
                raw_data = f.read()
            
            from ..utils.crypto_utils import analyze_entropy
            entropy = analyze_entropy(raw_data)
            results['analyses']['entropy'] = {
                'entropy': entropy,
                'suspicious': entropy > 7.0,
                'confidence': max(0, (entropy - 6.0) / 2.0) if entropy > 6.0 else 0.0,
            }
            
            text_result = self.metadata_extractor.extract_text_anomalies(filepath)
            results['analyses']['text_anomalies'] = text_result
            
            if text_result.get('has_zero_width', False):
                results['extracted_messages'].append({
                    'method': 'Zero-Width Characters',
                    'data': f"Found {text_result['zero_width_characters']} zero-width characters",
                    'raw_size': 0,
                })
                
                zw_chars = ['\u200b', '\u200c', '\u200d', '\ufeff']
                try:
                    with open(filepath, 'r', errors='ignore') as f:
                        content = f.read()
                    
                    bits = []
                    for c in content:
                        if c in zw_chars:
                            bits.append(str(zw_chars.index(c) % 2))
                    
                    if bits:
                        bit_str = ''.join(bits)
                        decoded = bytearray()
                        for i in range(0, len(bit_str) - 7, 8):
                            byte = int(bit_str[i:i+8], 2)
                            decoded.append(byte)
                        
                        text = decoded.decode('utf-8', errors='ignore')
                        if text and any(32 <= ord(c) < 127 for c in text[:20]):
                            results['extracted_messages'].append({
                                'method': 'Zero-Width Steganography',
                                'data': text[:1000],
                                'raw_size': len(decoded),
                            })
                except Exception:
                    pass
            
            if text_result.get('has_homoglyphs', False):
                results['extracted_messages'].append({
                    'method': 'Homoglyph Detection',
                    'data': f"Found {text_result['potential_homoglyphs']} potential homoglyphs",
                    'raw_size': 0,
                })
            
            patterns = find_text_patterns(raw_data)
            if patterns:
                results['analyses']['patterns'] = patterns
            
            decodings = try_decode_raw(raw_data)
            if decodings:
                results['analyses']['encodings'] = {
                    k: str(v)[:200] if not isinstance(v, bytes) else v.hex()[:200]
                    for k, v in decodings.items()
                }
            
            try:
                xor_results = try_common_xor_keys(raw_data[:4096])
                if xor_results:
                    results['analyses']['xor_candidates'] = {
                        k: v.decode('ascii', errors='replace')[:200] 
                        for k, v in xor_results.items()
                    }
                    for key, data in xor_results.items():
                        if isinstance(data, bytes) and len(data) > 4:
                            results['extracted_messages'].append({
                                'method': f'XOR with key "{key}"',
                                'data': data.decode('ascii', errors='replace')[:500],
                                'raw_size': len(data),
                            })
            except Exception:
                pass
            
            from ..utils.format_detector import extract_embedded_files
            embedded = extract_embedded_files(filepath)
            if embedded:
                results['analyses']['embedded_signatures'] = embedded
            
            confidence = 0.0
            if entropy > 7.0:
                confidence += 0.3
            if text_result.get('has_zero_width', False):
                confidence += 0.4
            if text_result.get('has_homoglyphs', False):
                confidence += 0.3
            if text_result.get('suspicious_patterns', 0) > 0:
                confidence += 0.2
            
            results['confidence'] = min(confidence, 1.0)
            results['suspicious'] = confidence > 0.3
            
            results['summary'] = self._generate_summary(results)
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _generate_summary(self, results: Dict[str, Any]) -> str:
        parts = []
        
        if results['suspicious']:
            parts.append(f"SUSPICIOUS (confidence: {results['confidence']:.1%})")
        else:
            parts.append(f"CLEAN (confidence: {1-results['confidence']:.1%})")
        
        if results['extracted_messages']:
            parts.append(f"Found {len(results['extracted_messages'])} potential hidden data")
        
        return ' | '.join(parts)
