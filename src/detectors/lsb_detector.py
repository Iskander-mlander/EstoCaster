import numpy as np
from PIL import Image
from typing import Optional, Tuple, Dict, Any
import struct


class LSBDetector:
    
    def __init__(self, bit_planes: int = 2):
        self.bit_planes = bit_planes
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'LSB Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
            'extracted_data': None,
        }
        
        try:
            img = Image.open(filepath)
            if img.mode not in ('RGB', 'RGBA', 'L', 'P'):
                img = img.convert('RGB')
            
            if img.mode == 'P':
                img = img.convert('RGB')
            
            arr = np.array(img)
            
            if len(arr.shape) == 2:
                arr = arr.reshape(arr.shape[0], arr.shape[1], 1)
            
            channels = ['Red', 'Green', 'Blue', 'Alpha'] if arr.shape[2] == 4 else ['Red', 'Green', 'Blue'] if arr.shape[2] == 3 else ['Gray']
            
            lsb_stats = {}
            extracted_bits = []
            
            for ch_idx in range(arr.shape[2]):
                channel = arr[:, :, ch_idx]
                
                for bit in range(self.bit_planes):
                    bit_plane = (channel >> bit) & 1
                    
                    ones = np.sum(bit_plane)
                    zeros = bit_plane.size - ones
                    ratio = ones / bit_plane.size if bit_plane.size > 0 else 0
                    
                    adj_diff = self._adjacent_pixel_correlation(bit_plane)
                    
                    lsb_stats[f'{channels[ch_idx]}_bit{bit}'] = {
                        'ones': int(ones),
                        'zeros': int(zeros),
                        'ratio': float(ratio),
                        'adjacent_correlation': float(adj_diff),
                    }
                    
                    if bit == 0:
                        extracted_bits.extend(bit_plane.flatten().tolist())
            
            chi_score = self._chi_square_test(arr)
            lsb_stats['chi_square'] = chi_score
            
            rs_score = self._rs_analysis(arr)
            lsb_stats['rs_analysis'] = rs_score
            
            suspicious_score = 0.0
            if chi_score > 0.5:
                suspicious_score += 0.3
            if rs_score > 0.15:
                suspicious_score += 0.3
            
            for key, stats in lsb_stats.items():
                if isinstance(stats, dict):
                    if abs(stats['ratio'] - 0.5) > 0.05:
                        suspicious_score += 0.1
            
            suspicious_score = min(suspicious_score, 1.0)
            
            results['suspicious'] = suspicious_score > 0.3
            results['confidence'] = suspicious_score
            results['details'] = lsb_stats
            
            extracted_bytes = self._bits_to_bytes(extracted_bits[:100000])
            results['extracted_data'] = extracted_bytes
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _adjacent_pixel_correlation(self, bit_plane: np.ndarray) -> float:
        h_corr = np.mean(bit_plane[:, :-1] == bit_plane[:, 1:])
        v_corr = np.mean(bit_plane[:-1, :] == bit_plane[1:, :])
        return (h_corr + v_corr) / 2
    
    def _chi_square_test(self, arr: np.ndarray) -> float:
        results = []
        
        for ch in range(arr.shape[2]):
            channel = arr[:, :, ch].flatten()
            
            pairs = {}
            for i in range(0, 256, 2):
                pairs[i] = 0
                pairs[i + 1] = 0
            
            for val in channel:
                pairs[val] = pairs.get(val, 0) + 1
            
            chi2 = 0.0
            n_pairs = 0
            for i in range(0, 256, 2):
                expected = (pairs.get(i, 0) + pairs.get(i + 1, 0)) / 2
                if expected > 0:
                    chi2 += ((pairs.get(i, 0) - expected) ** 2) / expected
                    chi2 += ((pairs.get(i + 1, 0) - expected) ** 2) / expected
                    n_pairs += 1
            
            from scipy.stats import chi2 as chi2_dist
            if n_pairs > 0:
                p_value = 1 - chi2_dist.cdf(chi2, df=n_pairs)
                results.append(p_value)
        
        return float(np.mean(results)) if results else 0.0
    
    def _rs_analysis(self, arr: np.ndarray) -> float:
        results = []
        
        for ch in range(min(arr.shape[2], 3)):
            channel = arr[:, :, ch]
            h, w = channel.shape
            
            block_h, block_w = 8, 8
            n_blocks = 0
            rm_count = 0
            sm_count = 0
            
            for i in range(0, h - block_h, block_h):
                for j in range(0, w - block_w, block_w):
                    block = channel[i:i + block_h, j:j + block_w].astype(np.float64)
                    
                    mask = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
                    
                    diff = np.abs(block[:, 1:] - block[:, :-1]).sum()
                    diff_flip = np.abs(((block[:, 1:] + 1) % 256) - ((block[:, :-1] + 1) % 256)).sum()
                    
                    if diff_flip > diff:
                        rm_count += 1
                    elif diff_flip < diff:
                        sm_count += 1
                    
                    n_blocks += 1
            
            if n_blocks > 0:
                rm_ratio = rm_count / n_blocks
                sm_ratio = sm_count / n_blocks
                results.append(abs(rm_ratio - sm_ratio))
        
        return float(np.mean(results)) if results else 0.0
    
    def _bits_to_bytes(self, bits: list) -> bytes:
        result = bytearray()
        for i in range(0, len(bits) - 7, 8):
            byte = 0
            for j in range(8):
                byte = (byte << 1) | bits[i + j]
            result.append(byte)
        return bytes(result)


class LSBExtractor:
    
    @staticmethod
    def extract(filepath: str, channel: int = 0, bit: int = 0, 
                max_bytes: int = 1048576, delimiter: bytes = b'\x00\x00\x00\x00') -> Optional[bytes]:
        try:
            img = Image.open(filepath)
            if img.mode == 'P':
                img = img.convert('RGB')
            elif img.mode == 'L':
                pass
            else:
                img = img.convert('RGB')
            
            arr = np.array(img)
            
            if len(arr.shape) == 2:
                arr = arr.reshape(arr.shape[0], arr.shape[1], 1)
            
            if channel >= arr.shape[2]:
                channel = 0
            
            channel_data = arr[:, :, channel]
            bits = []
            
            for row in channel_data:
                for pixel in row:
                    bits.append((pixel >> bit) & 1)
            
            data = bytearray()
            for i in range(0, len(bits) - 7, 8):
                byte = 0
                for j in range(8):
                    byte = (byte << 1) | bits[i + j]
                data.append(byte)
                
                if len(data) >= max_bytes:
                    break
            
            result = bytes(data)
            
            if delimiter in result:
                result = result[:result.index(delimiter)]
            
            return result
            
        except Exception:
            return None
    
    @staticmethod
    def extract_bits(filepath: str, bit_plane: int = 0) -> np.ndarray:
        try:
            img = Image.open(filepath)
            if img.mode == 'P':
                img = img.convert('RGB')
            arr = np.array(img)
            
            if len(arr.shape) == 2:
                return (arr >> bit_plane) & 1
            
            channels = []
            for ch in range(arr.shape[2]):
                channels.append((arr[:, :, ch] >> bit_plane) & 1)
            
            return np.stack(channels, axis=2)
        except Exception:
            return np.array([])
