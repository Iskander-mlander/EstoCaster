import os
import mimetypes
from pathlib import Path
from typing import Optional


IMAGE_EXTENSIONS = {
    '.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tiff', '.tif', '.webp',
    '.ico', '.ppm', '.pgm', '.pbm', '.pnm', '.svg', '.eps', '.psd',
    '.raw', '.cr2', '.nef', '.orf', '.sr2', '.arw', '.dng', '.rw2',
    '.raf', '.heic', '.heif', '.avif', '.jxl', '.jp2', '.j2k', '.jpf',
    '.jpx', '.jpm', '.mj2', '.pcx', '.tga', '.dds', '.exr', '.hdr',
    '.pic', '.sgi', '.xbm', '.xpm', '.ras', '.cur', '.dcx', '.fits',
    '.ftx', '.gbr', '.gd', '.imt', '.iptc', '.naa', '.mpo', '.msp',
}

AUDIO_EXTENSIONS = {
    '.wav', '.mp3', '.ogg', '.flac', '.aac', '.wma', '.m4a', '.opus',
    '.aiff', '.aif', '.aifc', '.alac', '.ape', '.mpc', '.mp+', '.mpp',
    '.wv', '.spx', '.gsm', '.dss', '.msv', '.dvf', '.ivs', '.m4b',
    '.m4p', '.m4r', '.3ga', '.amr', '.awb', '.dct', '.msv', '.raw',
    '.pcm', '.au', '.snd', '.caf', '.rf64', '.bwf', '.oga', '.spx',
    '.mid', '.midi', '.kar', '.rmi', '.mxl', '.musicxml', '.sib',
}

VIDEO_EXTENSIONS = {
    '.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v',
    '.mpg', '.mpeg', '.mp2', '.mpe', '.mpv', '.svi', '.3gp', '.3g2',
    '.mxf', '.roq', '.nsv', '.f4v', '.f4p', '.f4a', '.f4b', '.vob',
    '.ogv', '.ogx', '.drc', '.gifv', '.mng', '.qt', '.yuv', '.rm',
    '.rmvb', '.asf', '.amv', '.mts', '.m2ts', '.ts', '.divx',
}

TEXT_EXTENSIONS = {
    '.txt', '.log', '.cfg', '.ini', '.conf', '.xml', '.json', '.yaml',
    '.yml', '.toml', '.md', '.rst', '.csv', '.tsv', '.html', '.htm',
    '.css', '.js', '.py', '.java', '.c', '.cpp', '.h', '.hpp', '.rs',
    '.go', '.rb', '.php', '.sh', '.bash', '.zsh', '.fish', '.bat',
    '.ps1', '.sql', '.r', '.m', '.pl', '.pm', '.lua', '.tcl', '.v',
    '.sv', '.vhd', '.vhdl', '.asm', '.s', '.S', '.tex', '.bib', '.rtf',
}

ARCHIVE_EXTENSIONS = {
    '.zip', '.tar', '.gz', '.bz2', '.xz', '.7z', '.rar', '.zst',
    '.lz', '.lzma', '.tlz', '.cab', '.arj', '.ace', '.uue', '.b64',
    '.hqx', '.bin', '.iso', '.dmg', '.img', '.vhd', '.vmdk', '.qcow2',
}

EXECUTABLE_EXTENSIONS = {
    '.exe', '.dll', '.so', '.dylib', '.elf', '.o', '.a', '.lib',
    '.pyc', '.pyo', '.class', '.jar', '.war', '.ear', '.dex', '.apk',
}


def get_file_extension(filepath: str) -> str:
    return Path(filepath).suffix.lower()


def get_file_size(filepath: str) -> int:
    return os.path.getsize(filepath)


def get_file_mime_type(filepath: str) -> str:
    mime, _ = mimetypes.guess_type(filepath)
    if mime:
        return mime
    try:
        import magic
        return magic.from_file(filepath, mime=True)
    except (ImportError, Exception):
        return 'application/octet-stream'


def get_file_category(filepath: str) -> str:
    ext = get_file_extension(filepath)
    if ext in IMAGE_EXTENSIONS:
        return 'image'
    elif ext in AUDIO_EXTENSIONS:
        return 'audio'
    elif ext in VIDEO_EXTENSIONS:
        return 'video'
    elif ext in TEXT_EXTENSIONS:
        return 'text'
    elif ext in ARCHIVE_EXTENSIONS:
        return 'archive'
    elif ext in EXECUTABLE_EXTENSIONS:
        return 'executable'
    
    mime = get_file_mime_type(filepath)
    if mime.startswith('image/'):
        return 'image'
    elif mime.startswith('audio/'):
        return 'audio'
    elif mime.startswith('video/'):
        return 'video'
    elif mime.startswith('text/'):
        return 'text'
    
    return 'unknown'


def collect_files(path: str, recursive: bool = True) -> list:
    files = []
    path = Path(path)
    
    if path.is_file():
        files.append(str(path))
        return files
    
    if recursive:
        for root, _, filenames in os.walk(path):
            for filename in filenames:
                filepath = os.path.join(root, filename)
                category = get_file_category(filepath)
                if category in ('image', 'audio', 'video', 'text', 'unknown'):
                    files.append(filepath)
    else:
        for item in path.iterdir():
            if item.is_file():
                category = get_file_category(str(item))
                if category in ('image', 'audio', 'video', 'text', 'unknown'):
                    files.append(str(item))
    
    return sorted(files)


def get_file_metadata(filepath: str) -> dict:
    stat = os.stat(filepath)
    return {
        'path': filepath,
        'filename': os.path.basename(filepath),
        'size': stat.st_size,
        'size_human': format_file_size(stat.st_size),
        'extension': get_file_extension(filepath),
        'category': get_file_category(filepath),
        'mime_type': get_file_mime_type(filepath),
        'created': stat.st_ctime,
        'modified': stat.st_mtime,
    }


def format_file_size(size_bytes: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} PB"


def is_suspicious_size(filepath: str, expected_ratio: float = 0.3) -> bool:
    ext = get_file_extension(filepath)
    size = get_file_size(filepath)
    
    if ext in ('.png', '.bmp', '.tiff', '.tif', '.ppm', '.pgm', '.pbm'):
        return size > 10_000_000
    elif ext in ('.jpg', '.jpeg'):
        return size > 5_000_000
    elif ext == '.wav':
        return size > 100_000_000
    
    return False
