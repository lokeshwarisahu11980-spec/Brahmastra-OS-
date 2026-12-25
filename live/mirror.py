#!/usr/bin/python3 -I
"""Serve a single request from QEMU slirp over stdin/stdout, no external listener."""
import re, shutil, signal, sys
from pathlib import Path
signal.alarm(100)
root = Path(__file__).resolve().parents[1]/'scratch/os/mirror'
line = sys.stdin.buffer.readline(1024)
match = re.fullmatch(rb'GET /((?:main|community)/x86_64/(?:APKINDEX\.tar\.gz|[A-Za-z0-9_+.-]+\.apk)) HTTP/1\.[01]\r?\n',line)
for _ in range(64):
    if not sys.stdin.buffer.readline(4096).strip():
        break
path = root / match[1].decode() if match else None
out=sys.stdout.buffer
if path and path.is_file() and path.resolve().is_relative_to(root):
    with path.open('rb') as data:
        out.write(f'HTTP/1.1 200 OK\r\nContent-Length: {path.stat().st_size}\r\nConnection: close\r\n\r\n'.encode())
        shutil.copyfileobj(data,out)
else:
    out.write(b'HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
