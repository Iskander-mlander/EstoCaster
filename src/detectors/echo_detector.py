import numpy as np
from typing import Dict, Any, Optional
import struct


class EchoDetector:
    
    def analyze(self, filepath: str, audio_data: Optional[np.ndarray] = None,
                sample_rate: Optional[int] = None) -> Dict[str, Any]:
        results = {
            'method': 'Echo Hiding Analysis',
            'suspicious': False,
            'confidence': 0.0,
            'details': {},
            'extracted_data': None,
        }
        
        try:
            if audio_data is None or sample_rate is None:
                audio_data, sample_rate = self._load_audio(filepath)
            
            if audio_data is None:
                results['error'] = 'Could not load audio'
                return results
            
            if len(audio_data.shape) > 1:
                audio_data = audio_data[:, 0]
            
            if audio_data.dtype != np.float64:
                audio_data = audio_data.astype(np.float64)
                max_val = np.max(np.abs(audio_data))
                if max_val > 0:
                    audio_data = audio_data / max_val
            
            cepstrum_result = self._cepstrum_analysis(audio_data, sample_rate)
            results['details']['cepstrum'] = cepstrum_result
            
            autocorr_result = self._autocorrelation_analysis(audio_data, sample_rate)
            results['details']['autocorrelation'] = autocorr_result
            
            echo_params = self._detect_echo_parameters(audio_data, sample_rate)
            results['details']['echo_parameters'] = echo_params
            
            confidence = 0.0
            if echo_params.get('has_periodic_echo', False):
                confidence += 0.4
            if cepstrum_result.get('has_echo', False):
                confidence += 0.3
            if autocorr_result.get('has_periodic_pattern', False):
                confidence += 0.3
            
            results['suspicious'] = confidence > 0.3
            results['confidence'] = min(confidence, 1.0)
            
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _load_audio(self, filepath: str):
        try:
            import soundfile as sf
            data, rate = sf.read(filepath, dtype='float64')
            return data, rate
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
                    data = self._read_24bit_audio(raw, n_frames, n_channels)
                elif sampwidth == 4:
                    data = np.frombuffer(raw, dtype=np.int32).astype(np.float64) / 2147483648.0
                else:
                    return None, None
                
                if n_channels > 1:
                    data = data.reshape(-1, n_channels)
                
                return data, rate
        except Exception:
            return None, None
    
    def _read_24bit_audio(self, raw: bytes, n_frames: int, n_channels: int) -> np.ndarray:
        n_samples = n_frames * n_channels
        data = np.zeros(n_samples, dtype=np.float64)
        
        for i in range(n_samples):
            offset = i * 3
            b = raw[offset:offset + 3]
            val = int.from_bytes(b, byteorder='little', signed=True)
            data[i] = val / 8388608.0
        
        return data
    
    def _cepstrum_analysis(self, signal: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        result = {'has_echo': False, 'details': {}}
        
        try:
            segment = signal[:min(len(signal), sample_rate)]
            
            fft = np.fft.fft(segment * np.hanning(len(segment)))
            log_spectrum = np.log(np.abs(fft) + 1e-10)
            cepstrum = np.fft.ifft(log_spectrum).real
            
            min_delay = int(sample_rate * 0.001)
            max_delay = int(sample_rate * 0.05)
            
            if max_delay < len(cepstrum):
                cepstrum_search = cepstrum[min_delay:max_delay]
                
                peak_idx = np.argmax(np.abs(cepstrum_search)) + min_delay
                peak_val = np.abs(cepstrum_search.max())
                
                mean_val = np.mean(np.abs(cepstrum))
                std_val = np.std(np.abs(cepstrum))
                
                result['details']['peak_position'] = int(peak_idx)
                result['details']['peak_delay_ms'] = float(peak_idx / sample_rate * 1000)
                result['details']['peak_value'] = float(peak_val)
                result['details']['mean_value'] = float(mean_val)
                result['details']['snr'] = float(peak_val / (mean_val + 1e-10))
                
                if peak_val > mean_val + 3 * std_val:
                    result['has_echo'] = True
            
        except Exception as e:
            result['details']['error'] = str(e)
        
        return result
    
    def _autocorrelation_analysis(self, signal: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        result = {'has_periodic_pattern': False, 'details': {}}
        
        try:
            segment = signal[:min(len(signal), sample_rate)]
            
            autocorr = np.correlate(segment, segment, mode='full')
            autocorr = autocorr[len(autocorr) // 2:]
            autocorr = autocorr / (autocorr[0] + 1e-10)
            
            min_lag = int(sample_rate * 0.001)
            max_lag = int(sample_rate * 0.05)
            
            if max_lag < len(autocorr):
                search_region = autocorr[min_lag:max_lag]
                
                peaks = []
                for i in range(1, len(search_region) - 1):
                    if search_region[i] > search_region[i-1] and search_region[i] > search_region[i+1]:
                        if search_region[i] > 0.1:
                            peaks.append((i + min_lag, float(search_region[i])))
                
                result['details']['peaks'] = peaks[:10]
                result['details']['n_peaks'] = len(peaks)
                
                if len(peaks) >= 2:
                    peak_intervals = [peaks[i+1][0] - peaks[i][0] for i in range(len(peaks)-1)]
                    if peak_intervals:
                        interval_std = np.std(peak_intervals)
                        interval_mean = np.mean(peak_intervals)
                        if interval_std / (interval_mean + 1e-10) < 0.1:
                            result['has_periodic_pattern'] = True
                            result['details']['periodic_interval'] = float(interval_mean)
            
        except Exception as e:
            result['details']['error'] = str(e)
        
        return result
    
    def _detect_echo_parameters(self, signal: np.ndarray, sample_rate: int) -> Dict[str, Any]:
        result = {'has_periodic_echo': False, 'details': {}}
        
        try:
            segment = signal[:min(len(signal), sample_rate * 2)]
            
            hop_size = int(sample_rate * 0.02)
            n_segments = len(segment) // hop_size
            
            delay_candidates = []
            
            for seg_idx in range(0, n_segments - 1):
                start = seg_idx * hop_size
                end = start + hop_size * 2
                if end > len(segment):
                    break
                
                seg = segment[start:end]
                
                fft = np.fft.fft(seg * np.hanning(len(seg)))
                log_spec = np.log(np.abs(fft) + 1e-10)
                cepstrum = np.fft.ifft(log_spec).real
                
                min_d = int(sample_rate * 0.001)
                max_d = min(int(sample_rate * 0.03), len(cepstrum) // 2)
                
                if max_d > min_d:
                    search = cepstrum[min_d:max_d]
                    peak_idx = np.argmax(np.abs(search))
                    peak_val = np.abs(search[peak_idx])
                    
                    if peak_val > np.mean(np.abs(cepstrum)) + 2 * np.std(np.abs(cepstrum)):
                        delay_candidates.append(peak_idx + min_d)
            
            if len(delay_candidates) > 3:
                from collections import Counter
                counts = Counter(delay_candidates)
                most_common = counts.most_common(5)
                
                result['details']['delay_candidates'] = most_common
                
                if most_common[0][1] > len(delay_candidates) * 0.3:
                    result['has_periodic_echo'] = True
                    result['details']['primary_delay'] = most_common[0][0]
                    result['details']['delay_ms'] = float(most_common[0][0] / sample_rate * 1000)
            
        except Exception as e:
            result['details']['error'] = str(e)
        
        return result


class EchoExtractor:
    
    @staticmethod
    def extract(filepath: str, delay_samples: int = 0, 
                sample_rate: int = 44100) -> Optional[bytes]:
        try:
            detector = EchoDetector()
            data, sr = detector._load_audio(filepath)
            
            if data is None:
                return None
            
            if sr is not None:
                sample_rate = sr
            
            if len(data.shape) > 1:
                data = data[:, 0]
            
            if delay_samples == 0:
                result = detector._detect_echo_parameters(data, sample_rate)
                delay_samples = result.get('details', {}).get('primary_delay', 0)
            
            if delay_samples == 0:
                return None
            
            segment_size = delay_samples * 8
            n_segments = len(data) // segment_size
            
            bits = []
            for seg_idx in range(min(n_segments, 10000)):
                start = seg_idx * segment_size
                end = start + segment_size
                
                if end > len(data):
                    break
                
                seg = data[start:end]
                
                first_half = seg[:segment_size // 2]
                second_half = seg[segment_size // 2:]
                
                corr1 = np.sum(first_half ** 2)
                corr2 = np.sum(second_half ** 2)
                
                bits.append(1 if corr2 > corr1 else 0)
            
            result = bytearray()
            for i in range(0, len(bits) - 7, 8):
                byte = 0
                for j in range(8):
                    byte = (byte << 1) | bits[i + j]
                result.append(byte)
            
            return bytes(result)
            
        except Exception:
            return None
