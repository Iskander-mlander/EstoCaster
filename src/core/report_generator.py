import os
import json
from datetime import datetime
from typing import Dict, Any, Optional, List


class ForensicReportGenerator:

    def __init__(self, case):
        self.case = case

    def generate(self) -> str:
        lines = []
        lines.append(self._header())
        lines.append(self._executive_summary())
        lines.append(self._custody_chain())
        lines.append(self._methodology())
        lines.append(self._file_characteristics())
        lines.append(self._structural_analysis())
        lines.append(self._steganography_tests())
        lines.append(self._statistical_analysis())
        lines.append(self._bit_plane_analysis())
        lines.append(self._extracted_data())
        lines.append(self._bruteforce_results())
        lines.append(self._conclusions())
        lines.append(self._recommendations())
        lines.append(self._annexes())

        report = '\n'.join(lines)

        report_path = os.path.join(
            self.case.get_phase_dir('informe'),
            f'FORENSIC_REPORT_{self.case.case_id}.md'
        )
        with open(report_path, 'w') as f:
            f.write(report)

        return report

    def _header(self) -> str:
        return f"""# INFORME DE ANÁLISIS FORENSE DE ESTEGANOGRAFÍA

---

| Campo | Valor |
|-------|-------|
| **Caso ID** | `{self.case.case_id}` |
| **Analista** | {self.case.analyst or 'No especificado'} |
| **Fecha de análisis** | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} |
| **Descripción** | {self.case.description or 'Análisis de esteganografía'} |

---
"""

    def _executive_summary(self) -> str:
        suspicious = sum(
            1 for f in self.case.findings
            if f.get('confidence', 0) > 0.5
        )
        total = len(self.case.findings)
        extracted = sum(
            1 for f in self.case.findings
            if 'extract' in f.get('tool', '').lower()
            or f.get('result', '').startswith('Found')
        )

        if suspicious > 0:
            verdict = "SOSPECHOSO"
            level = "ALTO"
        elif total > 5:
            verdict = "INCONCLUSIVO"
            level = "MEDIO"
        else:
            verdict = "LIMPIO"
            level = "BAJO"

        return f"""## 1. RESUMEN EJECUTIVO

**Veredicto: {verdict}** | **Nivel de confianza: {level}**

| Métrica | Valor |
|---------|-------|
| Archivos analizados | {len(self.case.files)} |
| Hallazgos totales | {total} |
| Hallazgos sospechosos | {suspicious} |
| Datos extraídos | {extracted} |
| Fases completadas | {len(self.case.phases_completed)} |

"""

    def _custody_chain(self) -> str:
        lines = ["## 2. CADENA DE CUSTODIA\n"]
        for f in self.case.files:
            lines.append(f"### Archivo: `{f['filename']}`\n")
            lines.append(f"| Campo | Valor |")
            lines.append(f"|-------|-------|")
            lines.append(f"| SHA-256 | `{f['sha256']}` |")
            lines.append(f"| MD5 | `{f['md5']}` |")
            lines.append(f"| Tamaño | {f['size']:,} bytes |")
            lines.append(f"| Origen | {f.get('origin', 'No especificado')} |")
            lines.append(f"| Fecha de recepción | {f.get('added_at', 'N/A')} |")
            lines.append("")
            lines.append("**Registro de custodia:**")
            for event in f.get('custody_chain', []):
                lines.append(f"- `{event['timestamp']}` — {event['action']}")
            lines.append("")
        return '\n'.join(lines)

    def _methodology(self) -> str:
        tools_used = set()
        for finding in self.case.findings:
            tools_used.add(finding.get('tool', 'unknown'))

        tools_list = '\n'.join(f"  - {t}" for t in sorted(tools_used))

        return f"""## 3. METODOLOGÍA

### Herramientas utilizadas:
{tools_list}

### Fases completadas:
{chr(10).join(f"  {i+1}. {p}" for i, p in enumerate(self.case.phases_completed))}

### Entorno:
- Sistema: Linux
- Python 3.10+
- Entorno virtual aislado

"""

    def _file_characteristics(self) -> str:
        lines = ["## 4. CARACTERÍSTICAS DEL ARCHIVO\n"]
        for f in self.case.files:
            meta_findings = [
                x for x in self.case.findings
                if x.get('file') == f['filename']
                and x.get('tool') in ('exiftool', 'file', 'mediainfo')
            ]
            lines.append(f"### `{f['filename']}`\n")
            lines.append("| Atributo | Valor |")
            lines.append("|----------|-------|")
            lines.append(f"| Tamaño | {f['size']:,} bytes |")
            for mf in meta_findings:
                lines.append(f"| {mf['tool']} | {mf['result'][:100]} |")
            lines.append("")
        return '\n'.join(lines)

    def _structural_analysis(self) -> str:
        lines = ["## 5. ANÁLISIS ESTRUCTURAL\n"]

        binwalk_findings = [
            f for f in self.case.findings if f.get('tool') == 'binwalk'
        ]
        foremost_findings = [
            f for f in self.case.findings if f.get('tool') == 'foremost'
        ]

        if binwalk_findings:
            lines.append("### Binwalk\n")
            lines.append("| Archivo | Firmas encontradas | Confianza |")
            lines.append("|---------|-------------------|-----------|")
            for bf in binwalk_findings:
                lines.append(
                    f"| {bf['file']} | {bf['result'][:80]} | {bf['confidence']:.0%} |"
                )
            lines.append("")

        if foremost_findings:
            lines.append("### Foremost (File Carving)\n")
            for ff in foremost_findings:
                lines.append(f"- **{ff['file']}**: {ff['result'][:200]}")
            lines.append("")

        if not binwalk_findings and not foremost_findings:
            lines.append("*No se encontraron archivos embebidos.*\n")

        return '\n'.join(lines)

    def _steganography_tests(self) -> str:
        lines = ["## 6. PRUEBAS DE ESTEGANOGRAFÍA\n"]

        stego_tools = {
            'zsteg': 'Zsteg (LSB en PNG/BMP)',
            'steghide': 'StegHide (JPEG/BMP)',
            'outguess': 'OutGuess (JPEG)',
        }

        lines.append("| Herramienta | Archivo | Resultado | Confianza |")
        lines.append("|-------------|---------|-----------|-----------|")

        for finding in self.case.findings:
            tool = finding.get('tool', '')
            if tool in stego_tools:
                status = "POSITIVO" if finding['confidence'] > 0.5 else "Negativo"
                lines.append(
                    f"| {stego_tools[tool]} | {finding['file']} | "
                    f"{status} — {finding['result'][:60]} | "
                    f"{finding['confidence']:.0%} |"
                )

        lines.append("")
        return '\n'.join(lines)

    def _statistical_analysis(self) -> str:
        lines = ["## 7. ANÁLISIS ESTADÍSTICO Y ENTROPÍA\n"]

        entropy_findings = [
            f for f in self.case.findings
            if 'entropy' in f.get('tool', '').lower()
            or 'entropy' in f.get('result', '').lower()
        ]

        if entropy_findings:
            lines.append("| Archivo | Entropía | Sospechoso |")
            lines.append("|---------|----------|------------|")
            for ef in entropy_findings:
                sus = "SI" if ef['confidence'] > 0.5 else "No"
                lines.append(
                    f"| {ef['file']} | {ef['result'][:50]} | {sus} |"
                )
        lines.append("")
        return '\n'.join(lines)

    def _bit_plane_analysis(self) -> str:
        lines = ["## 8. ANÁLISIS DE PLANOS DE BITS\n"]

        bp_findings = [
            f for f in self.case.findings
            if f.get('tool') == 'bit_plane'
        ]

        if bp_findings:
            for bf in bp_findings:
                lines.append(f"### {bf['file']}\n")
                lines.append(f"**Resultado:** {bf['result']}\n")
                if bf['confidence'] > 0.5:
                    lines.append(
                        "> **ALERTA:** El LSB muestra patrones "
                        "consistentes con esteganografía.\n"
                    )
                bp_dir = os.path.join(
                    self.case.get_phase_dir('bit_planes'),
                )
                if os.path.exists(os.path.join(bp_dir, 'bit_planes.png')):
                    lines.append(f"![Bit Planos]({bp_dir}/bit_planes.png)\n")
        else:
            lines.append("*No se realizó análisis de planos de bits.*\n")

        return '\n'.join(lines)

    def _extracted_data(self) -> str:
        lines = ["## 9. DATOS EXTRAÍDOS\n"]

        extract_findings = [
            f for f in self.case.findings
            if 'extract' in f.get('tool', '').lower()
            or f.get('result', '').startswith('Found')
            or 'data' in f
        ]

        if extract_findings:
            for i, ef in enumerate(extract_findings, 1):
                lines.append(f"### Extracción #{i}: {ef['tool']}\n")
                lines.append(f"- **Archivo fuente:** {ef['file']}")
                lines.append(f"- **Método:** {ef['tool']}")
                lines.append(f"- **Confianza:** {ef['confidence']:.0%}")
                data = ef.get('data')
                if data:
                    if isinstance(data, bytes):
                        preview = data[:200].hex()
                        lines.append(f"- **Datos (hex):** `{preview}...`")
                        printable = ''.join(
                            chr(b) if 32 <= b < 127 else '.'
                            for b in data[:200]
                        )
                        lines.append(f"- **Datos (texto):** `{printable}`")
                    elif isinstance(data, str):
                        lines.append(f"- **Datos:** `{data[:300]}`")
                lines.append("")
        else:
            lines.append("*No se extrajeron datos ocultos.*\n")

        return '\n'.join(lines)

    def _bruteforce_results(self) -> str:
        lines = ["## 10. FUERZA BRUTA / DICCIONARIO\n"]

        bf_findings = [
            f for f in self.case.findings
            if 'brute' in f.get('tool', '').lower()
            or 'crack' in f.get('tool', '').lower()
        ]

        if bf_findings:
            for bf in bf_findings:
                lines.append(f"### {bf['tool']} — {bf['file']}\n")
                lines.append(f"- **Resultado:** {bf['result']}")
                lines.append(f"- **Intentos:** {bf.get('data', {}).get('attempts', 'N/A')}")
                if bf.get('data', {}).get('password'):
                    lines.append(f"- **Contraseña encontrada:** `{bf['data']['password']}`")
                lines.append("")
        else:
            lines.append("*No se realizó fuerza bruta (no se detectó protección).*\n")

        return '\n'.join(lines)

    def _conclusions(self) -> str:
        suspicious = [f for f in self.case.findings if f.get('confidence', 0) > 0.5]

        lines = ["## 11. CONCLUSIONES\n"]

        if suspicious:
            lines.append("**Se encontraron indicios de esteganografía:**\n")
            for s in suspicious:
                lines.append(
                    f"- **{s['tool']}** en `{s['file']}`: "
                    f"{s['result'][:100]} (confianza: {s['confidence']:.0%})"
                )
        else:
            lines.append(
                "**No se detectaron indicios concluyentes de esteganografía.** "
                "Los análisis estadísticos y de herramientas externas no "
                "revelaron datos ocultos en los archivos analizados."
            )

        lines.append("")
        return '\n'.join(lines)

    def _recommendations(self) -> str:
        return """## 12. RECOMENDACIONES

1. Conservar la cadena de custodia de los archivos originales
2. Replicar el análisis en un entorno diferente para verificar resultados
3. Si se encontraron datos cifrados, considerar análisis criptográfico adicional
4. Documentar cualquier hallazgo adicional en suplemento al presente informe

"""

    def _annexes(self) -> str:
        lines = ["## 13. ANEXOS\n"]
        lines.append("### Archivos generados por el análisis:\n")

        for d in self.case.CASE_DIRS:
            dir_path = os.path.join(self.case.case_dir, d)
            if os.path.exists(dir_path):
                files = os.listdir(dir_path)
                if files:
                    lines.append(f"**{d}:**")
                    for fname in sorted(files):
                        fpath = os.path.join(dir_path, fname)
                        size = os.path.getsize(fpath)
                        lines.append(f"  - `{fname}` ({size:,} bytes)")
                    lines.append("")

        lines.append("### Hash del informe:\n")
        lines.append(f"SHA-256 del caso completo: pendiente de cálculo\n")

        return '\n'.join(lines)
