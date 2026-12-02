"""Local model credentials encrypted for the current Windows user with DPAPI."""
import ctypes
import json
import os
import tempfile
from pathlib import Path
from ctypes import wintypes

FILE = Path(__file__).resolve().parents[1] / 'data' / 'model-credentials.dpapi'
KEY_NAMES = {'nvidia': 'NVIDIA_API_KEY', 'groq': 'GROQ_API_KEY', 'gemini': 'GEMINI_API_KEY'}


def _crypt(data: bytes, decrypt=False) -> bytes:
    if os.name != 'nt':
        raise OSError('Encrypted key storage requires Windows. Configure an environment variable on other systems.')
    class Blob(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_ubyte))]
    buf = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    output = Blob()
    crypt32 = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    if decrypt:
        fn = crypt32.CryptUnprotectData
        fn.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                       ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
        args = (ctypes.byref(source), None, None, None, None, 1, ctypes.byref(output))
    else:
        fn = crypt32.CryptProtectData
        fn.argtypes = [ctypes.POINTER(Blob), wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p,
                       ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
        args = (ctypes.byref(source), 'WeatherGPT model connection', None, None, None, 1, ctypes.byref(output))
    fn.restype = wintypes.BOOL
    if not fn(*args):
        raise OSError('Windows could not access encrypted model credentials.')
    try:
        return ctypes.string_at(output.data, output.size)
    finally:
        kernel32.LocalFree(output.data)


def save(provider, model, key):
    path = FILE
    if provider not in KEY_NAMES:
        raise ValueError('Unsupported credential provider.')
    encoded = _crypt(json.dumps({'provider': provider, 'model': model, 'key': key}).encode())
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(encoded)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def restore():
    if not FILE.exists():
        return False
    value = json.loads(_crypt(FILE.read_bytes(), decrypt=True))
    provider = value['provider']
    if provider not in KEY_NAMES or not isinstance(value.get('key'), str):
        raise ValueError('Saved model credentials are invalid.')
    os.environ[KEY_NAMES[provider]] = value['key']
    os.environ['MODEL_PROVIDER'] = provider
    if provider == 'gemini':
        os.environ['GEMINI_MODEL'] = value['model']
    return True


def clear():
    FILE.unlink(missing_ok=True)
    for key_name in KEY_NAMES.values():
        os.environ.pop(key_name, None)
