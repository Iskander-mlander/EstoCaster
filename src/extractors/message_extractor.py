import numpy as np
from typing import Dict, Any, Optional


class AudioLSBExtractor:
    
    @staticmethod
    def extract(filepath: str, bit: int = 0, max_bytes: int = 1048576,
                delimiter: bytes = b'\x00\x00\x00\x00') -> Optional[bytes]:
        try:
            data, sample_rate = AudioLSBExtractor._load_audio(filepath)
            
            if data is None:
                return None
            
            if len(data.shape) > 1:
                data = data[:, 0]
            
            if data.dtype in (np.float32, np.float64):
                int_data = (data * 32767).astype(np.int16)
            else:
                int_data = data.astype(np.int16)
            
            bits = []
            for sample in int_data.flatten():
                bits.append((sample >> bit) & 1)
            
            result = bytearray()
            for i in range(0, len(bits) - 7, 8):
                byte = 0
                for j in range(8):
                    byte = (byte << 1) | bits[i + j]
                result.append(byte)
                
                if len(result) >= max_bytes:
                    break
            
            result_bytes = bytes(result)
            
            if delimiter in result_bytes:
                result_bytes = result_bytes[:result_bytes.index(delimiter)]
            
            return result_bytes
            
        except Exception:
            return None
    
    @staticmethod
    def _load_audio(filepath: str):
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


class AudioFrequencyExtractor:
    
    @staticmethod
    def extract(filepath: str, max_bytes: int = 1048576) -> Optional[bytes]:
        try:
            import soundfile as sf
            data, rate = sf.read(filepath, dtype='float64')
            
            if len(data.shape) > 1:
                data = data[:, 0]
            
            fft = np.fft.fft(data)
            
            phase = np.angle(fft)
            
            bits = []
            for p in phase:
                quantized = int((p + np.pi) / (2 * np.pi) * 256) % 256
                bits.append(quantized & 1)
            
            result = bytearray()
            for i in range(0, len(bits) - 7, 8):
                byte = 0
                for j in range(8):
                    byte = (byte << 1) | bits[i + j]
                result.append(byte)
                
                if len(result) >= max_bytes:
                    break
            
            return bytes(result)
            
        except Exception:
            return None


class MetadataExtractor:
    
    @staticmethod
    def extract_image_metadata(filepath: str) -> Dict[str, Any]:
        from PIL import Image
        from PIL.ExifTags import TAGS, GPSTAGS
        
        results = {}
        
        try:
            img = Image.open(filepath)
            
            results['format'] = img.format
            results['mode'] = img.mode
            results['size'] = img.size
            
            if hasattr(img, 'info'):
                for key, value in img.info.items():
                    if key == 'exif':
                        continue
                    if isinstance(value, (str, int, float, bytes)):
                        if isinstance(value, bytes) and len(value) > 200:
                            results[f'info_{key}'] = value[:200].hex()
                        else:
                            results[f'info_{key}'] = str(value)[:200]
            
            exif_data = img.getexif() if hasattr(img, 'getexif') else {}
            if exif_data:
                exif_dict = {}
                for tag_id, value in exif_data.items():
                    tag = TAGS.get(tag_id, tag_id)
                    if isinstance(value, bytes):
                        if len(value) > 100:
                            exif_dict[str(tag)] = f"<{len(value)} bytes>"
                        else:
                            exif_dict[str(tag)] = value.hex()
                    else:
                        exif_dict[str(tag)] = str(value)[:200]
                results['exif'] = exif_dict
            
            if img.mode == 'P' and img.palette:
                results['has_palette'] = True
                palette = img.getpalette()
                if palette:
                    results['palette_entries'] = len(palette) // 3
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    @staticmethod
    def extract_audio_metadata(filepath: str) -> Dict[str, Any]:
        results = {}
        
        try:
            from mutagen import File as MutagenFile
            from mutagen.id3 import ID3NoHeaderError
            
            try:
                audio = MutagenFile(filepath)
                if audio:
                    if hasattr(audio, 'info'):
                        info = audio.info
                        results['duration'] = float(getattr(info, 'length', 0))
                        results['bitrate'] = int(getattr(info, 'bitrate', 0))
                        results['sample_rate'] = int(getattr(info, 'sample_rate', 0))
                        results['channels'] = int(getattr(info, 'channels', 0))
                        results['format'] = type(info).__name__
                    
                    if hasattr(audio, 'tags') and audio.tags:
                        tags = {}
                        for key, value in audio.tags.items():
                            if isinstance(value, list):
                                tags[key] = [str(v)[:200] for v in value]
                            else:
                                tags[key] = str(value)[:200]
                        results['tags'] = tags
            except Exception:
                pass
            
            import wave
            try:
                with wave.open(filepath, 'rb') as wf:
                    results['wave_channels'] = wf.getnchannels()
                    results['wave_sample_width'] = wf.getsampwidth()
                    results['wave_frame_rate'] = wf.getframerate()
                    results['wave_n_frames'] = wf.getnframes()
                    results['wave_duration'] = wf.getnframes() / wf.getframerate()
            except Exception:
                pass
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    @staticmethod
    def extract_text_anomalies(filepath: str) -> Dict[str, Any]:
        results = {}
        
        try:
            with open(filepath, 'r', errors='ignore') as f:
                content = f.read()
            
            lines = content.split('\n')
            
            whitespace_lines = sum(1 for line in lines if line.strip() == '' and line != '')
            results['whitespace_only_lines'] = whitespace_lines
            
            trailing_spaces = sum(1 for line in lines if line.rstrip() != line)
            results['lines_with_trailing_spaces'] = trailing_spaces
            
            tab_lines = sum(1 for line in lines if '\t' in line)
            results['lines_with_tabs'] = tab_lines
            
            zero_width = [
                '\u200b', '\u200c', '\u200d', '\ufeff',
                '\u2060', '\u2061', '\u2062', '\u2063', '\u2064',
                '\u00ad', '\u180e', '\u2000', '\u2001', '\u2002',
                '\u2003', '\u2004', '\u2005', '\u2006', '\u2007',
                '\u2008', '\u2009', '\u200a', '\u2028', '\u2029',
            ]
            
            zw_count = sum(content.count(c) for c in zero_width)
            results['zero_width_characters'] = zw_count
            results['has_zero_width'] = zw_count > 0
            
            homoglyphs = {
                'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p', 'с': 'c',
                'у': 'y', 'х': 'x', 'А': 'A', 'В': 'B', 'Е': 'E',
                'К': 'K', 'М': 'M', 'Н': 'H', 'О': 'O', 'Р': 'P',
                'С': 'C', 'Т': 'T', 'У': 'Y', 'Х': 'X',
            }
            
            homoglyph_count = 0
            for cyrillic, latin in homoglyphs.items():
                homoglyph_count += content.count(cyrillic)
            
            results['potential_homoglyphs'] = homoglyph_count
            results['has_homoglyphs'] = homoglyph_count > 0
            
            steg_patterns = 0
            binary_chars = sum(1 for c in content if c in '01')
            if binary_chars > 100 and binary_chars / len(content) > 0.5:
                steg_patterns += 1
            
            hex_chars = sum(1 for c in content if c in '0123456789abcdefABCDEF')
            if hex_chars > 100 and hex_chars / len(content) > 0.5:
                steg_patterns += 1
            
            results['suspicious_patterns'] = steg_patterns
            
            from ..utils.crypto_utils import find_text_patterns
            patterns = find_text_patterns(content.encode('utf-8', errors='ignore'))
            results['detected_patterns'] = patterns
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
