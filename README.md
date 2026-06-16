# Strava Miles Summary

Summarizes physically ridden cycling miles from a Strava bulk data export.

## Usage

```
python strava.py                          # auto-find activities.csv or *.zip in this folder
python strava.py path/to/export.zip
python strava.py path/to/activities.csv
python strava.py path/to/export.zip -v   # verbose: list each counted ride
```

## Getting your Strava export

1. Go to **Settings → My Account → Download or Delete Your Account**
2. Request your archive and wait for the email (can take a few hours)
3. Download the `.zip` and pass it to the script

## Configuration

Edit the constants at the top of `strava.py`:

| Constant | Purpose |
|---|---|
| `START_DATE` | Only count activities on or after this date (`YYYY-MM-DD`) |
| `INCLUDE_TYPES` | Activity types that count toward your total |
| `EXCLUDE_TYPES` | Activity types that are always excluded |

Virtual rides (Zwift, smart trainer) appear as `Virtual Ride` in the export and are excluded by default.

## Output

The summary table shows every activity type found in your export, its ride count, total miles, and whether it was counted. The `TOTAL` line is your physically ridden mileage.

With `-v`, each individual counted ride is printed first (sorted by date) so you can spot-check against your Strava feed.
