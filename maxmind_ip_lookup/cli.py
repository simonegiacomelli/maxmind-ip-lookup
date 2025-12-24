import ipaddress
import sys

import geoip2.database
from geoip2.errors import AddressNotFoundError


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


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python main.py <ip-address>", file=sys.stderr)
        return 1

    ip = sys.argv[1].strip()
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        print(f"Invalid IP address: {ip}", file=sys.stderr)
        return 1

    try:
        info = lookup_ip(ip, "GeoLite2-City.mmdb")
    except FileNotFoundError:
        print("Database file not found: GeoLite2-City.mmdb", file=sys.stderr)
        return 1
    except AddressNotFoundError:
        print(f"No geolocation data found for {ip}", file=sys.stderr)
        return 1
    except geoip2.errors.GeoIP2Error as exc:
        print(f"Lookup failed: {exc}", file=sys.stderr)
        return 1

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
