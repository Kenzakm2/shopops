import json
import os
import uuid
import boto3
from datetime import datetime, timezone

dynamodb = boto3.resource("dynamodb")
s3 = boto3.client("s3")

TABLE_NAME = os.environ["TABLE_NAME"]
BUCKET = os.environ["BUCKET"]


def handler(event, context):
    print("Received event:", json.dumps(event))

    table = dynamodb.Table(TABLE_NAME)

    for record in event.get("Records", []):
        message = record.get("Sns", {}).get("Message", "{}")

        try:
            alarm_data = json.loads(message)
        except json.JSONDecodeError:
            alarm_data = {"message": message}

        incident_id = str(uuid.uuid4())
        timestamp = datetime.now(timezone.utc).isoformat()

        incident = {
            "id": incident_id,
            "incident_id": incident_id,
            "timestamp": timestamp,
            "alarm_name": alarm_data.get("AlarmName", "Unknown alarm"),
            "state": alarm_data.get("NewStateValue", "Unknown"),
            "reason": alarm_data.get("NewStateReason", "No reason provided"),
            "details": alarm_data
        }

        table.put_item(Item=incident)

        report_key = f"incidents/{incident_id}.json"

        s3.put_object(
            Bucket=BUCKET,
            Key=report_key,
            Body=json.dumps(incident, indent=2, default=str),
            ContentType="application/json"
        )

        print(f"Incident saved: {incident_id}")

    return {
        "statusCode": 200,
        "body": json.dumps({"message": "Incident processed successfully"})
    }
