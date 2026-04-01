import sys
import os
import json
import traceback
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QTreeWidget, QTreeWidgetItem, QTableWidget, QTableWidgetItem,
    QLabel, QPushButton, QFileDialog, QProgressBar, QComboBox,
    QCheckBox, QStatusBar, QHeaderView, QAbstractItemView, QMessageBox,
    QPlainTextEdit, QFrame, QGroupBox, QGridLayout, QScrollArea,
    QTextBrowser
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QKeySequence


THEME = """
QMainWindow, QWidget { background: #1a1a1a; color: #d4d4d4; font-family: 'Segoe UI', 'Ubuntu', sans-serif; font-size: 13px; }
QGroupBox { background: #222222; border: 1px solid #3a3a3a; border-radius: 8px; margin-top: 14px; padding: 10px; padding-top: 22px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 2px 10px; background: #3a3a3a; border-radius: 4px; color: #a0a0a0; font-weight: bold; font-size: 11px; }
QPushButton { background: #2a2a2a; border: 1px solid #444; border-radius: 6px; padding: 6px 14px; color: #d4d4d4; font-weight: 500; }
QPushButton:hover { background: #3a3a3a; border-color: #555; }
QPushButton:pressed { background: #4a4a4a; }
QPushButton:disabled { background: #1a1a1a; color: #555; border-color: #2a2a2a; }
QPushButton#run { background: #1a5c2a; border-color: #2d8a4e; color: #fff; font-weight: bold; }
QPushButton#run:hover { background: #2d8a4e; }
QPushButton#run:disabled { background: #1a1a1a; color: #555; border-color: #2a2a2a; }
QPushButton#stop { background: #6e1a1a; border-color: #c0392b; color: #fff; }
QPushButton#stop:hover { background: #c0392b; }
QPushButton#tool_btn { background: #2a2a2a; border: 1px solid #444; border-radius: 4px; padding: 4px 10px; font-size: 11px; }
QPushButton#tool_btn:hover { background: #3a3a3a; }
QPushButton#tool_run { background: #1a3a5c; border-color: #2a6099; color: #7db4e8; font-size: 11px; padding: 4px 10px; border-radius: 4px; }
QPushButton#tool_run:hover { background: #2a5080; color: #fff; }
QPushButton#tool_disabled { background: #3a1a1a; border: 1px solid #5a2020; color: #c05050; font-size: 11px; padding: 4px 10px; border-radius: 4px; }
QLineEdit, QTextEdit, QPlainTextEdit { background: #111; border: 1px solid #3a3a3a; border-radius: 6px; padding: 6px; color: #d4d4d4; selection-background-color: #2a6099; selection-color: #fff; }
QComboBox { background: #2a2a2a; border: 1px solid #444; border-radius: 6px; padding: 4px 10px; color: #d4d4d4; min-width: 100px; }
QComboBox QAbstractItemView { background: #1a1a1a; border: 1px solid #3a3a3a; selection-background-color: #2a6099; selection-color: #fff; }
QProgressBar { background: #2a2a2a; border: 1px solid #444; border-radius: 3px; text-align: center; color: #d4d4d4; height: 4px; }
QProgressBar::chunk { background: #666; border-radius: 2px; }
QTabWidget::pane { border: 1px solid #3a3a3a; border-radius: 6px; background: #222; }
QTabBar::tab { background: #1a1a1a; border: 1px solid #3a3a3a; padding: 7px 14px; margin-right: 1px; border-top-left-radius: 6px; border-top-right-radius: 6px; color: #777; }
QTabBar::tab:selected { background: #222; color: #d4d4d4; font-weight: bold; border-bottom-color: #222; }
QTabBar::tab:hover:!selected { background: #2a2a2a; color: #bbb; }
QTreeWidget, QTableWidget { background: #111; border: 1px solid #3a3a3a; border-radius: 6px; gridline-color: #333; outline: none; }
QTreeWidget::item, QTableWidget::item { padding: 3px 6px; }
QTreeWidget::item:selected, QTableWidget::item:selected { background: #2a4a6a; color: #ccc; }
QTreeWidget::item:hover, QTableWidget::item:hover { background: #1e1e1e; }
QHeaderView::section { background: #222; border: none; border-bottom: 2px solid #3a3a3a; border-right: 1px solid #333; padding: 5px; color: #888; font-weight: bold; font-size: 11px; }
QScrollBar:vertical { background: #1a1a1a; width: 10px; border-radius: 5px; }
QScrollBar::handle:vertical { background: #444; border-radius: 5px; min-height: 20px; }
QScrollBar::handle:vertical:hover { background: #555; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: #1a1a1a; height: 10px; border-radius: 5px; }
QScrollBar::handle:horizontal { background: #444; border-radius: 5px; min-width: 20px; }
QStatusBar { background: #222; border-top: 1px solid #3a3a3a; color: #777; font-size: 11px; }
QMenu { background: #1a1a1a; border: 1px solid #3a3a3a; border-radius: 6px; padding: 4px; }
QMenu::item { padding: 6px 20px; border-radius: 4px; }
QMenu::item:selected { background: #2a4a6a; color: #ccc; }
QMenuBar { background: #222; border-bottom: 1px solid #3a3a3a; }
QMenuBar::item { padding: 6px 10px; }
QMenuBar::item:selected { background: #2a2a2a; }
QCheckBox { spacing: 6px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 2px solid #444; border-radius: 4px; background: #1a1a1a; }
QCheckBox::indicator:checked { background: #888; border-color: #aaa; }
QSplitter::handle { background: #3a3a3a; }
QTextBrowser { background: #111; border: 1px solid #3a3a3a; border-radius: 6px; padding: 12px; color: #d4d4d4; }
QLabel#badge_ok { background: #1a3a1a; color: #6a6; border: 1px solid #2a5a2a; border-radius: 4px; padding: 2px 8px; font-weight: bold; font-size: 11px; }
QLabel#badge_warn { background: #3a3a1a; color: #aa8; border: 1px solid #5a5a2a; border-radius: 4px; padding: 2px 8px; font-weight: bold; font-size: 11px; }
QLabel#badge_bad { background: #3a1a1a; color: #a66; border: 1px solid #5a2a2a; border-radius: 4px; padding: 2px 8px; font-weight: bold; font-size: 11px; }
"""


T = {
    'es': {
        'window_title': 'EstoCaster - Analizador Forense de Esteganografía',
        'no_file': 'Ningún archivo seleccionado',
        'file': 'Archivo',
        'folder': 'Carpeta',
        'recursive': 'Recursivo',
        'analyze': 'Analizar',
        'stop': 'Detener',
        'tab_files': 'Archivos',
        'tab_results': 'Resultados de Detección',
        'tab_tools': 'Herramientas',
        'tab_extracted': 'Datos Extraídos',
        'tab_report': 'Informe',
        'tab_metadata': 'Metadatos',
        'tab_raw': 'JSON Crudo',
        'filter_all': 'Todos',
        'filter_suspicious': 'Sospechosos',
        'filter_images': 'Imágenes',
        'filter_audio': 'Audio',
        'filter_text': 'Texto',
        'filter_errors': 'Errores',
        'col_file': 'Archivo',
        'col_category': 'Categoría',
        'col_status': 'Estado',
        'col_conf': 'Conf.',
        'status_ready': 'Listo',
        'status_done': 'Completado',
        'status_error': 'Error',
        'status_analyzing': 'Analizando',
        'status_stopped': 'Detenido',
        'suspicious': 'SOSPECHOSO',
        'clean': 'LIMPIO',
        'error': 'Error',
        'flagged': 'DETECTADO',
        'ok': 'OK',
        'total': 'Total',
        'extracted': 'Extraídos',
        'btn_simple': 'Informe Simple',
        'btn_tech': 'Informe Técnico',
        'btn_forensic': 'Informe Forense',
        'btn_view_full': 'Ver Texto Completo',
        'btn_copy': 'Copiar',
        'btn_export': 'Exportar Resultados...',
        'tools_info': 'Herramientas para el archivo seleccionado. Las marcadas en rojo no son compatibles con este formato.',
        'col_method': 'Método',
        'col_data': 'Datos',
        'col_size': 'Tamaño',
        'menu_file': 'Archivo',
        'menu_open_file': 'Abrir Archivo',
        'menu_open_folder': 'Abrir Carpeta',
        'menu_export': 'Exportar...',
        'menu_quit': 'Salir',
        'menu_analysis': 'Análisis',
        'menu_run': 'Ejecutar',
        'menu_clear': 'Limpiar',
        'menu_lang': 'Idioma',
        'menu_help': 'Ayuda',
        'progress_done': 'Completado: {n} archivos',
        'progress_analyzing': '[{cur}/{total}] {name}',
    },
    'en': {
        'window_title': 'EstoCaster - Forensic Steganography Analyzer',
        'no_file': 'No file selected',
        'file': 'File',
        'folder': 'Folder',
        'recursive': 'Recursive',
        'analyze': 'Analyze',
        'stop': 'Stop',
        'tab_files': 'Files',
        'tab_results': 'Detection Results',
        'tab_tools': 'Tools',
        'tab_extracted': 'Extracted Data',
        'tab_report': 'Report',
        'tab_metadata': 'Metadata',
        'tab_raw': 'Raw JSON',
        'filter_all': 'All',
        'filter_suspicious': 'Suspicious',
        'filter_images': 'Images',
        'filter_audio': 'Audio',
        'filter_text': 'Text',
        'filter_errors': 'Errors',
        'col_file': 'File',
        'col_category': 'Category',
        'col_status': 'Status',
        'col_conf': 'Conf.',
        'status_ready': 'Ready',
        'status_done': 'Done',
        'status_error': 'Error',
        'status_analyzing': 'Analyzing',
        'status_stopped': 'Stopped',
        'suspicious': 'SUSPICIOUS',
        'clean': 'CLEAN',
        'error': 'Error',
        'flagged': 'FLAGGED',
        'ok': 'OK',
        'total': 'Total',
        'extracted': 'Extracted',
        'btn_simple': 'Simple Report',
        'btn_tech': 'Technical Report',
        'btn_forensic': 'Forensic Report',
        'btn_view_full': 'View Full Text',
        'btn_copy': 'Copy',
        'btn_export': 'Export Results...',
        'tools_info': 'Tools for selected file. Red buttons are incompatible with this format.',
        'col_method': 'Method',
        'col_data': 'Data',
        'col_size': 'Size',
        'menu_file': 'File',
        'menu_open_file': 'Open File',
        'menu_open_folder': 'Open Folder',
        'menu_export': 'Export...',
        'menu_quit': 'Quit',
        'menu_analysis': 'Analysis',
        'menu_run': 'Run',
        'menu_clear': 'Clear',
        'menu_lang': 'Language',
        'menu_help': 'Help',
        'progress_done': 'Complete: {n} files',
        'progress_analyzing': '[{cur}/{total}] {name}',
    },
}

LANG = 'es'


class AnalysisWorker(QThread):
    progress = pyqtSignal(int, int, str)
    file_done = pyqtSignal(dict)
    finished = pyqtSignal(list, dict)
    error = pyqtSignal(str)

    def __init__(self, path, recursive=True):
        super().__init__()
        self.path = path
        self.recursive = recursive
        self._running = True

    def run(self):
        try:
            from src.core.analyzer import Analyzer
            a = Analyzer()

            def on_prog(cur, total, fp):
                if self._running:
                    self.progress.emit(cur, total, fp)

            results = a.analyze_path(self.path, recursive=self.recursive,
                                      progress_callback=on_prog)
            for r in results:
                if not self._running:
                    break
                self.file_done.emit(r)

            stats = a.get_statistics(results)
            self.finished.emit(results, stats)
        except Exception as e:
            self.error.emit(traceback.format_exc())

    def stop(self):
        self._running = False


class SingleFileWorker(QThread):
    completed = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, filepath):
        super().__init__()
        self.filepath = filepath

    def run(self):
        try:
            from src.core.analyzer import Analyzer
            a = Analyzer()
            r = a.analyze_file(self.filepath)
            self.completed.emit(r)
        except Exception as e:
            self.error.emit(traceback.format_exc())


class ToolWorker(QThread):
    finished = pyqtSignal(str, dict)
    error = pyqtSignal(str, str)

    def __init__(self, tool_name, filepath):
        super().__init__()
        self.tool_name = tool_name
        self.filepath = filepath

    def run(self):
        try:
            result = {}
            if self.tool_name == 'zsteg':
                from src.detectors.zsteg_detector import ZStegDetector
                d = ZStegDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'steghide':
                from src.detectors.steghide_detector import StegHideDetector
                d = StegHideDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'outguess':
                from src.detectors.outguess_detector import OutguessDetector
                d = OutguessDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'exiftool':
                from src.detectors.exiftool_detector import ExifToolDetector
                d = ExifToolDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'binwalk':
                from src.detectors.binwalk_detector import BinwalkDetector
                d = BinwalkDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'foremost':
                from src.detectors.foremost_detector import ForemostDetector
                d = ForemostDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'strings':
                from src.detectors.strings_extractor import StringsExtractor
                d = StringsExtractor()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'bit_planes':
                from src.detectors.bitplane_analyzer import BitPlaneAnalyzer
                d = BitPlaneAnalyzer()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'chi_square':
                from src.detectors.chi_square_detector import ChiSquareDetector
                d = ChiSquareDetector()
                result = d.analyze_image(self.filepath)
            elif self.tool_name == 'lsb':
                from src.detectors.lsb_detector import LSBDetector
                d = LSBDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'frequency':
                from src.detectors.frequency_detector import FrequencyDetector
                d = FrequencyDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'fourier':
                from src.detectors.frequency_detector import FourierAnalyzer
                d = FourierAnalyzer()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'echo':
                from src.detectors.echo_detector import EchoDetector
                d = EchoDetector()
                result = d.analyze(self.filepath)
            elif self.tool_name == 'statistical':
                from src.detectors.statistical_detector import StatisticalDetector
                d = StatisticalDetector()
                result = d.analyze_image(self.filepath)
            elif self.tool_name == 'bruteforce':
                from src.core.brute_force import BruteForceEngine
                d = BruteForceEngine()
                result = d.crack_all(self.filepath, max_attempts=100)
            else:
                result = {'error': f'Unknown tool: {self.tool_name}'}
            self.finished.emit(self.tool_name, result)
        except Exception as e:
            self.error.emit(self.tool_name, traceback.format_exc())


TOOLS_BY_FORMAT = {
    'image': {
        'png': ['lsb', 'frequency', 'fourier', 'chi_square', 'statistical',
                'bit_planes', 'zsteg', 'binwalk', 'foremost', 'strings', 'exiftool'],
        'jpg': ['lsb', 'frequency', 'fourier', 'chi_square', 'statistical',
                'bit_planes', 'steghide', 'outguess', 'binwalk', 'foremost', 'strings', 'exiftool'],
        'jpeg': ['lsb', 'frequency', 'fourier', 'chi_square', 'statistical',
                 'bit_planes', 'steghide', 'outguess', 'binwalk', 'foremost', 'strings', 'exiftool'],
        'bmp': ['lsb', 'frequency', 'fourier', 'chi_square', 'statistical',
                'bit_planes', 'zsteg', 'steghide', 'binwalk', 'foremost', 'strings', 'exiftool'],
        'gif': ['lsb', 'frequency', 'fourier', 'chi_square', 'statistical',
                'binwalk', 'foremost', 'strings', 'exiftool'],
        'tiff': ['lsb', 'frequency', 'fourier', 'chi_square', 'statistical',
                 'binwalk', 'foremost', 'strings', 'exiftool'],
        'default': ['lsb', 'frequency', 'fourier', 'chi_square', 'statistical',
                    'binwalk', 'strings', 'exiftool'],
    },
    'audio': {
        'wav': ['echo', 'statistical', 'binwalk', 'strings', 'exiftool'],
        'mp3': ['echo', 'statistical', 'binwalk', 'strings', 'exiftool'],
        'flac': ['echo', 'statistical', 'binwalk', 'strings', 'exiftool'],
        'ogg': ['echo', 'statistical', 'binwalk', 'strings', 'exiftool'],
        'default': ['echo', 'statistical', 'binwalk', 'strings', 'exiftool'],
    },
    'text': {
        'default': ['strings', 'binwalk', 'exiftool'],
    },
    'unknown': {
        'default': ['binwalk', 'foremost', 'strings', 'exiftool'],
    },
}

TOOL_LABELS = {
    'lsb': 'LSB Analysis', 'frequency': 'Frequency (DCT)',
    'fourier': 'Fourier Transform', 'chi_square': 'Chi-Square Test',
    'statistical': 'Statistical Analysis', 'bit_planes': 'Bit Plane Analysis',
    'zsteg': 'zsteg', 'steghide': 'StegHide', 'outguess': 'OutGuess',
    'exiftool': 'ExifTool', 'binwalk': 'Binwalk', 'foremost': 'Foremost',
    'strings': 'Strings', 'echo': 'Echo Detection', 'bruteforce': 'Brute Force',
}


class MainWindow(QMainWindow):

    def __init__(self):
        global LANG
        super().__init__()
        self._t = T[LANG]
        self.setWindowTitle(self._t['window_title'])
        self.setMinimumSize(960, 640)
        self.resize(1100, 700)

        self.results = []
        self.stats = {}
        self.worker = None
        self.tool_workers = {}
        self.current_file_idx = -1

        self._build_ui()
        self._build_menu()
        self._build_status()

    def tr(self, key):
        return T[LANG].get(key, key)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(8, 8, 8, 4)
        root.setSpacing(6)

        # --- Top bar ---
        top = QHBoxLayout()
        self.path_label = QLabel(self.tr('no_file'))
        self.path_label.setStyleSheet("color:#777; font-style:italic;")
        top.addWidget(self.path_label, 1)

        self.btn_file = QPushButton(self.tr('file'))
        self.btn_file.clicked.connect(self._pick_file)
        top.addWidget(self.btn_file)

        self.btn_folder = QPushButton(self.tr('folder'))
        self.btn_folder.clicked.connect(self._pick_folder)
        top.addWidget(self.btn_folder)

        self.recursive_cb = QCheckBox(self.tr('recursive'))
        self.recursive_cb.setChecked(True)
        top.addWidget(self.recursive_cb)

        self.btn_run = QPushButton(self.tr('analyze'))
        self.btn_run.setObjectName("run")
        self.btn_run.clicked.connect(self._run)
        self.btn_run.setEnabled(False)
        top.addWidget(self.btn_run)

        self.btn_stop = QPushButton(self.tr('stop'))
        self.btn_stop.setObjectName("stop")
        self.btn_stop.clicked.connect(self._stop)
        self.btn_stop.setVisible(False)
        top.addWidget(self.btn_stop)

        root.addLayout(top)

        # --- Progress ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        root.addWidget(self.progress_bar)

        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet("color:#888; font-size:11px;")
        root.addWidget(self.progress_label)

        # --- Tabs ---
        self.tabs = QTabWidget()

        self.tab_files = QWidget()
        self._build_tab_files()
        self.tabs.addTab(self.tab_files, "Files")

        self.tab_results = QWidget()
        self._build_tab_results()
        self.tabs.addTab(self.tab_results, "Detection Results")

        self.tab_tools = QWidget()
        self._build_tab_tools()
        self.tabs.addTab(self.tab_tools, "Tools")

        self.tab_extracted = QWidget()
        self._build_tab_extracted()
        self.tabs.addTab(self.tab_extracted, "Extracted Data")

        self.tab_report = QWidget()
        self._build_tab_report()
        self.tabs.addTab(self.tab_report, "Report")

        self.tab_metadata = QWidget()
        self._build_tab_metadata()
        self.tabs.addTab(self.tab_metadata, "Metadata")

        self.tab_raw = QWidget()
        self._build_tab_raw()
        self.tabs.addTab(self.tab_raw, "Raw JSON")

        root.addWidget(self.tabs, 1)

    def _build_tab_files(self):
        lay = QVBoxLayout(self.tab_files)
        lay.setContentsMargins(4, 4, 4, 4)

        stats_lay = QHBoxLayout()
        self.lbl_total = self._badge(f"{self.tr('total')}: 0")
        self.lbl_suspicious = self._badge(f"{self.tr('suspicious')}: 0", "badge_bad")
        self.lbl_clean = self._badge(f"{self.tr('clean')}: 0", "badge_ok")
        self.lbl_extracted = self._badge(f"{self.tr('extracted')}: 0", "badge_warn")
        for w in [self.lbl_total, self.lbl_suspicious, self.lbl_clean, self.lbl_extracted]:
            stats_lay.addWidget(w)
        stats_lay.addStretch()

        self.filter_combo = QComboBox()
        self.filter_combo.addItems([self.tr('filter_all'), self.tr('filter_suspicious'),
                                     self.tr('filter_images'), self.tr('filter_audio'),
                                     self.tr('filter_text'), self.tr('filter_errors')])
        self.filter_combo.currentTextChanged.connect(self._filter)
        stats_lay.addWidget(self.filter_combo)
        lay.addLayout(stats_lay)

        self.file_tree = QTreeWidget()
        self.file_tree.setHeaderLabels([self.tr('col_file'), self.tr('col_category'),
                                         self.tr('col_status'), self.tr('col_conf')])
        self.file_tree.setRootIsDecorated(False)
        self.file_tree.setAlternatingRowColors(True)
        self.file_tree.currentItemChanged.connect(self._on_select)
        h = self.file_tree.header()
        h.setStretchLastSection(False)
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.file_tree, 1)

    def _build_tab_results(self):
        lay = QVBoxLayout(self.tab_results)
        lay.setContentsMargins(4, 4, 4, 4)
        self.results_tree = QTreeWidget()
        self.results_tree.setHeaderLabels([self.tr('col_method'), self.tr('col_status'),
                                            "Confidence", "Key Details"])
        self.results_tree.setAlternatingRowColors(True)
        h = self.results_tree.header()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.results_tree, 1)

    def _build_tab_tools(self):
        lay = QVBoxLayout(self.tab_tools)
        lay.setContentsMargins(4, 4, 4, 4)

        lbl = QLabel(self.tr('tools_info'))
        lbl.setStyleSheet("color:#777; font-size:11px; margin-bottom:4px;")
        lay.addWidget(lbl)

        self.tools_container = QWidget()
        self.tools_grid = QGridLayout(self.tools_container)
        self.tools_grid.setSpacing(6)
        lay.addWidget(self.tools_container)

        lay.addStretch()

        self.tool_output = QPlainTextEdit()
        self.tool_output.setReadOnly(True)
        self.tool_output.setMaximumHeight(250)
        self.tool_output.setStyleSheet("font-family:monospace; font-size:11px;")
        lay.addWidget(self.tool_output, 1)

    def _build_tab_extracted(self):
        lay = QVBoxLayout(self.tab_extracted)
        lay.setContentsMargins(4, 4, 4, 4)
        self.extracted_table = QTableWidget()
        self.extracted_table.setColumnCount(3)
        self.extracted_table.setHorizontalHeaderLabels([self.tr('col_method'), self.tr('col_data'), self.tr('col_size')])
        self.extracted_table.setAlternatingRowColors(True)
        self.extracted_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.extracted_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.extracted_table.verticalHeader().setVisible(False)
        h = self.extracted_table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.extracted_table, 1)

        btn_lay = QHBoxLayout()
        btn_lay.addStretch()
        btn = QPushButton(self.tr('btn_view_full'))
        btn.clicked.connect(self._view_full)
        btn_lay.addWidget(btn)
        lay.addLayout(btn_lay)

    def _build_tab_report(self):
        lay = QVBoxLayout(self.tab_report)
        lay.setContentsMargins(4, 4, 4, 4)

        btn_lay = QHBoxLayout()
        self.btn_report_simple = QPushButton(self.tr('btn_simple'))
        self.btn_report_simple.setObjectName("tool_btn")
        self.btn_report_simple.clicked.connect(self._show_simple_report)
        btn_lay.addWidget(self.btn_report_simple)

        self.btn_report_tech = QPushButton(self.tr('btn_tech'))
        self.btn_report_tech.setObjectName("tool_btn")
        self.btn_report_tech.clicked.connect(self._show_tech_report)
        btn_lay.addWidget(self.btn_report_tech)

        self.btn_report_forensic = QPushButton(self.tr('btn_forensic'))
        self.btn_report_forensic.setObjectName("tool_btn")
        self.btn_report_forensic.clicked.connect(self._show_forensic_report)
        btn_lay.addWidget(self.btn_report_forensic)

        btn_lay.addStretch()
        lay.addLayout(btn_lay)

        self.report_view = QTextBrowser()
        self.report_view.setOpenExternalLinks(False)
        lay.addWidget(self.report_view, 1)

    def _build_tab_metadata(self):
        lay = QVBoxLayout(self.tab_metadata)
        lay.setContentsMargins(4, 4, 4, 4)
        self.metadata_tree = QTreeWidget()
        self.metadata_tree.setHeaderLabels([self.tr('col_file'), "Value"])
        self.metadata_tree.setAlternatingRowColors(True)
        h = self.metadata_tree.header()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        lay.addWidget(self.metadata_tree, 1)

    def _build_tab_raw(self):
        lay = QVBoxLayout(self.tab_raw)
        lay.setContentsMargins(4, 4, 4, 4)
        self.raw_output = QPlainTextEdit()
        self.raw_output.setReadOnly(True)
        self.raw_output.setStyleSheet("font-family:monospace; font-size:11px;")
        lay.addWidget(self.raw_output, 1)
        btn_lay = QHBoxLayout()
        btn_lay.addStretch()
        btn = QPushButton(self.tr('btn_copy'))
        btn.clicked.connect(lambda: QApplication.clipboard().setText(self.raw_output.toPlainText()))
        btn_lay.addWidget(btn)
        lay.addLayout(btn_lay)

    def _build_menu(self):
        mb = self.menuBar()
        fm = mb.addMenu(self.tr('menu_file'))
        fm.addAction(QAction(self.tr('menu_open_file'), self, shortcut=QKeySequence("Ctrl+O"), triggered=self._pick_file))
        fm.addAction(QAction(self.tr('menu_open_folder'), self, shortcut=QKeySequence("Ctrl+Shift+O"), triggered=self._pick_folder))
        fm.addSeparator()
        fm.addAction(QAction(self.tr('menu_export'), self, shortcut=QKeySequence("Ctrl+E"), triggered=self._export))
        fm.addSeparator()
        fm.addAction(QAction(self.tr('menu_quit'), self, shortcut=QKeySequence("Ctrl+Q"), triggered=self.close))

        am = mb.addMenu(self.tr('menu_analysis'))
        am.addAction(QAction(self.tr('menu_run'), self, shortcut=QKeySequence("F5"), triggered=self._run))
        am.addAction(QAction(self.tr('stop'), self, shortcut=QKeySequence("Escape"), triggered=self._stop))
        am.addSeparator()
        am.addAction(QAction(self.tr('menu_clear'), self, triggered=self._clear))

        lm = mb.addMenu(self.tr('menu_lang'))
        lm.addAction(QAction("Espanol", self, triggered=lambda: self._set_lang('es')))
        lm.addAction(QAction("English", self, triggered=lambda: self._set_lang('en')))

    def _build_status(self):
        sb = QStatusBar()
        self.setStatusBar(sb)
        self.status_label = QLabel(self.tr('status_ready'))
        sb.addWidget(self.status_label, 1)
        self.files_label = QLabel("0")
        sb.addPermanentWidget(self.files_label)

    def _set_lang(self, lang):
        global LANG
        LANG = lang
        self._t = T[LANG]
        self.setWindowTitle(self.tr('window_title'))
        self.path_label.setText(self.tr('no_file'))
        self.btn_file.setText(self.tr('file'))
        self.btn_folder.setText(self.tr('folder'))
        self.recursive_cb.setText(self.tr('recursive'))
        self.btn_run.setText(self.tr('analyze'))
        self.btn_stop.setText(self.tr('stop'))
        self.lbl_total.setText(f"{self.tr('total')}: 0")
        self.lbl_suspicious.setText(f"{self.tr('suspicious')}: 0")
        self.lbl_clean.setText(f"{self.tr('clean')}: 0")
        self.lbl_extracted.setText(f"{self.tr('extracted')}: 0")
        self.status_label.setText(self.tr('status_ready'))
        self._update_stats()
        self._rebuild_menu()

    def _rebuild_menu(self):
        mb = self.menuBar()
        mb.clear()
        fm = mb.addMenu(self.tr('menu_file'))
        fm.addAction(QAction(self.tr('menu_open_file'), self, shortcut=QKeySequence("Ctrl+O"), triggered=self._pick_file))
        fm.addAction(QAction(self.tr('menu_open_folder'), self, shortcut=QKeySequence("Ctrl+Shift+O"), triggered=self._pick_folder))
        fm.addSeparator()
        fm.addAction(QAction(self.tr('menu_export'), self, shortcut=QKeySequence("Ctrl+E"), triggered=self._export))
        fm.addSeparator()
        fm.addAction(QAction(self.tr('menu_quit'), self, shortcut=QKeySequence("Ctrl+Q"), triggered=self.close))
        am = mb.addMenu(self.tr('menu_analysis'))
        am.addAction(QAction(self.tr('menu_run'), self, shortcut=QKeySequence("F5"), triggered=self._run))
        am.addAction(QAction(self.tr('stop'), self, shortcut=QKeySequence("Escape"), triggered=self._stop))
        am.addSeparator()
        am.addAction(QAction(self.tr('menu_clear'), self, triggered=self._clear))
        lm = mb.addMenu(self.tr('menu_lang'))
        lm.addAction(QAction("Espanol", self, triggered=lambda: self._set_lang('es')))
        lm.addAction(QAction("English", self, triggered=lambda: self._set_lang('en')))

    def _badge(self, text, name=""):
        lbl = QLabel(text)
        if name:
            lbl.setObjectName(name)
        else:
            lbl.setStyleSheet("color:#1a1a2e; font-weight:bold; font-size:12px; background:#e8e8e8; border:1px solid #d0d0d0; border-radius:4px; padding:3px 10px;")
        return lbl

    # --- Actions ---
    def _pick_file(self):
        fp, _ = QFileDialog.getOpenFileName(self, "Open File", "",
            "All Files (*);;Images (*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp);;Audio (*.wav *.mp3 *.ogg *.flac);;Text (*.txt *.log *.xml *.json)")
        if fp:
            self.selected_path = fp
            self.btn_run.setEnabled(True)
            self.path_label.setText(Path(fp).name)
            self.path_label.setStyleSheet("color:#1a1a2e; font-weight:bold;")

    def _pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Open Folder")
        if d:
            self.selected_path = d
            self.btn_run.setEnabled(True)
            self.path_label.setText(f"Folder: {Path(d).name}")
            self.path_label.setStyleSheet("color:#1a1a2e; font-weight:bold;")

    def _run(self):
        if not hasattr(self, 'selected_path'):
            return
        self._clear()
        self.btn_run.setEnabled(False)
        self.btn_stop.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        p = self.selected_path
        if Path(p).is_file():
            self.worker = SingleFileWorker(p)
            self.worker.completed.connect(self._on_single_done)
            self.worker.error.connect(self._on_error)
            self.worker.start()
        else:
            self.worker = AnalysisWorker(p, self.recursive_cb.isChecked())
            self.worker.progress.connect(self._on_progress)
            self.worker.file_done.connect(self._on_file_done)
            self.worker.finished.connect(self._on_batch_done)
            self.worker.error.connect(self._on_error)
            self.worker.start()

    def _stop(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(2000)
            self._reset_state()

    def _on_progress(self, cur, total, fp):
        if total > 0:
            self.progress_bar.setValue(int(cur / total * 100))
        name = Path(fp).name[:45]
        self.progress_label.setText(f"[{cur}/{total}] {name}")
        self.status_label.setText(f"Analyzing {cur}/{total}")

    def _on_file_done(self, r):
        self.results.append(r)
        self._add_file_item(r)
        self._update_stats()

    def _on_single_done(self, r):
        self.results.append(r)
        self._add_file_item(r)
        self._update_stats()
        self._reset_state()
        self.status_label.setText(self.tr('status_done'))
        if self.file_tree.topLevelItemCount() > 0:
            self.file_tree.setCurrentItem(self.file_tree.topLevelItem(0))

    def _on_batch_done(self, results, stats):
        self.results = results
        self.stats = stats
        self._update_stats()
        self._reset_state()
        self.progress_label.setText(f"Complete: {stats.get('total_files',0)} files")

    def _on_error(self, err):
        self._reset_state()
        self.status_label.setText(self.tr('status_error'))
        self.progress_label.setText(self.tr('status_error'))
        self.raw_output.setPlainText(err)
        self.tabs.setCurrentWidget(self.tab_raw)

    def _reset_state(self):
        self.btn_run.setEnabled(True)
        self.btn_stop.setVisible(False)
        self.progress_bar.setVisible(False)

    def _add_file_item(self, r):
        item = QTreeWidgetItem()
        fp = r.get('file', '')
        item.setText(0, Path(fp).name)
        item.setToolTip(0, fp)
        item.setText(1, r.get('format_info', {}).get('category', '?').capitalize())
        sus = r.get('overall_suspicious', False)
        conf = r.get('overall_confidence', 0.0)
        errs = r.get('errors', [])
        if errs:
            item.setText(2, self.tr('error')); item.setForeground(2, QColor('#d00000'))
        elif sus:
            item.setText(2, self.tr('suspicious')); item.setForeground(2, QColor('#d00000'))
        else:
            item.setText(2, self.tr('clean')); item.setForeground(2, QColor('#2d6a4f'))
        item.setText(3, f"{conf:.0%}")
        item.setForeground(3, QColor('#d00000') if conf > 0.5 else QColor('#e85d04') if conf > 0.3 else QColor('#2d6a4f'))
        item.setData(0, Qt.ItemDataRole.UserRole, len(self.results) - 1)
        self.file_tree.addTopLevelItem(item)

    def _update_stats(self):
        t = len(self.results)
        s = sum(1 for r in self.results if r.get('overall_suspicious', False))
        e = sum(len(r.get('extracted_messages', [])) for r in self.results)
        self.lbl_total.setText(f"Total: {t}")
        self.lbl_suspicious.setText(f"Suspicious: {s}")
        self.lbl_clean.setText(f"Clean: {t-s}")
        self.lbl_extracted.setText(f"Extracted: {e}")
        self.files_label.setText(f"{t} files")

    def _filter(self, f):
        for i in range(self.file_tree.topLevelItemCount()):
            item = self.file_tree.topLevelItem(i)
            idx = item.data(0, Qt.ItemDataRole.UserRole)
            if idx is None or idx >= len(self.results):
                continue
            r = self.results[idx]
            show = True
            if f == 'Suspicious':
                show = r.get('overall_suspicious', False)
            elif f == 'Images':
                show = r.get('format_info', {}).get('category') == 'image'
            elif f == 'Audio':
                show = r.get('format_info', {}).get('category') == 'audio'
            elif f == 'Text':
                show = r.get('format_info', {}).get('category') == 'text'
            elif f == 'Errors':
                show = bool(r.get('errors'))
            item.setHidden(not show)

    def _on_select(self, current, prev):
        if current is None:
            return
        idx = current.data(0, Qt.ItemDataRole.UserRole)
        if idx is None or idx >= len(self.results):
            return
        r = self.results[idx]
        self.current_file_idx = idx
        self._show_results(r)
        self._show_extracted(r)
        self._show_metadata(r)
        self._show_raw(r)
        self._update_tools_tab(r)
        self._show_simple_report()

    def _show_results(self, r):
        self.results_tree.clear()
        for name, a in r.get('analysis', {}).items():
            if not isinstance(a, dict):
                continue
            top = QTreeWidgetItem()
            top.setText(0, a.get('method', name))
            sus = a.get('suspicious', False)
            conf = a.get('confidence', 0)
            top.setText(1, "FLAGGED" if sus else "OK")
            top.setForeground(1, QColor('#d00000') if sus else QColor('#2d6a4f'))
            top.setText(2, f"{conf:.0%}")
            top.setForeground(2, QColor('#d00000') if conf > 0.5 else QColor('#2d6a4f'))
            details = a.get('details', {})
            parts = []
            for k, v in details.items():
                if k in ('method', 'suspicious', 'confidence'):
                    continue
                if isinstance(v, (str, int, float, bool)):
                    parts.append(f"{k}={str(v)[:40]}")
                elif isinstance(v, dict):
                    parts.append(f"{k}: dict({len(v)})")
                elif isinstance(v, list):
                    parts.append(f"{k}: list({len(v)})")
            top.setText(3, "; ".join(parts[:4])[:120])
            self.results_tree.addTopLevelItem(top)

    def _show_extracted(self, r):
        self.extracted_table.setRowCount(0)
        for m in r.get('extracted_messages', []):
            row = self.extracted_table.rowCount()
            self.extracted_table.insertRow(row)
            self.extracted_table.setItem(row, 0, QTableWidgetItem(m.get('method', '?')))
            data = m.get('data', '')
            if isinstance(data, bytes):
                try: data = data.decode('utf-8', errors='replace')
                except: data = data.hex()
            self.extracted_table.setItem(row, 1, QTableWidgetItem(str(data)[:200]))
            sz = m.get('raw_size', 0)
            self.extracted_table.setItem(row, 2, QTableWidgetItem(f"{sz/1024:.1f}KB" if sz > 1024 else f"{sz}B"))
            self.extracted_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, m)

    def _view_full(self):
        row = self.extracted_table.currentRow()
        if row < 0: return
        m = self.extracted_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        if m:
            data = m.get('data', '')
            if isinstance(data, bytes):
                try: data = data.decode('utf-8', errors='replace')
                except: data = data.hex()
            QMessageBox.information(self, f"Extracted: {m.get('method','?')}", str(data)[:5000])

    def _update_tools_tab(self, r):
        # Clear previous
        while self.tools_grid.count():
            w = self.tools_grid.takeAt(0).widget()
            if w: w.deleteLater()
        self.tool_output.clear()

        fmt = r.get('format_info', {})
        cat = fmt.get('category', 'unknown')
        ext = fmt.get('format', 'default')

        # Get compatible tools for this file
        tool_map = TOOLS_BY_FORMAT.get(cat, TOOLS_BY_FORMAT['unknown'])
        compatible = set(tool_map.get(ext, tool_map.get('default', [])))

        # ALL available tools
        all_tools = ['lsb', 'frequency', 'fourier', 'chi_square', 'statistical',
                     'bit_planes', 'zsteg', 'steghide', 'outguess', 'exiftool',
                     'binwalk', 'foremost', 'strings', 'echo', 'bruteforce']

        row, col = 0, 0
        for tool in all_tools:
            label = TOOL_LABELS.get(tool, tool)
            is_compatible = tool in compatible

            btn = QPushButton(f"{label}")
            if is_compatible:
                btn.setObjectName("tool_run")
                btn.setToolTip(f"Click to run {label} on this file")
                btn.clicked.connect(lambda checked, t=tool: self._run_tool(t))
            else:
                btn.setObjectName("tool_disabled")
                btn.setEnabled(False)
                btn.setToolTip(f"{label} is not compatible with this file type ({ext})")

            self.tools_grid.addWidget(btn, row, col)
            col += 1
            if col >= 4:
                col = 0
                row += 1

    def _run_tool(self, tool_name):
        if self.current_file_idx < 0 or self.current_file_idx >= len(self.results):
            return
        fp = self.results[self.current_file_idx].get('file', '')
        if not fp:
            return

        self.tool_output.appendPlainText(f"--- Running {TOOL_LABELS.get(tool_name, tool_name)} on {Path(fp).name} ---")

        w = ToolWorker(tool_name, fp)
        w.finished.connect(self._on_tool_done)
        w.error.connect(self._on_tool_error)
        self.tool_workers[tool_name] = w
        w.start()

    def _on_tool_done(self, tool_name, result):
        self.tool_output.appendPlainText(f"\n[{tool_name}] Suspicious: {result.get('suspicious', False)}")
        self.tool_output.appendPlainText(f"[{tool_name}] Confidence: {result.get('confidence', 0):.0%}")
        details = result.get('details', {})
        for k, v in details.items():
            if isinstance(v, (str, int, float, bool)):
                self.tool_output.appendPlainText(f"  {k}: {str(v)[:100]}")
            elif isinstance(v, dict):
                self.tool_output.appendPlainText(f"  {k}: {json.dumps(v, indent=None, default=str)[:200]}")
            elif isinstance(v, list):
                self.tool_output.appendPlainText(f"  {k}: [{len(v)} items]")
        if result.get('extracted_data'):
            data = result['extracted_data']
            if isinstance(data, bytes):
                data = data.hex()[:200]
            self.tool_output.appendPlainText(f"  extracted: {str(data)[:200]}")
        if result.get('error'):
            self.tool_output.appendPlainText(f"  ERROR: {result['error']}")
        self.tool_output.appendPlainText("")

    def _on_tool_error(self, tool_name, err):
        self.tool_output.appendPlainText(f"\n[{tool_name}] ERROR:\n{err[:500]}\n")

    def _show_metadata(self, r):
        self.metadata_tree.clear()
        for sec, data in [('File', r.get('metadata',{})), ('Format', r.get('format_info',{})),
                          ('Hashes', r.get('hashes',{})), ('Image', r.get('image_metadata',{})),
                          ('Audio', r.get('audio_metadata',{}))]:
            if not data or not isinstance(data, dict):
                continue
            top = QTreeWidgetItem()
            top.setText(0, sec)
            top.setForeground(0, QColor('#0077b6'))
            for k, v in data.items():
                c = QTreeWidgetItem()
                c.setText(0, str(k))
                c.setText(1, str(v)[:300])
                top.addChild(c)
            self.metadata_tree.addTopLevelItem(top)
            top.setExpanded(True)

    def _show_raw(self, r):
        try:
            def safe(o):
                if isinstance(o, bytes): return o.hex()[:200]
                if hasattr(o, 'tolist'): return str(o)[:200]
                return o
            self.raw_output.setPlainText(json.dumps(r, indent=2, default=safe))
        except Exception as e:
            self.raw_output.setPlainText(f"Error: {e}")

    def _show_simple_report(self):
        if self.current_file_idx < 0:
            return
        r = self.results[self.current_file_idx]
        name = Path(r.get('file', '?')).name
        sus = r.get('overall_suspicious', False)
        conf = r.get('overall_confidence', 0)
        cat = r.get('format_info', {}).get('category', '?')

        html = f"""<h2>Simple Analysis Summary</h2>
<h3>File: {name}</h3>
<table style="border-collapse:collapse; width:100%;">
<tr><td style="padding:4px 8px; border:1px solid #ddd;"><b>Type</b></td><td style="padding:4px 8px; border:1px solid #ddd;">{cat.capitalize()}</td></tr>
<tr><td style="padding:4px 8px; border:1px solid #ddd;"><b>Status</b></td><td style="padding:4px 8px; border:1px solid #ddd; color:{'#d00000' if sus else '#2d6a4f'}; font-weight:bold;">{'SUSPICIOUS - Hidden data likely present' if sus else 'CLEAN - No hidden data detected'}</td></tr>
<tr><td style="padding:4px 8px; border:1px solid #ddd;"><b>Confidence</b></td><td style="padding:4px 8px; border:1px solid #ddd;">{conf:.0%}</td></tr>
<tr><td style="padding:4px 8px; border:1px solid #ddd;"><b>Entropy</b></td><td style="padding:4px 8px; border:1px solid #ddd;">{r.get('file_entropy', 0):.4f} / 8.0</td></tr>
<tr><td style="padding:4px 8px; border:1px solid #ddd;"><b>Extracted messages</b></td><td style="padding:4px 8px; border:1px solid #ddd;">{len(r.get('extracted_messages', []))}</td></tr>
</table>
<h3>What does this mean?</h3>"""

        if sus:
            html += """<p style="color:#d00000; font-weight:bold;">
            This file shows signs that someone may have hidden secret information inside it.
            Multiple analysis tools detected unusual patterns that don't occur naturally.
            The data was likely embedded using steganography techniques.</p>"""
            flags = [a.get('method',n) for n,a in r.get('analysis',{}).items()
                     if isinstance(a,dict) and a.get('suspicious')]
            if flags:
                html += f"<p>Tools that flagged this file: <b>{', '.join(flags)}</b></p>"
            msgs = r.get('extracted_messages', [])
            if msgs:
                html += "<p>The following hidden data was recovered:</p><ul>"
                for m in msgs[:5]:
                    html += f"<li><b>{m.get('method','?')}</b>: {str(m.get('data',''))[:100]}...</li>"
                html += "</ul>"
        else:
            html += """<p style="color:#2d6a4f;">
            This file appears to be a normal, unmodified file. No hidden data was detected.
            The statistical patterns and file structure look consistent with a clean file.</p>"""

        self.report_view.setHtml(html)

    def _show_tech_report(self):
        if self.current_file_idx < 0:
            return
        r = self.results[self.current_file_idx]
        html = "<h2>Technical Analysis Report</h2>"
        html += f"<h3>{Path(r.get('file','?')).name}</h3>"

        for name, a in r.get('analysis', {}).items():
            if not isinstance(a, dict):
                continue
            sus = a.get('suspicious', False)
            conf = a.get('confidence', 0)
            color = '#d00000' if sus else '#2d6a4f'
            html += f"""<div style="margin:8px 0; padding:8px; border:1px solid #ddd; border-radius:4px; border-left:4px solid {color};">
            <b>{a.get('method', name)}</b> — <span style="color:{color}; font-weight:bold;">{'FLAGGED' if sus else 'OK'}</span> (conf: {conf:.0%})<br>
            <table style="margin-top:4px; font-size:12px;">"""
            for k, v in a.get('details', {}).items():
                if k in ('method', 'suspicious', 'confidence'):
                    continue
                val = str(v)[:150]
                html += f"<tr><td style='padding:2px 8px; color:#666;'>{k}</td><td>{val}</td></tr>"
            html += "</table></div>"

        hashes = r.get('hashes', {})
        if hashes:
            html += "<h3>File Hashes</h3><table>"
            for k, v in hashes.items():
                html += f"<tr><td style='padding:2px 8px;'><b>{k.upper()}</b></td><td><code>{v}</code></td></tr>"
            html += "</table>"

        self.report_view.setHtml(html)

    def _show_forensic_report(self):
        if self.current_file_idx < 0:
            return
        r = self.results[self.current_file_idx]
        html = "<h2>Full Forensic Report</h2>"
        html += f"<h3>File: {Path(r.get('file','?')).name}</h3>"
        html += "<p>This report combines all analysis results into a comprehensive forensic summary.</p>"

        html += "<h3>1. Executive Summary</h3>"
        sus = r.get('overall_suspicious', False)
        conf = r.get('overall_confidence', 0)
        html += f"<p><b>Verdict:</b> <span style='color:{'#d00000' if sus else '#2d6a4f'}; font-weight:bold;'>{'SUSPICIOUS' if sus else 'CLEAN'}</span> (confidence: {conf:.0%})</p>"

        html += "<h3>2. Chain of Custody</h3>"
        html += f"<p>SHA-256: <code>{r.get('hashes',{}).get('sha256','N/A')}</code></p>"
        html += f"<p>MD5: <code>{r.get('hashes',{}).get('md5','N/A')}</code></p>"

        html += "<h3>3. Detection Results</h3>"
        for name, a in r.get('analysis', {}).items():
            if isinstance(a, dict):
                sus2 = a.get('suspicious', False)
                html += f"<p>{'🔴' if sus2 else '🟢'} <b>{a.get('method',name)}</b>: {'FLAGGED' if sus2 else 'OK'} ({a.get('confidence',0):.0%})</p>"

        html += "<h3>4. Extracted Data</h3>"
        msgs = r.get('extracted_messages', [])
        if msgs:
            for m in msgs:
                html += f"<p><b>{m.get('method','?')}</b>: {str(m.get('data',''))[:200]}</p>"
        else:
            html += "<p>No data extracted.</p>"

        html += "<h3>5. Conclusions</h3>"
        if sus:
            html += "<p>Multiple indicators point to the presence of steganographic data. Recommend further investigation.</p>"
        else:
            html += "<p>No conclusive evidence of steganography found. File appears clean.</p>"

        self.report_view.setHtml(html)

    def _clear(self):
        self.results = []
        self.stats = {}
        self.file_tree.clear()
        self.results_tree.clear()
        self.extracted_table.setRowCount(0)
        self.metadata_tree.clear()
        self.raw_output.clear()
        self.report_view.clear()
        self.tool_output.clear()
        while self.tools_grid.count():
            w = self.tools_grid.takeAt(0).widget()
            if w: w.deleteLater()
        self._update_stats()
        self.progress_label.setText("")

    def _export(self):
        if not self.results:
            QMessageBox.information(self, "Export", "No results.")
            return
        fp, _ = QFileDialog.getSaveFileName(self, "Export", "results.json", "JSON (*.json)")
        if fp:
            try:
                with open(fp, 'w') as f:
                    json.dump({'results': self.results, 'stats': self.stats}, f, indent=2, default=str)
                QMessageBox.information(self, "Export", f"Saved to {fp}")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def closeEvent(self, e):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(2000)
        for w in self.tool_workers.values():
            if w.isRunning():
                w.wait(2000)
        e.accept()
