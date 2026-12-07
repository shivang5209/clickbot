"""Deploy the prototype chatbot as a public S3 static website.

Usage (from this folder):
    pip install boto3
    python deploy_s3.py            # create or update the site
    python deploy_s3.py --delete   # remove the bucket and site

Needs AWS credentials (aws configure) that allow s3:* on the bucket.

Bucket name: set S3_BUCKET (env var) to use a fixed bucket, e.g. in GitHub Actions.
If it is not set, a random name is created once and remembered in deploy_outputs.json.
"""
import json
import os
import random
import string
import sys

import boto3
from botocore.exceptions import ClientError

HERE = os.path.dirname(os.path.abspath(__file__))
REGION = os.environ.get("AWS_REGION", "ap-south-1")  # Mumbai
STATE = os.path.join(HERE, "deploy_outputs.json")
FILES = {"index.html": "text/html; charset=utf-8", "faq.js": "application/javascript; charset=utf-8"}

s3 = boto3.client("s3", region_name=REGION)


def load_bucket():
    if os.environ.get("S3_BUCKET"):
        return os.environ["S3_BUCKET"]
    if os.path.exists(STATE):
        with open(STATE) as f:
            return json.load(f).get("bucket")
    return None


def bucket_exists(name):
    try:
        s3.head_bucket(Bucket=name)
        return True
    except ClientError:
        return False


def create_bucket(name=None):
    name = name or "aws-group-chatbot-" + "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    if REGION == "us-east-1":
        s3.create_bucket(Bucket=name)
    else:
        s3.create_bucket(Bucket=name, CreateBucketConfiguration={"LocationConstraint": REGION})
    print("Created bucket:", name)
    s3.put_public_access_block(Bucket=name, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True,
        "BlockPublicPolicy": False, "RestrictPublicBuckets": False})
    s3.put_bucket_policy(Bucket=name, Policy=json.dumps({
        "Version": "2012-10-17",
        "Statement": [{"Sid": "PublicRead", "Effect": "Allow", "Principal": "*",
                       "Action": "s3:GetObject", "Resource": f"arn:aws:s3:::{name}/*"}]}))
    s3.put_bucket_website(Bucket=name, WebsiteConfiguration={"IndexDocument": {"Suffix": "index.html"}})
    with open(STATE, "w") as f:
        json.dump({"bucket": name, "region": REGION}, f, indent=2)
    return name


def upload(bucket):
    for name, ctype in FILES.items():
        s3.upload_file(os.path.join(HERE, name), bucket, name,
                       ExtraArgs={"ContentType": ctype, "CacheControl": "no-cache"})
        print("Uploaded", name)
    url = f"http://{bucket}.s3-website.{REGION}.amazonaws.com"
    if REGION == "us-east-1":
        url = f"http://{bucket}.s3-website-us-east-1.amazonaws.com"
    print("\nLive at (share this link):", url)


def delete(bucket):
    objs = s3.list_objects_v2(Bucket=bucket).get("Contents", [])
    if objs:
        s3.delete_objects(Bucket=bucket, Delete={"Objects": [{"Key": o["Key"]} for o in objs]})
    s3.delete_bucket(Bucket=bucket)
    if os.path.exists(STATE):
        os.remove(STATE)
    print("Deleted bucket:", bucket)


def main():
    bucket = load_bucket()
    try:
        if "--delete" in sys.argv:
            if bucket:
                delete(bucket)
            else:
                print("Nothing to delete (no deploy_outputs.json).")
            return
        if not bucket:
            bucket = create_bucket()
        elif not bucket_exists(bucket):
            bucket = create_bucket(bucket)
        else:
            print("Updating bucket:", bucket)
        upload(bucket)
    except ClientError as e:
        print("AWS error:", e.response["Error"]["Code"], "-", e.response["Error"]["Message"])
        sys.exit(1)


if __name__ == "__main__":
    main()
