# Virus scan with Microsoft Defender

Seafile Pro can use Microsoft Defender for Endpoint on the Linux host for [background virus scans](virus_scan.md).

## Set up the Linux host

Install and onboard [Microsoft Defender for Endpoint on Linux](https://learn.microsoft.com/en-us/defender-endpoint/mde-linux-prerequisites), then check `mdatp health`. Download [defender_scand.py](../repo/docker/pro/defender/defender_scand.py) on the host.

```sh
wget https://manual.seafile.com/14.0/repo/docker/pro/defender/defender_scand.py
```

Use Python 3.8 or later and an account that can run `mdatp` scans. Generate a token and set `MDE_SCAN_HOST` to a private IPv4 address on the host that the Seafile container can reach.

```sh
export MDE_SCAN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
export MDE_SCAN_HOST="<host private IPv4 address>"
```

Save the token for Docker Compose and reuse it when restarting the service.

Before starting the service, run `LC_ALL=C mdatp scan custom --path /path/to/test-file` for a known-clean file and for a file your Defender policy skips. Confirm Defender counts the clean file as scanned and reports the other file as skipped or unscanned. Then start the service from the same shell.

```sh
install -d -m 0700 "$HOME/mde-spool"
python3 defender_scand.py --bind "$MDE_SCAN_HOST" \
    --spool-dir "$HOME/mde-spool" --accept-clean
```

Keep the service running. The connection carries file contents and the token over plain HTTP. Restrict access to port `8080` to your Seafile deployment on a trusted private network.

## Configure the Seafile container

In the directory containing `seafile-server.yml`, download [scan.py](../repo/docker/pro/defender/scan.py).

```sh
wget https://manual.seafile.com/14.0/repo/docker/pro/defender/scan.py
```

In the Compose `.env` file, set `MDE_SCAN_HOST` and `MDE_SCAN_TOKEN` to the same values used on the host. Add the volume and environment entries to the existing `seafile` service in `seafile-server.yml`.

```yaml
services:
  seafile:
    volumes:
      - ./scan.py:/opt/av/scan.py:ro
    environment:
      - MDE_SCAN_URL=http://${MDE_SCAN_HOST}:8080/scan
      - MDE_SCAN_TOKEN=${MDE_SCAN_TOKEN}
```

Apply the Compose changes with `docker compose up -d seafile`.

## Test and enable scanning

Test the setup from the Compose directory. Replace `/path/to/test-file` with the path to a test file inside the Seafile container.

```sh
docker compose exec seafile /usr/bin/python3 /opt/av/scan.py /path/to/test-file
echo $?
```

Expect `0` for a known-clean file, `1` for a detected EICAR test file, and `2` for a skipped or failed scan. Repeat the checks after Defender updates or policy changes.

Once the checks pass, update the `[virus_scan]` section in `seafile.conf`. The service scans one file at a time and accepts files up to 20 MiB by default.

```ini
[virus_scan]
scan_command = /usr/bin/python3 /opt/av/scan.py
virus_code = 1
nonvirus_code = 0
scan_size_limit = 20
threads = 1
```

Restart Seafile with `docker compose restart seafile`, then [trigger a scan](virus_scan.md#virus-scan) from inside the container and check `virus_scan.log`.
