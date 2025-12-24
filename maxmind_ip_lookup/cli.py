import gzip
import ipaddress
import shutil
import socket
import sys
from pathlib import Path
from urllib import error as url_error
from urllib import request as url_request

import geoip2.database
from geoip2.errors import AddressNotFoundError

DB_URL = "https://cdn.jsdelivr.net/npm/geolite2-city/GeoLite2-City.mmdb.gz"
DB_PATH = Path("data") / "GeoLite2-City.mmdb"


def format_field(value: str | None) -> str:
    return value if value else "Unknown"


def lookup_ip(ip: str, db_path: str) -> dict[str, str | float | None]:
    with geoip2.database.Reader(db_path) as reader:
        response = reader.city(ip)

    return {
        "ip": ip,
        "continent": response.continent.name,
        "continent_code": response.continent.code,
        "country": response.country.name,
        "country_code": response.country.iso_code,
        "region": response.subdivisions.most_specific.name,
        "city": response.city.name,
        "latitude": response.location.latitude,
        "longitude": response.location.longitude,
        "time_zone": response.location.time_zone,
        "postal_code": response.postal.code,
    }


def resolve_host(host: str) -> str:
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise RuntimeError(f"Failed to resolve domain: {exc}") from exc

    for family, _, _, _, sockaddr in infos:
        if family == socket.AF_INET:
            return sockaddr[0]
    for family, _, _, _, sockaddr in infos:
        if family == socket.AF_INET6:
            return sockaddr[0]

    raise RuntimeError(f"No IP addresses found for {host}")


def ensure_database(db_path: Path) -> None:
    if db_path.exists():
        return

    db_path.parent.mkdir(parents=True, exist_ok=True)
    gz_path = db_path.with_suffix(db_path.suffix + ".gz")
    try:
        with url_request.urlopen(DB_URL, timeout=30) as response:
            with open(gz_path, "wb") as gz_file:
                shutil.copyfileobj(response, gz_file)
        with gzip.open(gz_path, "rb") as gz_file, open(db_path, "wb") as out_file:
            shutil.copyfileobj(gz_file, out_file)
    except (OSError, url_error.URLError) as exc:
        raise RuntimeError(f"Failed to download database: {exc}") from exc
    finally:
        if gz_path.exists():
            gz_path.unlink()


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python main.py <ip-address-or-domain>", file=sys.stderr)
        return 1

    target = sys.argv[1].strip()
    resolved_from = ""
    try:
        ipaddress.ip_address(target)
        ip = target
    except ValueError:
        try:
            ip = resolve_host(target)
            resolved_from = target
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            return 1

    try:
        ensure_database(DB_PATH)
        info = lookup_ip(ip, str(DB_PATH))
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"Database file not found: {DB_PATH}", file=sys.stderr)
        return 1
    except AddressNotFoundError:
        print(f"No geolocation data found for {ip}", file=sys.stderr)
        return 1
    except geoip2.errors.GeoIP2Error as exc:
        print(f"Lookup failed: {exc}", file=sys.stderr)
        return 1

    if resolved_from:
        print(f"Domain: {resolved_from}")
        print(f"Resolved IP: {info['ip']}")
    else:
        print(f"IP: {info['ip']}")
    print(
        f"Continent: {format_field(info['continent'])} "
        f"({format_field(info['continent_code'])})"
    )
    print(
        f"Country: {format_field(info['country'])} "
        f"({format_field(info['country_code'])})"
    )
    print(f"Region: {format_field(info['region'])}")
    print(f"City: {format_field(info['city'])}")
    if info["latitude"] is not None and info["longitude"] is not None:
        print(f"Coordinates: {info['latitude']}, {info['longitude']}")
    else:
        print("Coordinates: Unknown")
    print(f"Time Zone: {format_field(info['time_zone'])}")
    print(f"Postal Code: {format_field(info['postal_code'])}")
    return 0


def cli() -> None:
    raise SystemExit(main())
