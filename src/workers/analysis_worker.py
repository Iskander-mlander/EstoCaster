from PyQt6.QtCore import QThread, pyqtSignal
from typing import List, Dict, Any


class AnalysisWorker(QThread):
    progress = pyqtSignal(int, int, str)
    file_completed = pyqtSignal(dict)
    finished = pyqtSignal(list, dict)
    error = pyqtSignal(str)
    
    def __init__(self, path: str, recursive: bool = True):
        super().__init__()
        self.path = path
        self.recursive = recursive
        self._is_running = True
    
    def run(self):
        try:
            from ..core.analyzer import Analyzer
            
            analyzer = Analyzer()
            
            def on_progress(current, total, filepath):
                if not self._is_running:
                    return
                self.progress.emit(current, total, filepath)
            
            results = analyzer.analyze_path(
                self.path,
                recursive=self.recursive,
                progress_callback=on_progress
            )
            
            for result in results:
                if not self._is_running:
                    break
                self.file_completed.emit(result)
            
            stats = analyzer.get_statistics(results)
            self.finished.emit(results, stats)
            
        except Exception as e:
            self.error.emit(str(e))
    
    def stop(self):
        self._is_running = False


class SingleFileWorker(QThread):
    completed = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, filepath: str):
        super().__init__()
        self.filepath = filepath
    
    def run(self):
        try:
            from ..core.analyzer import Analyzer
            
            analyzer = Analyzer()
            result = analyzer.analyze_file(self.filepath)
            self.completed.emit(result)
            
        except Exception as e:
            self.error.emit(str(e))
