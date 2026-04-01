import numpy as np
from PIL import Image
from typing import Dict, Any, Optional
import struct


class ChiSquareDetector:
    
    def analyze_image(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Chi-Square Analysis (Image)',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        
        try:
            img = Image.open(filepath)
            if img.mode == 'P':
                img = img.convert('RGB')
            elif img.mode not in ('RGB', 'RGBA', 'L'):
                img = img.convert('RGB')
            
            arr = np.array(img)
            
            if len(arr.shape) == 2:
                arr = arr.reshape(arr.shape[0], arr.shape[1], 1)
            
            channels = self._get_channel_names(arr.shape[2])
            
            for ch_idx in range(arr.shape[2]):
                channel = arr[:, :, ch_idx].flatten()
                
                cs_result = self._chi_square_pair_test(channel)
                results['details'][f'{channels[ch_idx]}_chi_square'] = cs_result
                
                hist_result = self._histogram_analysis(channel)
                results['details'][f'{channels[ch_idx]}_histogram'] = hist_result
                
                byte_result = self._byte_frequency_test(channel)
                results['details'][f'{channels[ch_idx]}_byte_freq'] = byte_result
            
            overall_p = 0.0
            count = 0
            for key, val in results['details'].items():
                if isinstance(val, dict) and 'p_value' in val:
                    overall_p += val['p_value']
                    count += 1
            
            if count > 0:
                avg_p = overall_p / count
                results['details']['average_p_value'] = float(avg_p)
                
                if avg_p > 0.9:
                    results['suspicious'] = True
                    results['confidence'] = min(avg_p, 1.0)
                elif avg_p > 0.5:
                    results['suspicious'] = True
                    results['confidence'] = avg_p * 0.5
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def analyze_audio(self, filepath: str, audio_data: Optional[np.ndarray] = None) -> Dict[str, Any]:
        results = {
            'method': 'Chi-Square Analysis (Audio)',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        
        try:
            if audio_data is None:
                import soundfile as sf
                audio_data, rate = sf.read(filepath)
            
            if len(audio_data.shape) > 1:
                audio_data = audio_data[:, 0]
            
            if audio_data.dtype in (np.float32, np.float64):
                int_data = (audio_data * 32767).astype(np.int16)
            else:
                int_data = audio_data.astype(np.int16)
            
            channel = int_data.flatten()
            
            cs_result = self._chi_square_pair_test(channel)
            results['details']['chi_square'] = cs_result
            
            lsb_channel = channel & 1
            lsb_result = self._chi_square_pair_test(lsb_channel)
            results['details']['lsb_chi_square'] = lsb_result
            
            results['details']['byte_freq'] = self._byte_frequency_test(channel)
            
            avg_p = cs_result.get('p_value', 0)
            if avg_p > 0.9:
                results['suspicious'] = True
                results['confidence'] = min(avg_p, 1.0)
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _get_channel_names(self, n_channels: int) -> list:
        if n_channels == 1:
            return ['Gray']
        elif n_channels == 3:
            return ['Red', 'Green', 'Blue']
        elif n_channels == 4:
            return ['Red', 'Green', 'Blue', 'Alpha']
        return [f'Channel{i}' for i in range(n_channels)]
    
    def _chi_square_pair_test(self, data: np.ndarray) -> Dict[str, Any]:
        result = {}
        
        try:
            if data.dtype in (np.float32, np.float64):
                data = ((data - data.min()) / (data.max() - data.min() + 1e-10) * 255).astype(np.uint8)
            
            freq = np.zeros(256, dtype=np.int64)
            for val in data:
                freq[val] += 1
            
            chi2 = 0.0
            df = 0
            
            for i in range(0, 256, 2):
                pair_sum = freq[i] + freq[i + 1]
                if pair_sum > 0:
                    expected = pair_sum / 2.0
                    if expected > 0:
                        chi2 += ((freq[i] - expected) ** 2) / expected
                        chi2 += ((freq[i + 1] - expected) ** 2) / expected
                        df += 1
            
            from scipy.stats import chi2 as chi2_dist
            if df > 0:
                p_value = 1 - chi2_dist.cdf(chi2, df)
            else:
                p_value = 0.0
            
            result['chi2_statistic'] = float(chi2)
            result['p_value'] = float(p_value)
            result['degrees_of_freedom'] = df
            result['suspicious'] = p_value > 0.9
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _histogram_analysis(self, data: np.ndarray) -> Dict[str, Any]:
        result = {}
        
        try:
            if data.dtype in (np.float32, np.float64):
                data = ((data - data.min()) / (data.max() - data.min() + 1e-10) * 255).astype(np.uint8)
            
            hist, _ = np.histogram(data, bins=256, range=(0, 255))
            
            hist = hist.astype(np.float64)
            total = np.sum(hist)
            if total > 0:
                hist = hist / total
            
            mean_freq = np.mean(hist[hist > 0]) if np.any(hist > 0) else 0
            std_freq = np.std(hist[hist > 0]) if np.any(hist > 0) else 0
            
            smoothness = 0.0
            for i in range(1, 256):
                smoothness += abs(hist[i] - hist[i-1])
            smoothness /= 255
            
            result['mean_frequency'] = float(mean_freq)
            result['std_frequency'] = float(std_freq)
            result['smoothness'] = float(smoothness)
            result['peaks'] = int(np.sum(hist > mean_freq + 2 * std_freq))
            result['dips'] = int(np.sum(hist < mean_freq - 2 * std_freq))
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _byte_frequency_test(self, data: np.ndarray) -> Dict[str, Any]:
        result = {}
        
        try:
            if data.dtype in (np.float32, np.float64):
                data = ((data - data.min()) / (data.max() - data.min() + 1e-10) * 255).astype(np.uint8)
            
            freq = np.zeros(256, dtype=np.int64)
            for val in data:
                freq[val] += 1
            
            total = np.sum(freq)
            if total == 0:
                return result
            
            prob = freq / total
            expected_prob = 1.0 / 256
            
            entropy = -np.sum(prob[prob > 0] * np.log2(prob[prob > 0]))
            max_entropy = 8.0
            
            chi2 = np.sum(((freq - total * expected_prob) ** 2) / (total * expected_prob + 1e-10))
            
            result['entropy'] = float(entropy)
            result['max_entropy'] = max_entropy
            result['entropy_ratio'] = float(entropy / max_entropy)
            result['chi2_uniformity'] = float(chi2)
            result['is_uniform'] = entropy > 7.9
            
        except Exception as e:
            result['error'] = str(e)
        
        return result


class EntropyAnalyzer:
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Entropy Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        
        try:
            with open(filepath, 'rb') as f:
                data = f.read()
            
            entropy = self._calculate_entropy(data)
            results['details']['overall_entropy'] = entropy
            
            block_size = 1024
            block_entropies = []
            
            for i in range(0, len(data), block_size):
                block = data[i:i + block_size]
                if len(block) >= 64:
                    block_entropies.append(self._calculate_entropy(block))
            
            if block_entropies:
                results['details']['block_entropy_mean'] = float(np.mean(block_entropies))
                results['details']['block_entropy_std'] = float(np.std(block_entropies))
                results['details']['block_entropy_max'] = float(np.max(block_entropies))
                results['details']['block_entropy_min'] = float(np.min(block_entropies))
                
                high_entropy_blocks = sum(1 for e in block_entropies if e > 7.5)
                results['details']['high_entropy_block_ratio'] = high_entropy_blocks / len(block_entropies)
                
                if entropy > 7.8:
                    results['suspicious'] = True
                    results['confidence'] = (entropy - 7.0) / 1.0
                
                if results['details'].get('high_entropy_block_ratio', 0) > 0.5:
                    results['suspicious'] = True
                    results['confidence'] = max(results['confidence'], 0.5)
            
            results['confidence'] = max(0.0, min(results['confidence'], 1.0))
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _calculate_entropy(self, data: bytes) -> float:
        import math
        if not data:
            return 0.0
        
        freq = [0] * 256
        for byte in data:
            freq[byte] += 1
        
        length = len(data)
        entropy = 0.0
        
        for count in freq:
            if count > 0:
                p = count / length
                entropy -= p * math.log2(p)
        
        return entropy
