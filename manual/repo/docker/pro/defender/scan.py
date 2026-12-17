#!/usr/bin/env python3

import http.client
import json
import math
import os
import stat
import sys
from urllib.parse import urlsplit


MAX_RESPONSE = 8192


class ServiceError(Exception):
    pass


def scan(path):
    url = urlsplit(os.environ['MDE_SCAN_URL'])
    if (url.scheme != 'http' or not url.hostname or url.username is not None
            or url.password is not None or url.path != '/scan' or url.query or url.fragment):
        raise ServiceError('MDE_SCAN_URL must be an HTTP URL ending in /scan')
    token = os.environ['MDE_SCAN_TOKEN']
    if not token.isascii() or len(token) < 32 or not token.isprintable() or ' ' in token:
        raise ValueError('invalid MDE_SCAN_TOKEN')
    timeout = float(os.environ.get('MDE_SCAN_TIMEOUT', '180'))
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError('invalid MDE_SCAN_TIMEOUT')
    client = http.client.HTTPConnection(url.hostname, url.port, timeout=timeout)
    try:
        with open(path, 'rb') as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ValueError('not a regular file')
            client.request('POST', '/scan', body=source, headers={
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/octet-stream',
                'Content-Length': str(info.st_size),
                'Connection': 'close',
            })
            with client.getresponse() as response:
                if response.status != 200:
                    raise ServiceError(f'service returned HTTP {response.status}')
                if response.headers.get_content_type() != 'application/json':
                    raise ServiceError('invalid response content type')
                if response.chunked or response.length is None or not 0 < response.length <= MAX_RESPONSE:
                    raise ServiceError('invalid response length')
                return json.loads(response.read())
    finally:
        client.close()


def main():
    if len(sys.argv) != 2:
        print('Usage: scan.py <file>', file=sys.stderr)
        return 2
    try:
        result = scan(sys.argv[1])
        if isinstance(result, dict):
            if result.get('status') == 'clean':
                return 0
            if result.get('status') == 'infected':
                threat = result.get('threat')
                if isinstance(threat, str) and 0 < len(threat) <= 256 and threat.isprintable():
                    print(f'scan: {threat} FOUND')
                    return 1
        print('MDE scan failed: no recognized verdict', file=sys.stderr)
    except KeyError:
        print('MDE scan failed: configure MDE_SCAN_URL and MDE_SCAN_TOKEN', file=sys.stderr)
    except ServiceError as exc:
        print(f'MDE scan failed: {exc}', file=sys.stderr)
    except (OSError, ValueError, http.client.HTTPException, RecursionError) as exc:
        print(f'MDE scan failed ({type(exc).__name__})', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
