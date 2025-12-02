import json
import boto3
from urllib.request import urlopen  # built-in in Lambda

s3 = boto3.client("s3")

BUCKET = "sogibucket-demo"      # 👈 change this
PREFIX = "raw/nyc"          # 👈 change if you like
BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"


def download_one_month(year: int, month: int, taxi_type: str = "yellow"):
    """
    Download one month of NYC taxi data from TLC and upload directly to S3.
    """
    month_str = f"{month:02d}"
    filename = f"{taxi_type}_tripdata_{year}-{month_str}.parquet"
    url = f"{BASE_URL}/{filename}"
    s3_key = f"{PREFIX}/year={year}/month={month_str}/{filename}"

    print(f"Downloading {url}")
    print(f"Uploading to s3://{BUCKET}/{s3_key}")

    # Stream the HTTP response directly into S3, no local disk
    with urlopen(url) as response:
        s3.upload_fileobj(response, BUCKET, s3_key)

    return {
        "year": year,
        "month": month,
        "taxi_type": taxi_type,
        "s3_key": s3_key,
        "source_url": url,
    }


def lambda_handler(event, context):
    """
    Event formats supported:

    Single month:
    {
      "year": 2022,
      "month": 1,
      "taxi_type": "yellow"
    }

    Multiple months:
    {
      "taxi_type": "yellow",
      "months": [
        { "year": 2022, "month": 1 },
        { "year": 2022, "month": 2 },
        { "year": 2022, "month": 3 }
      ]
    }
    """

    taxi_type = event.get("taxi_type", "yellow")

    # If "months" is provided, use that list
    months = event.get("months")

    # Fallback: single year/month (with defaults)
    if not months:
        year = int(event.get("year", 2022))
        month = int(event.get("month", 1))
        months = [{"year": year, "month": month}]

    # ✅ Make sure results is always defined before the loop
    results = []

    for m in months:
        y = int(m["year"])
        mm = int(m["month"])
        result = download_one_month(y, mm, taxi_type=taxi_type)
        results.append(result)

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "message": "Success",
                "files": results,
            }
        ),
    }
