import base64
import hashlib
import string
import re
from typing import Optional, Tuple


def try_decode_raw(data: bytes) -> dict:
    results = {}
    
    if not data:
        return results
    
    try:
        text = data.decode('utf-8')
        if text.isprintable() or all(c in string.printable for c in text[:100]):
            results['utf8'] = text
    except (UnicodeDecodeError, Exception):
        pass
    
    try:
        text = data.decode('ascii')
        if text.isprintable() or all(c in string.printable for c in text[:100]):
            results['ascii'] = text
    except (UnicodeDecodeError, Exception):
        pass
    
    try:
        text = data.decode('latin-1')
        results['latin1'] = text
    except Exception:
        pass
    
    try:
        text = data.decode('utf-16')
        if len(text) > 0:
            results['utf16'] = text
    except (UnicodeDecodeError, Exception):
        pass
    
    try:
        text = data.decode('utf-32')
        if len(text) > 0:
            results['utf32'] = text
    except (UnicodeDecodeError, Exception):
        pass
    
    try:
        decoded = base64.b64decode(data)
        if decoded != data:
            sub_results = try_decode_raw(decoded)
            if sub_results:
                results['base64'] = decoded
                results['base64_decoded'] = sub_results
            else:
                results['base64_raw'] = decoded
    except Exception:
        pass
    
    try:
        decoded = base64.b32decode(data, casefold=True)
        if decoded != data:
            results['base32'] = decoded
    except Exception:
        pass
    
    try:
        decoded = base64.b85decode(data)
        if decoded != data:
            results['base85'] = decoded
    except Exception:
        pass
    
    try:
        hex_str = data.decode('ascii', errors='ignore').strip()
        if len(hex_str) % 2 == 0 and all(c in '0123456789abcdefABCDEF' for c in hex_str) and len(hex_str) > 4:
            decoded = bytes.fromhex(hex_str)
            results['hex'] = decoded
    except Exception:
        pass
    
    try:
        text = data.decode('ascii', errors='ignore')
        if '\\x' in text:
            cleaned = text.replace('\\x', '')
            if all(c in '0123456789abcdefABCDEF' for c in cleaned):
                decoded = bytes.fromhex(cleaned)
                results['escaped_hex'] = decoded
    except Exception:
        pass
    
    try:
        text = data.decode('ascii', errors='ignore')
        if '\\\\' in text or '\\n' in text or '\\t' in text or '\\r' in text:
            try:
                decoded = text.encode('utf-8').decode('unicode_escape').encode('latin-1')
                results['escaped_string'] = decoded
            except Exception:
                pass
    except Exception:
        pass
    
    return results


def detect_encoding(data: bytes) -> list:
    encodings = []
    
    if data[:3] == b'\xef\xbb\xbf':
        encodings.append('UTF-8 BOM')
    elif data[:2] == b'\xff\xfe':
        encodings.append('UTF-16 LE BOM')
    elif data[:2] == b'\xfe\xff':
        encodings.append('UTF-16 BE BOM')
    elif data[:4] == b'\xff\xfe\x00\x00':
        encodings.append('UTF-32 LE BOM')
    elif data[:4] == b'\x00\x00\xfe\xff':
        encodings.append('UTF-32 BE BOM')
    
    if all(b < 128 for b in data[:1000]):
        encodings.append('ASCII')
    
    try:
        data.decode('utf-8')
        encodings.append('UTF-8')
    except UnicodeDecodeError:
        pass
    
    try:
        data.decode('latin-1')
        encodings.append('Latin-1')
    except Exception:
        pass
    
    return encodings


def analyze_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    
    freq = [0] * 256
    for byte in data:
        freq[byte] += 1
    
    length = len(data)
    entropy = 0.0
    
    import math
    for count in freq:
        if count > 0:
            p = count / length
            entropy -= p * math.log2(p)
    
    return entropy


def is_high_entropy(data: bytes, threshold: float = 7.0) -> bool:
    return analyze_entropy(data) > threshold


def detect_compression(data: bytes) -> Optional[str]:
    if data[:2] == b'\x1f\x8b':
        return 'gzip'
    elif data[:3] == b'BZh':
        return 'bzip2'
    elif data[:6] == b'\xfd7zXZ\x00':
        return 'xz'
    elif data[:4] == b'PK\x03\x04':
        return 'zip'
    elif data[:4] == b'Rar!':
        return 'rar'
    elif data[:6] == b'7z\xbc\xaf\x27\x1c':
        return '7z'
    elif data[:4] == b'\x28\xb5\x2f\xfd':
        return 'zstd'
    
    try:
        import zlib
        zlib.decompress(data[:1024], -15)
        return 'deflate'
    except Exception:
        pass
    
    try:
        import zlib
        zlib.decompress(data[:1024], 15)
        return 'zlib'
    except Exception:
        pass
    
    return None


def xor_decrypt(data: bytes, key: bytes) -> bytes:
    result = bytearray(len(data))
    key_len = len(key)
    for i in range(len(data)):
        result[i] = data[i] ^ key[i % key_len]
    return bytes(result)


def try_common_xor_keys(data: bytes) -> dict:
    results = {}
    
    common_keys = [
        b'\x00', b'\xff', b'\x01', b'\x02', b'\x03', b'\x04', b'\x05',
        b'\xaa', b'\x55', b'\xcc', b'\x33', b'\xf0', b'\x0f',
        b'key', b'password', b'secret', b'hidden', b'stego',
    ]
    
    for key in common_keys:
        try:
            decrypted = xor_decrypt(data[:4096], key)
            if all(32 <= b < 127 for b in decrypted[:50]):
                results[key.decode('ascii', errors='replace')] = decrypted
        except Exception:
            continue
    
    return results


def find_text_patterns(data: bytes) -> list:
    patterns = []
    text = data.decode('ascii', errors='ignore')
    
    url_pattern = re.compile(r'https?://[^\s<>"{}|\\^`\[\]]+')
    urls = url_pattern.findall(text)
    if urls:
        patterns.append(('URLs', urls[:10]))
    
    email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
    emails = email_pattern.findall(text)
    if emails:
        patterns.append(('Emails', emails[:10]))
    
    ip_pattern = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
    ips = ip_pattern.findall(text)
    if ips:
        patterns.append(('IP Addresses', ips[:10]))
    
    flag_pattern = re.compile(r'(?:flag|CTF|secret|hidden)\{[^}]+\}', re.IGNORECASE)
    flags = flag_pattern.findall(text)
    if flags:
        patterns.append(('Flags/CTF', flags))
    
    base64_pattern = re.compile(r'[A-Za-z0-9+/]{20,}={0,2}')
    b64_strings = base64_pattern.findall(text)
    if b64_strings:
        patterns.append(('Base64 strings', b64_strings[:5]))
    
    hex_pattern = re.compile(r'(?:0x)?[0-9a-fA-F]{16,}')
    hex_strings = hex_pattern.findall(text)
    if hex_strings:
        patterns.append(('Hex strings', hex_strings[:5]))
    
    return patterns
