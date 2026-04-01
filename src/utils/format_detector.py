import os
import struct
import hashlib
from pathlib import Path
from typing import Optional, Tuple


MAGIC_BYTES = {
    b'\x89PNG': ('png', 'image'),
    b'\xff\xd8\xff': ('jpg', 'image'),
    b'BM': ('bmp', 'image'),
    b'GIF8': ('gif', 'image'),
    b'II\x2a\x00': ('tiff_le', 'image'),
    b'MM\x00\x2a': ('tiff_be', 'image'),
    b'RIFF': ('webp_wav', 'multi'),
    b'\x00\x00\x01\x00': ('ico', 'image'),
    b'P6': ('ppm', 'image'),
    b'P5': ('pgm', 'image'),
    b'P4': ('pbm', 'image'),
    b'ftypheic': ('heic', 'image'),
    b'ftypheix': ('heic', 'image'),
    b'ftypmif1': ('heif', 'image'),
    b'ftypavif': ('avif', 'image'),
    b'\xff\xd8\xff\xe0': ('jpeg', 'image'),
    b'\xff\xd8\xff\xe1': ('jpeg', 'image'),
    b'\xff\xd8\xff\xe8': ('jpeg', 'image'),
    b'FORM': ('iff', 'image'),
    b'RIFF....AVI': ('avi', 'video'),
    b'\x1aE\xdf\xa3': ('mkv_webm', 'video'),
    b'RIFF....WAVE': ('wav', 'audio'),
    b'fLaC': ('flac', 'audio'),
    b'OggS': ('ogg', 'audio'),
    b'ID3': ('mp3', 'audio'),
    b'\xff\xfb': ('mp3', 'audio'),
    b'\xff\xf3': ('mp3', 'audio'),
    b'\xff\xf2': ('mp3', 'audio'),
    b'FORM....AIFF': ('aiff', 'audio'),
    b'.snd': ('au', 'audio'),
    b'fLaC': ('flac', 'audio'),
    b'PK': ('zip', 'archive'),
    b'\x1f\x8b': ('gz', 'archive'),
    b'BZh': ('bz2', 'archive'),
    b'\xfd7zXZ\x00': ('xz', 'archive'),
    b'7z\xbc\xaf\x27\x1c': ('7z', 'archive'),
    b'Rar!\x1a\x07': ('rar', 'archive'),
    b'\x7fELF': ('elf', 'executable'),
    b'MZ': ('exe', 'executable'),
    b'\xca\xfe\xba\xbe': ('class', 'executable'),
    b'#!': ('script', 'text'),
}


def detect_format_by_magic(filepath: str) -> Tuple[str, str]:
    try:
        with open(filepath, 'rb') as f:
            header = f.read(64)
    except Exception:
        return 'unknown', 'unknown'
    
    for magic, (fmt, category) in MAGIC_BYTES.items():
        if header[:len(magic)] == magic:
            if fmt == 'webp_wav':
                if b'WEBP' in header[:20]:
                    return 'webp', 'image'
                elif b'WAVE' in header[:20]:
                    return 'wav', 'audio'
                elif b'AVI' in header[:20]:
                    return 'avi', 'video'
                return 'riff', 'unknown'
            return fmt, category
    
    return 'unknown', 'unknown'


def detect_format_by_extension(filepath: str) -> Tuple[str, str]:
    from .file_utils import (
        IMAGE_EXTENSIONS, AUDIO_EXTENSIONS, VIDEO_EXTENSIONS,
        TEXT_EXTENSIONS, ARCHIVE_EXTENSIONS, EXECUTABLE_EXTENSIONS,
        get_file_extension
    )
    
    ext = get_file_extension(filepath)
    
    if ext in IMAGE_EXTENSIONS:
        return ext.lstrip('.'), 'image'
    elif ext in AUDIO_EXTENSIONS:
        return ext.lstrip('.'), 'audio'
    elif ext in VIDEO_EXTENSIONS:
        return ext.lstrip('.'), 'video'
    elif ext in TEXT_EXTENSIONS:
        return ext.lstrip('.'), 'text'
    elif ext in ARCHIVE_EXTENSIONS:
        return ext.lstrip('.'), 'archive'
    elif ext in EXECUTABLE_EXTENSIONS:
        return ext.lstrip('.'), 'executable'
    
    return 'unknown', 'unknown'


def detect_file_format(filepath: str) -> dict:
    magic_fmt, magic_cat = detect_format_by_magic(filepath)
    ext_fmt, ext_cat = detect_format_by_extension(filepath)
    
    if magic_cat != 'unknown':
        final_format = magic_fmt
        final_category = magic_cat
    elif ext_cat != 'unknown':
        final_format = ext_fmt
        final_category = ext_cat
    else:
        final_format = 'unknown'
        final_category = 'unknown'
    
    mismatch = False
    if magic_cat != 'unknown' and ext_cat != 'unknown':
        if magic_cat != ext_cat:
            mismatch = True
    
    return {
        'format': final_format,
        'category': final_category,
        'magic_format': magic_fmt,
        'magic_category': magic_cat,
        'extension_format': ext_fmt,
        'extension_category': ext_cat,
        'extension_mismatch': mismatch,
    }


def compute_file_hashes(filepath: str) -> dict:
    md5 = hashlib.md5()
    sha1 = hashlib.sha1()
    sha256 = hashlib.sha256()
    
    with open(filepath, 'rb') as f:
        while chunk := f.read(8192):
            md5.update(chunk)
            sha1.update(chunk)
            sha256.update(chunk)
    
    return {
        'md5': md5.hexdigest(),
        'sha1': sha1.hexdigest(),
        'sha256': sha256.hexdigest(),
    }


def extract_embedded_files(filepath: str) -> list:
    results = []
    
    try:
        with open(filepath, 'rb') as f:
            data = f.read()
    except Exception:
        return results
    
    signatures = {
        b'\xff\xd8\xff': ('JPEG', 'image'),
        b'\x89PNG': ('PNG', 'image'),
        b'BM': ('BMP', 'image'),
        b'GIF87a': ('GIF', 'image'),
        b'GIF89a': ('GIF', 'image'),
        b'PK\x03\x04': ('ZIP', 'archive'),
        b'\x1f\x8b': ('GZIP', 'archive'),
        b'Rar!\x1a\x07': ('RAR', 'archive'),
        b'\x7fELF': ('ELF', 'executable'),
        b'MZ': ('PE', 'executable'),
        b'#!': ('Script', 'text'),
    }
    
    for sig, (name, cat) in signatures.items():
        start = 0
        while True:
            pos = data.find(sig, start)
            if pos == -1:
                break
            if pos > 0:
                results.append({
                    'offset': pos,
                    'format': name,
                    'category': cat,
                    'hex_offset': hex(pos),
                    'signature': sig.hex(),
                })
            start = pos + 1
    
    return results
