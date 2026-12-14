#!/usr/bin/env python3

import argparse
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time


SCAN_SUMMARY = re.compile(
    r'Scan has finished\n[ \t]*(\d+) file\(s\) scanned\n[ \t]*(\d+) threat\(s\) detected'
)
THREAT = re.compile(
    r'\s*Id: "([0-9a-fA-F-]{36})"\n[ \t]*Name: ([^\n]{1,256})\n'
    r'[ \t]*Type: "[^"\n]+"\n[ \t]*Status: "(?:infected|quarantined|allowed)"'
)
ERROR = {'status': 'error'}


def parse_scan(output, accept_clean):
    # Based on observed CLI text, not a documented result schema. Never infer a
    # verdict from the exit code or from the device-wide protection history.
    output = output.strip()
    # Remove the known MDE progress display and ANSI cursor-control sequence.
    progress = re.compile(
        r'\AScan is running\n[ \t]*0 file\(s\) scanned\n'
        r'[ \t]*0 threat\(s\) detected\r?\n?'
        r'\x1b\[2A\x1b\[2K'
    )
    output = progress.sub('', output, count=1)
    summary = SCAN_SUMMARY.match(output)
    if summary is None or summary[1] != '1':
        return ERROR
    tail = output[summary.end():].strip()
    if summary[2] == '0':
        return {'status': 'clean'} if not tail and accept_clean else ERROR
    heading = 'Threat(s) found\n'
    if not tail.startswith(heading):
        return ERROR
    tail = tail[len(heading):]
    matches = list(THREAT.finditer(tail))
    if (not matches or str(len(matches)) != summary[2]
            or THREAT.sub('', tail).strip()
            or len({m[1].lower() for m in matches}) != len(matches)):
        return ERROR
    threat = matches[0][2].strip().strip('"').strip()
    if not threat or not threat.isprintable():
        return ERROR
    return {'status': 'infected', 'threat': threat}


def run_scan(path, args):
    before = path.stat()
    result = subprocess.run(
        [args.mdatp, 'scan', 'custom', '--path', str(path)],
        stdin=subprocess.DEVNULL, capture_output=True, timeout=args.scan_timeout,
        env={**os.environ, 'LC_ALL': 'C'},
    )
    if result.returncode != 0 or result.stderr.strip():
        logging.warning('mdatp returned %s or wrote to stderr; verdict rejected', result.returncode)
        return ERROR
    verdict = parse_scan(result.stdout.decode('utf-8'), args.accept_clean)
    if verdict['status'] == 'clean':
        after = path.stat()
        for field in ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns'):
            if getattr(before, field) != getattr(after, field):
                return ERROR
    return verdict


class ScanServer(HTTPServer):
    # Serial by design, so this bridge submits at most one scan at a time.
    def get_request(self):
        sock, peer = super().get_request()
        sock.settimeout(self.args.io_timeout)
        return sock, peer


class ScanHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Don't persist request lines, filenames, or authentication material.
        pass

    def reply(self, code, verdict=ERROR):
        self.close_connection = True
        body = json.dumps(verdict).encode('utf-8')
        try:
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Connection', 'close')
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            logging.info('scan client disconnected before reply')

    def do_POST(self):
        if self.path != '/scan':
            return self.reply(404)
        auth = self.headers.get_all('Authorization', [])
        if len(auth) != 1 or not hmac.compare_digest(auth[0].encode('utf-8'), self.server.auth):
            return self.reply(401)
        if self.headers.get('Transfer-Encoding') is not None:
            return self.reply(400)
        if self.headers.get_content_type() != 'application/octet-stream':
            return self.reply(415)
        lengths = self.headers.get_all('Content-Length', [])
        if len(lengths) != 1 or not re.fullmatch(r'[0-9]{1,12}', lengths[0]):
            return self.reply(400)
        remaining = int(lengths[0])
        args = self.server.args
        if remaining > args.max_bytes:
            return self.reply(413)
        try:
            with tempfile.TemporaryDirectory(prefix='scan-', dir=args.spool_dir) as directory:
                path = Path(directory) / 'sample'
                deadline = time.monotonic() + args.upload_timeout
                with path.open('xb') as target:
                    while remaining:
                        budget = deadline - time.monotonic()
                        if budget <= 0:
                            raise TimeoutError('upload expired')
                        self.connection.settimeout(min(budget, args.io_timeout))
                        chunk = self.rfile.read1(min(remaining, 65536))
                        if not chunk:
                            return self.reply(400)
                        target.write(chunk)
                        remaining -= len(chunk)
                self.connection.settimeout(args.io_timeout)
                verdict = run_scan(path, args)
        except TimeoutError:
            logging.warning('scan upload timed out')
            return self.reply(408)
        except subprocess.TimeoutExpired:
            logging.warning('mdatp command timed out')
            return self.reply(504)
        except (OSError, ValueError) as exc:
            logging.warning('scan failed (%s)', type(exc).__name__)
            return self.reply(503)
        if verdict['status'] == 'error':
            logging.warning('mdatp returned no accepted verdict')
            return self.reply(503)
        self.reply(200, verdict)


def positive_int(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError('must be positive')
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bind', required=True, help='private IPv4 address reachable from Docker')
    parser.add_argument('--port', type=positive_int, default=8080)
    parser.add_argument('--spool-dir', required=True, type=Path,
                        help='existing directory owned by the service account, mode 0700')
    parser.add_argument('--mdatp', default='/usr/bin/mdatp', type=Path)
    parser.add_argument('--max-bytes', type=positive_int, default=20 * 1024 * 1024)
    parser.add_argument('--io-timeout', type=positive_int, default=10)
    parser.add_argument('--upload-timeout', type=positive_int, default=30)
    parser.add_argument('--scan-timeout', type=positive_int, default=120)
    parser.add_argument('--accept-clean', action='store_true',
                        help='enable only after validating single-file scan results on this MDE version/policy')
    args = parser.parse_args()
    token = os.environ.pop('MDE_SCAN_TOKEN', '')
    if not token.isascii() or len(token) < 32 or not token.isprintable() or ' ' in token:
        parser.error('set MDE_SCAN_TOKEN to a random ASCII token of at least 32 characters')
    if args.port > 65535:
        parser.error('invalid port')
    args.spool_dir = args.spool_dir.resolve()
    if not args.mdatp.is_absolute() or not os.access(args.mdatp, os.X_OK):
        parser.error('--mdatp must be an absolute path to an executable')
    try:
        info = args.spool_dir.stat()
        if not args.spool_dir.is_dir() or info.st_uid != os.geteuid() or info.st_mode & 0o777 != 0o700:
            parser.error('--spool-dir must be owned by the service account and have mode 0700')
        server = ScanServer((args.bind, args.port), ScanHandler)
    except OSError as exc:
        parser.error(str(exc))
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    with server:
        server.args = args
        server.auth = f'Bearer {token}'.encode('ascii')
        logging.info('MDE scan service listening on %s:%d (clean verdicts %s)',
                     args.bind, args.port, 'enabled' if args.accept_clean else 'disabled')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
