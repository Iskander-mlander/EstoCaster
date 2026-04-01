import numpy as np
from PIL import Image
from typing import Dict, Any, Optional, List
import os


class BitPlaneAnalyzer:

    def analyze(self, filepath: str, output_dir: str = None) -> Dict[str, Any]:
        results = {
            'method': 'Bit Plane Analysis',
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

            channel_names = self._get_channel_names(arr.shape[2])
            plane_stats = {}

            for ch_idx in range(arr.shape[2]):
                channel = arr[:, :, ch_idx]
                channel_name = channel_names[ch_idx]

                for bit in range(8):
                    plane = (channel >> bit) & 1
                    entropy = self._bit_plane_entropy(plane)
                    correlation = self._bit_plane_correlation(plane)

                    key = f'{channel_name}_bit{bit}'
                    plane_stats[key] = {
                        'entropy': float(entropy),
                        'correlation': float(correlation),
                        'ones_ratio': float(np.mean(plane)),
                    }

                    if bit == 0 and entropy > 0.95:
                        results['suspicious'] = True
                        results['confidence'] = max(
                            results['confidence'],
                            (entropy - 0.9) * 10
                        )

                    if bit == 0 and abs(correlation) < 0.1:
                        results['suspicious'] = True
                        results['confidence'] = max(
                            results['confidence'], 0.6
                        )

            results['details']['plane_stats'] = plane_stats

            if output_dir:
                self._generate_visualization(arr, channel_names, output_dir)
                results['details']['visualization_path'] = output_dir

            adjacent_corr = self._adjacent_bit_correlation(arr, channel_names)
            results['details']['adjacent_correlations'] = adjacent_corr

            for ch_name, corrs in adjacent_corr.items():
                for corr in corrs:
                    if abs(corr.get('correlation', 1.0)) < 0.2:
                        results['suspicious'] = True
                        results['confidence'] = max(
                            results['confidence'], 0.5
                        )

        except Exception as e:
            results['error'] = str(e)

        return results

    def _get_channel_names(self, n: int) -> list:
        if n == 1:
            return ['Gray']
        elif n == 3:
            return ['Red', 'Green', 'Blue']
        elif n == 4:
            return ['Red', 'Green', 'Blue', 'Alpha']
        return [f'Ch{i}' for i in range(n)]

    def _bit_plane_entropy(self, plane: np.ndarray) -> float:
        counts = np.bincount(plane.flatten(), minlength=2)
        probs = counts / counts.sum()
        probs = probs[probs > 0]
        return float(-np.sum(probs * np.log2(probs)))

    def _bit_plane_correlation(self, plane: np.ndarray) -> float:
        h_corr = np.corrcoef(
            plane[:, :-1].flatten().astype(float),
            plane[:, 1:].flatten().astype(float)
        )[0, 1]
        if np.isnan(h_corr):
            return 0.0
        return float(h_corr)

    def _adjacent_bit_correlation(self, arr: np.ndarray,
                                   channel_names: list) -> Dict[str, list]:
        result = {}
        for ch_idx in range(arr.shape[2]):
            channel = arr[:, :, ch_idx]
            ch_name = channel_names[ch_idx]
            corrs = []
            for bit in range(7):
                plane_a = ((channel >> bit) & 1).flatten().astype(float)
                plane_b = ((channel >> (bit + 1)) & 1).flatten().astype(float)
                corr = np.corrcoef(plane_a, plane_b)[0, 1]
                corrs.append({
                    'bits': f'{bit}-{bit+1}',
                    'correlation': float(corr) if not np.isnan(corr) else 0.0,
                })
            result[ch_name] = corrs
        return result

    def _generate_visualization(self, arr: np.ndarray,
                                 channel_names: list, output_dir: str):
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        n_channels = arr.shape[2]
        fig, axes = plt.subplots(n_channels, 8, figsize=(24, 3 * n_channels))
        if n_channels == 1:
            axes = axes.reshape(1, -1)

        for ch_idx in range(n_channels):
            channel = arr[:, :, ch_idx]
            for bit in range(8):
                plane = (channel >> bit) & 1
                ax = axes[ch_idx, bit]
                ax.imshow(plane, cmap='gray', interpolation='nearest')
                ax.set_title(f'{channel_names[ch_idx]} B{bit}', fontsize=8)
                ax.axis('off')

        plt.tight_layout()
        os.makedirs(output_dir, exist_ok=True)
        plt.savefig(os.path.join(output_dir, 'bit_planes.png'),
                    dpi=150, bbox_inches='tight')
        plt.close()

        fig2, axes2 = plt.subplots(1, n_channels, figsize=(5 * n_channels, 4))
        if n_channels == 1:
            axes2 = [axes2]

        for ch_idx in range(n_channels):
            channel = arr[:, :, ch_idx]
            entropies = []
            for bit in range(8):
                plane = (channel >> bit) & 1
                entropies.append(self._bit_plane_entropy(plane))

            ax = axes2[ch_idx]
            bars = ax.bar(range(8), entropies, color=[
                '#f85149' if e > 0.95 else '#58a6ff' for e in entropies
            ])
            ax.set_title(f'{channel_names[ch_idx]} Channel')
            ax.set_xlabel('Bit (0=LSB)')
            ax.set_ylabel('Entropy')
            ax.set_ylim(0, 1.05)
            ax.axhline(y=1.0, color='#8b949e', linestyle='--', alpha=0.5)

        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'bit_entropy_chart.png'),
                    dpi=150, bbox_inches='tight')
        plt.close()
