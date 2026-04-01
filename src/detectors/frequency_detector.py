import numpy as np
from PIL import Image
from scipy import fftpack
from typing import Dict, Any, Optional
import struct


class FrequencyDetector:
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Frequency Domain Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
            'extracted_data': None,
        }
        
        try:
            img = Image.open(filepath)
            fmt = img.format
            
            if fmt in ('JPEG', 'JPG', 'MPO'):
                results.update(self._analyze_jpeg(filepath, img))
            else:
                results.update(self._analyze_general_dct(filepath, img))
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _analyze_jpeg(self, filepath: str, img: Image.Image) -> Dict[str, Any]:
        results = {
            'method': 'JPEG DCT Analysis',
            'details': {},
            'suspicious': False,
            'confidence': 0.0,
        }
        
        try:
            from PIL import ImageFile
            ImageFile.LOAD_TRUNCATED_IMAGES = True
            
            arr = np.array(img.convert('L'))
            
            h, w = arr.shape
            block_size = 8
            
            coeffs = []
            for i in range(0, h - block_size, block_size):
                for j in range(0, w - block_size, block_size):
                    block = arr[i:i + block_size, j:j + block_size].astype(np.float64) - 128
                    dct_block = fftpack.dct(fftpack.dct(block, axis=0, norm='ortho'), axis=1, norm='ortho')
                    coeffs.append(dct_block)
            
            if coeffs:
                all_coeffs = np.array(coeffs)
                
                for x in range(block_size):
                    for y in range(block_size):
                        if x == 0 and y == 0:
                            continue
                        
                        coef_vals = all_coeffs[:, x, y]
                        unique_vals = len(np.unique(coef_vals))
                        total_vals = len(coef_vals)
                        
                        if unique_vals < total_vals * 0.1:
                            results['details'][f'DCT({x},{y})_uniform'] = True
                
                zeros_ratio = np.sum(all_coeffs == 0) / all_coeffs.size
                results['details']['zeros_ratio'] = float(zeros_ratio)
                
                if zeros_ratio < 0.3:
                    results['suspicious'] = True
                    results['confidence'] += 0.3
                
                first_ac = all_coeffs[:, 0, 1]
                results['details']['ac_coeff_mean'] = float(np.mean(first_ac))
                results['details']['ac_coeff_std'] = float(np.std(first_ac))
                
                if np.std(first_ac) < 1.0:
                    results['suspicious'] = True
                    results['confidence'] += 0.2
            
            results['confidence'] = min(results['confidence'], 1.0)
            
        except Exception as e:
            results['details']['error'] = str(e)
        
        return results
    
    def _analyze_general_dct(self, filepath: str, img: Image.Image) -> Dict[str, Any]:
        results = {
            'method': 'DCT Domain Analysis',
            'details': {},
            'suspicious': False,
            'confidence': 0.0,
        }
        
        try:
            if img.mode == 'P':
                img = img.convert('RGB')
            
            if img.mode == 'L':
                channels = [np.array(img)]
                channel_names = ['Gray']
            elif img.mode == 'RGB':
                arr = np.array(img)
                channels = [arr[:, :, i] for i in range(3)]
                channel_names = ['Red', 'Green', 'Blue']
            elif img.mode == 'RGBA':
                arr = np.array(img)
                channels = [arr[:, :, i] for i in range(4)]
                channel_names = ['Red', 'Green', 'Blue', 'Alpha']
            else:
                img = img.convert('RGB')
                arr = np.array(img)
                channels = [arr[:, :, i] for i in range(3)]
                channel_names = ['Red', 'Green', 'Blue']
            
            for ch_idx, (channel, name) in enumerate(zip(channels, channel_names)):
                h, w = channel.shape
                block_size = 8
                
                high_freq_energy = 0.0
                low_freq_energy = 0.0
                n_blocks = 0
                
                for i in range(0, h - block_size, block_size):
                    for j in range(0, w - block_size, block_size):
                        block = channel[i:i + block_size, j:j + block_size].astype(np.float64) - 128
                        dct_block = fftpack.dct(fftpack.dct(block, axis=0, norm='ortho'), axis=1, norm='ortho')
                        
                        low_freq_energy += np.sum(dct_block[:4, :4] ** 2)
                        high_freq_energy += np.sum(dct_block[4:, 4:] ** 2)
                        n_blocks += 1
                
                if n_blocks > 0 and low_freq_energy > 0:
                    ratio = high_freq_energy / low_freq_energy
                    results['details'][f'{name}_hf_lf_ratio'] = float(ratio)
                    
                    if ratio > 0.5:
                        results['suspicious'] = True
                        results['confidence'] += 0.2
            
            results['confidence'] = min(results['confidence'], 1.0)
            
        except Exception as e:
            results['details']['error'] = str(e)
        
        return results


class WaveletDetector:
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Wavelet Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        
        try:
            import pywt
            
            img = Image.open(filepath).convert('L')
            arr = np.array(img, dtype=np.float64)
            
            coeffs = pywt.wavedec2(arr, 'haar', level=3)
            
            for level_idx, level_coeffs in enumerate(coeffs):
                if level_idx == 0:
                    continue
                
                for subband_idx, subband in enumerate(level_coeffs):
                    subband_name = ['LH', 'HL', 'HH'][subband_idx % 3]
                    label = f'L{level_idx}_{subband_name}'
                    
                    mean = np.mean(subband)
                    std = np.std(subband)
                    kurtosis = self._kurtosis(subband)
                    
                    results['details'][f'{label}_mean'] = float(mean)
                    results['details'][f'{label}_std'] = float(std)
                    results['details'][f'{label}_kurtosis'] = float(kurtosis)
                    
                    if abs(kurtosis) > 10:
                        results['suspicious'] = True
                        results['confidence'] += 0.15
            
            results['confidence'] = min(results['confidence'], 1.0)
            
        except ImportError:
            results['details']['note'] = 'PyWavelets not installed'
        except Exception as e:
            results['details']['error'] = str(e)
        
        return results
    
    def _kurtosis(self, data: np.ndarray) -> float:
        n = data.size
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0.0
        return np.sum(((data - mean) / std) ** 4) / n - 3


class FourierAnalyzer:
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Fourier Transform Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        
        try:
            img = Image.open(filepath).convert('L')
            arr = np.array(img, dtype=np.float64)
            
            f_transform = np.fft.fft2(arr)
            f_shift = np.fft.fftshift(f_transform)
            magnitude = np.log(np.abs(f_shift) + 1)
            
            h, w = magnitude.shape
            center_h, center_w = h // 2, w // 2
            
            low_freq = magnitude[center_h - h//8:center_h + h//8, center_w - w//8:center_w + w//8]
            mid_freq = magnitude[
                np.r_[0:center_h - h//4, center_h + h//4:h],
                np.ix_(np.r_[0:center_w - w//4, center_w + w//4:w])
            ] if True else np.array([])
            
            results['details']['magnitude_mean'] = float(np.mean(magnitude))
            results['details']['magnitude_std'] = float(np.std(magnitude))
            results['details']['low_freq_energy'] = float(np.sum(low_freq ** 2))
            
            peak_val = np.max(magnitude)
            results['details']['peak_magnitude'] = float(peak_val)
            
            threshold = np.mean(magnitude) + 3 * np.std(magnitude)
            anomalies = np.sum(magnitude > threshold)
            anomaly_ratio = anomalies / magnitude.size
            results['details']['anomaly_ratio'] = float(anomaly_ratio)
            
            if anomaly_ratio > 0.05:
                results['suspicious'] = True
                results['confidence'] = min(anomaly_ratio * 5, 1.0)
            
        except Exception as e:
            results['details']['error'] = str(e)
        
        return results
