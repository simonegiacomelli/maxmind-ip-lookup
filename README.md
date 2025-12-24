## MaxMind IP Lookup

Looks up geolocation data for an IP address using the local `data/GeoLite2-City.mmdb` database.
If the database is missing, it is downloaded and unpacked automatically.

Database source: https://github.com/wp-statistics/GeoLite2-City

### Install dependencies (uv)

```bash
uv sync
```

### Run

```bash
uv run lookup 8.8.8.8
```
