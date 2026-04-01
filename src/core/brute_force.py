import subprocess
import os
from typing import Dict, Any, Optional, List
from itertools import product
import string


class BruteForceEngine:

    COMMON_PASSWORDS = [
        '', 'password', '123456', '12345678', '1234', 'qwerty',
        'admin', 'letmein', 'welcome', 'monkey', 'dragon',
        'master', 'login', 'abc123', 'starwars', 'iloveyou',
        'sunshine', 'princess', 'football', 'shadow', 'superman',
        'michael', 'trustno1', 'batman', 'access', 'hello',
        'secret', 'clave', 'hidden', 'stego', 'steganography',
        'flag', 'ctf', 'picoctf', 'hackthebox', 'tryhackme',
        'root', 'toor', 'pass', 'test', 'guest', 'user',
        'changeme', 'default', 'qwerty123', 'password1',
        '12345', '1234567', '123456789', '1234567890',
    ]

    def __init__(self):
        from ..detectors.steghide_detector import StegHideDetector
        from ..detectors.outguess_detector import OutguessDetector
        self.steghide = StegHideDetector()
        self.outguess = OutguessDetector()

    def crack_steghide(self, filepath: str,
                       dictionary: List[str] = None,
                       max_attempts: int = 1000) -> Dict[str, Any]:
        result = {
            'tool': 'steghide',
            'success': False,
            'password': None,
            'extracted_data': None,
            'attempts': 0,
            'tested_passwords': [],
        }

        if not self.steghide.is_available:
            result['error'] = 'steghide not available'
            return result

        passwords = dictionary or self.COMMON_PASSWORDS
        if max_attempts:
            passwords = passwords[:max_attempts]

        for pw in passwords:
            result['attempts'] += 1
            result['tested_passwords'].append(pw or '(empty)')

            try:
                extracted = self.steghide.extract_with_passphrase(filepath, pw)
                if extracted and len(extracted) > 0:
                    result['success'] = True
                    result['password'] = pw or '(empty)'
                    result['extracted_data'] = extracted
                    return result
            except Exception:
                continue

        return result

    def crack_outguess(self, filepath: str,
                       dictionary: List[str] = None,
                       max_attempts: int = 1000) -> Dict[str, Any]:
        result = {
            'tool': 'outguess',
            'success': False,
            'password': None,
            'extracted_data': None,
            'attempts': 0,
            'tested_passwords': [],
        }

        if not self.outguess.is_available:
            result['error'] = 'outguess not available'
            return result

        passwords = dictionary or self.COMMON_PASSWORDS
        if max_attempts:
            passwords = passwords[:max_attempts]

        for key in passwords:
            result['attempts'] += 1
            result['tested_passwords'].append(key or '(empty)')

            try:
                extracted = self.outguess.extract_with_key(filepath, key)
                if extracted and len(extracted) > 0:
                    printable = sum(
                        1 for b in extracted[:256]
                        if 32 <= b < 127
                    )
                    if printable / min(len(extracted), 256) > 0.6:
                        result['success'] = True
                        result['password'] = key or '(empty)'
                        result['extracted_data'] = extracted
                        return result
            except Exception:
                continue

        return result

    def crack_all(self, filepath: str,
                  dictionary: List[str] = None,
                  max_attempts: int = 500) -> Dict[str, Any]:
        results = {
            'steghide': {},
            'outguess': {},
            'any_success': False,
        }

        results['steghide'] = self.crack_steghide(
            filepath, dictionary, max_attempts
        )
        if results['steghide'].get('success'):
            results['any_success'] = True
            return results

        results['outguess'] = self.crack_outguess(
            filepath, dictionary, max_attempts
        )
        if results['outguess'].get('success'):
            results['any_success'] = True

        return results

    def generate_context_dictionary(self, filepath: str,
                                     extra_words: List[str] = None) -> List[str]:
        words = list(self.COMMON_PASSWORDS)

        try:
            from ..detectors.strings_extractor import StringsExtractor
            se = StringsExtractor()
            if se.is_available:
                strings = se.get_strings(filepath, min_length=4)
                for s in strings:
                    s_clean = s.strip()
                    if 3 <= len(s_clean) <= 30 and s_clean.isalnum():
                        words.append(s_clean)
                        words.append(s_clean.lower())
                        words.append(s_clean.upper())
        except Exception:
            pass

        if extra_words:
            words.extend(extra_words)

        seen = set()
        unique = []
        for w in words:
            if w not in seen:
                seen.add(w)
                unique.append(w)

        return unique
