import numpy as np
from PIL import Image
from typing import Dict, Any, Optional
import struct


class StatisticalDetector:
    
    def analyze_image(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Statistical Analysis (Image)',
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
                channel = arr[:, :, ch_idx]
                
                spatial = self._spatial_correlation(channel)
                results['details'][f'{channels[ch_idx]}_spatial'] = spatial
                
                grad = self._gradient_analysis(channel)
                results['details'][f'{channels[ch_idx]}_gradient'] = grad
                
                noise = self._noise_analysis(channel)
                results['details'][f'{channels[ch_idx]}_noise'] = noise
            
            if arr.shape[2] >= 3:
                cross_corr = self._cross_channel_correlation(arr[:, :, :3])
                results['details']['cross_channel'] = cross_corr
            
            confidence = 0.0
            for key, val in results['details'].items():
                if isinstance(val, dict):
                    if val.get('is_unusual', False):
                        confidence += 0.15
            
            results['suspicious'] = confidence > 0.3
            results['confidence'] = min(confidence, 1.0)
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def analyze_audio(self, filepath: str, audio_data: Optional[np.ndarray] = None,
                     sample_rate: Optional[int] = None) -> Dict[str, Any]:
        results = {
            'method': 'Statistical Analysis (Audio)',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        
        try:
            if audio_data is None:
                try:
                    import soundfile as sf
                    audio_data, sample_rate = sf.read(filepath)
                except Exception:
                    import wave
                    with wave.open(filepath, 'rb') as wf:
                        sample_rate = wf.getframerate()
                        n_frames = wf.getnframes()
                        sampwidth = wf.getsampwidth()
                        raw = wf.readframes(n_frames)
                        if sampwidth == 2:
                            audio_data = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
                        elif sampwidth == 4:
                            audio_data = np.frombuffer(raw, dtype=np.int32).astype(np.float64) / 2147483648.0
                        else:
                            audio_data = np.frombuffer(raw, dtype=np.uint8).astype(np.float64) / 128.0 - 1.0
            
            if sample_rate is None:
                sample_rate = 44100
            
            if len(audio_data.shape) > 1:
                audio_data = audio_data[:, 0]
            
            audio_flat = audio_data.flatten()
            
            results['details']['sample_count'] = len(audio_flat)
            results['details']['sample_rate'] = sample_rate
            
            basic = self._basic_statistics(audio_flat)
            results['details']['basic_stats'] = basic
            
            lsb = self._lsb_analysis_audio(audio_flat)
            results['details']['lsb_analysis'] = lsb
            
            spectrum = self._spectral_analysis(audio_flat, sample_rate)
            results['details']['spectral'] = spectrum
            
            entropy = self._sample_entropy(audio_flat)
            results['details']['entropy'] = entropy
            
            confidence = 0.0
            if lsb.get('is_suspicious', False):
                confidence += 0.4
            if spectrum.get('has_anomalies', False):
                confidence += 0.3
            if entropy > 0.95:
                confidence += 0.3
            
            results['suspicious'] = confidence > 0.3
            results['confidence'] = min(confidence, 1.0)
            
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
    
    def _spatial_correlation(self, channel: np.ndarray) -> Dict[str, Any]:
        result = {}
        
        try:
            h, w = channel.shape
            channel_f = channel.astype(np.float64)
            
            h_corr = np.corrcoef(channel_f[:, :-1].flatten(), channel_f[:, 1:].flatten())[0, 1]
            v_corr = np.corrcoef(channel_f[:-1, :].flatten(), channel_f[1:, :].flatten())[0, 1]
            
            d_corr = np.corrcoef(channel_f[:-1, :-1].flatten(), channel_f[1:, 1:].flatten())[0, 1]
            
            result['horizontal'] = float(h_corr) if not np.isnan(h_corr) else 0.0
            result['vertical'] = float(v_corr) if not np.isnan(v_corr) else 0.0
            result['diagonal'] = float(d_corr) if not np.isnan(d_corr) else 0.0
            
            if abs(h_corr - v_corr) > 0.1:
                result['is_unusual'] = True
            elif h_corr < 0.9 and v_corr < 0.9:
                result['is_unusual'] = True
            else:
                result['is_unusual'] = False
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _gradient_analysis(self, channel: np.ndarray) -> Dict[str, Any]:
        result = {}
        
        try:
            channel_f = channel.astype(np.float64)
            
            gx = np.diff(channel_f, axis=1)
            gy = np.diff(channel_f, axis=0)
            
            result['grad_x_mean'] = float(np.mean(np.abs(gx)))
            result['grad_y_mean'] = float(np.mean(np.abs(gy)))
            result['grad_x_std'] = float(np.std(gx))
            result['grad_y_std'] = float(np.std(gy))
            
            min_h = min(gx.shape[0], gy.shape[0])
            min_w = min(gx.shape[1], gy.shape[1])
            grad_mag = np.sqrt(gx[:min_h, :min_w]**2 + gy[:min_h, :min_w]**2)
            result['gradient_magnitude_mean'] = float(np.mean(grad_mag))
            result['gradient_magnitude_std'] = float(np.std(grad_mag))
            
            if result['gradient_magnitude_std'] > 50:
                result['is_unusual'] = True
            else:
                result['is_unusual'] = False
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _noise_analysis(self, channel: np.ndarray) -> Dict[str, Any]:
        result = {}
        
        try:
            channel_f = channel.astype(np.float64)
            
            h_diff = channel_f[:, 1:] - channel_f[:, :-1]
            v_diff = channel_f[1:, :] - channel_f[:-1, :]
            
            result['h_noise_mean'] = float(np.mean(h_diff))
            result['h_noise_std'] = float(np.std(h_diff))
            result['v_noise_mean'] = float(np.mean(v_diff))
            result['v_noise_std'] = float(np.std(v_diff))
            
            noise_var = (np.var(h_diff) + np.var(v_diff)) / 2
            signal_var = np.var(channel_f)
            
            if signal_var > 0:
                snr = 10 * np.log10(signal_var / (noise_var + 1e-10))
                result['snr_db'] = float(snr)
            else:
                result['snr_db'] = 0.0
            
            result['is_unusual'] = result['snr_db'] < 20
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _cross_channel_correlation(self, channels: np.ndarray) -> Dict[str, Any]:
        result = {}
        
        try:
            names = ['R-G', 'R-B', 'G-B']
            pairs = [(0, 1), (0, 2), (1, 2)]
            
            for name, (i, j) in zip(names, pairs):
                corr = np.corrcoef(channels[:, :, i].flatten(), 
                                  channels[:, :, j].flatten())[0, 1]
                result[name] = float(corr) if not np.isnan(corr) else 0.0
            
            result['is_unusual'] = any(abs(v) < 0.3 for v in result.values() 
                                      if isinstance(v, float))
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _basic_statistics(self, audio: np.ndarray) -> Dict[str, Any]:
        return {
            'mean': float(np.mean(audio)),
            'std': float(np.std(audio)),
            'min': float(np.min(audio)),
            'max': float(np.max(audio)),
            'skewness': float(self._skewness(audio)),
            'kurtosis': float(self._kurtosis(audio)),
        }
    
    def _lsb_analysis_audio(self, audio: np.ndarray) -> Dict[str, Any]:
        result = {}
        
        try:
            if audio.dtype in (np.float32, np.float64):
                int_data = (audio * 32767).astype(np.int16)
            else:
                int_data = audio.astype(np.int16)
            
            lsb = int_data & 1
            
            ones = np.sum(lsb)
            zeros = len(lsb) - ones
            ratio = ones / len(lsb) if len(lsb) > 0 else 0
            
            result['lsb_ones'] = int(ones)
            result['lsb_zeros'] = int(zeros)
            result['lsb_ratio'] = float(ratio)
            result['is_suspicious'] = abs(ratio - 0.5) > 0.02
            
            lsb_changes = np.diff(lsb)
            result['lsb_transitions'] = int(np.sum(lsb_changes != 0))
            result['transition_ratio'] = float(np.sum(lsb_changes != 0) / len(lsb_changes))
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _spectral_analysis(self, audio: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        result = {}
        
        try:
            fft = np.fft.rfft(audio)
            magnitude = np.abs(fft)
            
            freqs = np.fft.rfftfreq(len(audio), 1.0 / sample_rate)
            
            nyquist = sample_rate / 2
            nyquist_idx = len(freqs) - 1
            
            total_energy = np.sum(magnitude ** 2)
            if total_energy > 0:
                high_freq_mask = freqs > nyquist * 0.8
                high_freq_energy = np.sum(magnitude[high_freq_mask] ** 2)
                result['high_freq_ratio'] = float(high_freq_energy / total_energy)
            else:
                result['high_freq_ratio'] = 0.0
            
            peaks = []
            for i in range(1, len(magnitude) - 1):
                if magnitude[i] > magnitude[i-1] and magnitude[i] > magnitude[i+1]:
                    if magnitude[i] > np.mean(magnitude) + 3 * np.std(magnitude):
                        peaks.append((float(freqs[i]), float(magnitude[i])))
            
            result['spectral_peaks'] = len(peaks)
            result['has_anomalies'] = len(peaks) > 10
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _sample_entropy(self, audio: np.ndarray) -> float:
        import math
        if len(audio) == 0:
            return 0.0
        
        quantized = ((audio - audio.min()) / (audio.max() - audio.min() + 1e-10) * 255).astype(np.uint8)
        
        freq = np.zeros(256)
        for val in quantized:
            freq[val] += 1
        
        total = len(quantized)
        entropy = 0.0
        for count in freq:
            if count > 0:
                p = count / total
                entropy -= p * math.log2(p)
        
        return entropy / 8.0
    
    def _skewness(self, data: np.ndarray) -> float:
        n = len(data)
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0.0
        return np.sum(((data - mean) / std) ** 3) / n
    
    def _kurtosis(self, data: np.ndarray) -> float:
        n = len(data)
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0.0
        return np.sum(((data - mean) / std) ** 4) / n - 3


class PaletteAnalyzer:
    
    def analyze(self, filepath: str) -> Dict[str, Any]:
        results = {
            'method': 'Palette Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
        }
        
        try:
            img = Image.open(filepath)
            
            if img.mode == 'P' and img.palette:
                palette = img.getpalette()
                if palette:
                    colors = []
                    for i in range(0, min(len(palette), 768), 3):
                        colors.append((palette[i], palette[i+1], palette[i+2]))
                    
                    results['details']['palette_size'] = len(colors)
                    
                    unique_colors = len(set(colors))
                    results['details']['unique_colors'] = unique_colors
                    
                    if unique_colors < len(colors):
                        duplicates = len(colors) - unique_colors
                        results['details']['duplicate_entries'] = duplicates
                        results['suspicious'] = True
                        results['confidence'] = min(duplicates / len(colors), 1.0)
                    
                    unused = []
                    if hasattr(img, 'getcolors'):
                        used = img.getcolors(maxcolors=256)
                        if used:
                            used_indices = {idx for _, idx in used}
                            unused = [i for i in range(len(colors)) if i not in used_indices]
                    
                    results['details']['unused_palette_entries'] = len(unused)
                    if len(unused) > 10:
                        results['suspicious'] = True
                        results['confidence'] = max(results['confidence'], 
                                                    min(len(unused) / len(colors), 1.0))
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
