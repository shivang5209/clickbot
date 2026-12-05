"""Remove deployed AWS resources for the FAQ chatbot."""
import json
import os
import boto3
from botocore.exceptions import ClientError

ROOT = os.path.abspath(os.path.dirname(__file__))
REGION = os.environ.get("AWS_REGION", "us-east-1")
FUNCTION_NAME = "faq-chatbot-api"
ROLE_NAME = "faq-chatbot-lambda-role"
API_NAME = "faq-chatbot-http-api"

session = boto3.Session(region_name=REGION)
iam = session.client("iam")
lam = session.client("lambda")
apigw = session.client("apigatewayv2")
s3 = session.client("s3")


def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except ClientError as e:
        print("skip:", e.response["Error"]["Code"])
        return None


def main():
    # load outputs
    out_path = os.path.join(ROOT, "deploy_outputs.json")
    bucket = None
    if os.path.exists(out_path):
        with open(out_path) as f:
            bucket = json.load(f).get("bucket")

    # delete API
    apis = apigw.get_apis()["Items"]
    for a in apis:
        if a["Name"] == API_NAME:
            safe(apigw.delete_api, ApiId=a["ApiId"])
            print("Deleted API", a["ApiId"])

    # delete lambda
    safe(lam.delete_function, FunctionName=FUNCTION_NAME)
    print("Deleted Lambda (if existed)")

    # empty + delete bucket
    if bucket:
        try:
            objs = s3.list_objects_v2(Bucket=bucket).get("Contents", [])
            if objs:
                s3.delete_objects(Bucket=bucket, Delete={"Objects": [{"Key": o["Key"]} for o in objs]})
            s3.delete_bucket(Bucket=bucket)
            print("Deleted bucket", bucket)
        except ClientError as e:
            print("bucket err:", e)

    # detach + delete role
    try:
        iam.detach_role_policy(RoleName=ROLE_NAME,
                              PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole")
    except ClientError:
        pass
    safe(iam.delete_role, RoleName=ROLE_NAME)
    print("Deleted role (if existed)")
    print("Teardown complete.")


if __name__ == "__main__":
    main()