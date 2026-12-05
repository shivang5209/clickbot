"""Deploy the FAQ chatbot to AWS (Lambda + HTTP API + S3 static site)."""
import io
import json
import os
import random
import shutil
import string
import sys
import zipfile
import time

import boto3
from botocore.exceptions import ClientError

ROOT = os.path.abspath(os.path.dirname(__file__))
REGION = os.environ.get("AWS_REGION", "us-east-1")
FUNCTION_NAME = "faq-chatbot-api"
ROLE_NAME = "faq-chatbot-lambda-role"
API_NAME = "faq-chatbot-http-api"
BUCKET_PREFIX = "faq-chatbot-frontend"

session = boto3.Session(region_name=REGION)
iam = session.client("iam")
lam = session.client("lambda")
apigw = session.client("apigatewayv2")
s3 = session.client("s3")
sts = session.client("sts")


def log(msg):
    print(msg, flush=True)


def account_id():
    return sts.get_caller_identity()["Account"]


def create_role():
    trust = {
        "Version": "2012-10-17",
        "Statement": [{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"},
                      "Action": "sts:AssumeRole"}],
    }
    try:
        r = iam.create_role(RoleName=ROLE_NAME, AssumeRolePolicyDocument=json.dumps(trust))
        role_arn = r["Role"]["Arn"]
        log(f"Created IAM role: {role_arn}")
    except ClientError as e:
        if e.response["Error"]["Code"] == "EntityAlreadyExists":
            role_arn = iam.get_role(RoleName=ROLE_NAME)["Role"]["Arn"]
            log(f"Reusing IAM role: {role_arn}")
        else:
            raise
    # attach basic execution policy
    try:
        iam.attach_role_policy(RoleName=ROLE_NAME,
                              PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole")
    except ClientError:
        pass
    # wait for propagation
    time.sleep(8)
    return role_arn


def build_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(ROOT, "backend", "lambda_function.py"), "lambda_function.py")
        z.write(os.path.join(ROOT, "core", "matcher.py"), "matcher.py")
        z.write(os.path.join(ROOT, "faq_data.json"), "faq_data.json")
    buf.seek(0)
    return buf.read()


def deploy_lambda(role_arn):
    code = build_zip()
    try:
        lam.get_function(FunctionName=FUNCTION_NAME)
        exists = True
    except ClientError:
        exists = False

    if exists:
        lam.update_function_code(FunctionName=FUNCTION_NAME, ZipFile=code)
        # wait
        waiter = lam.get_waiter("function_updated")
        try:
            waiter.wait(FunctionName=FUNCTION_NAME)
        except Exception:
            time.sleep(5)
        lam.update_function_configuration(FunctionName=FUNCTION_NAME,
                                         Runtime="python3.11",
                                         Handler="lambda_function.lambda_handler",
                                         Timeout=10, MemorySize=256)
        log(f"Updated Lambda function: {FUNCTION_NAME}")
    else:
        lam.create_function(
            FunctionName=FUNCTION_NAME,
            Runtime="python3.11",
            Role=role_arn,
            Handler="lambda_function.lambda_handler",
            Code={"ZipFile": code},
            Timeout=10,
            MemorySize=256,
            Description="Rule-based FAQ chatbot (no LLM)",
        )
        waiter = lam.get_waiter("function_active")
        waiter.wait(FunctionName=FUNCTION_NAME)
        log(f"Created Lambda function: {FUNCTION_NAME}")

    arn = lam.get_function(FunctionName=FUNCTION_NAME)["Configuration"]["FunctionArn"]
    return arn


def create_api(lambda_arn):
    # check existing
    apis = apigw.get_apis()["Items"]
    existing = [a for a in apis if a["Name"] == API_NAME]
    if existing:
        api_id = existing[0]["ApiId"]
        log(f"Reusing HTTP API: {api_id}")
    else:
        resp = apigw.create_api(
            Name=API_NAME,
            ProtocolType="HTTP",
            CorsConfiguration={
                "AllowOrigins": ["*"],
                "AllowMethods": ["GET", "POST", "OPTIONS"],
                "AllowHeaders": ["content-type", "authorization"],
                "MaxAge": 3600,
            },
        )
        api_id = resp["ApiId"]
        log(f"Created HTTP API: {api_id}")

    # integration
    integs = apigw.get_integrations(ApiId=api_id)["Items"]
    integ_id = None
    for it in integs:
        if it.get("IntegrationUri") == lambda_arn:
            integ_id = it["IntegrationId"]
            break
    if not integ_id:
        r = apigw.create_integration(
            ApiId=api_id,
            IntegrationType="AWS_PROXY",
            IntegrationUri=lambda_arn,
            PayloadFormatVersion="2.0",
        )
        integ_id = r["IntegrationId"]

    # routes: $default
    routes = apigw.get_routes(ApiId=api_id)["Items"]
    if not any(rt["RouteKey"] == "$default" for rt in routes):
        apigw.create_route(ApiId=api_id, RouteKey="$default", Target=f"integrations/{integ_id}")

    # stage $default with auto-deploy
    stages = apigw.get_stages(ApiId=api_id)["Items"]
    if not any(s["StageName"] == "$default" for s in stages):
        apigw.create_stage(ApiId=api_id, StageName="$default", AutoDeploy=True)
    else:
        apigw.update_stage(ApiId=api_id, StageName="$default", AutoDeploy=True)

    # permission for apigw to invoke lambda
    api_arn = f"arn:aws:execute-api:{REGION}:{account_id()}:{api_id}/*/*"
    try:
        lam.add_permission(
            FunctionName=FUNCTION_NAME,
            StatementId="apigw-invoke",
            Action="lambda:InvokeFunction",
            Principal="apigateway.amazonaws.com",
            SourceArn=api_arn,
        )
    except ClientError as e:
        if "ResourceConflictException" not in str(e):
            pass

    endpoint = f"https://{api_id}.execute-api.{REGION}.amazonaws.com"
    log(f"API endpoint: {endpoint}")
    return api_id, endpoint


def create_bucket():
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    bucket = f"{BUCKET_PREFIX}-{suffix}"
    # try to find existing
    try:
        buckets = s3.list_buckets()["Buckets"]
        existing = [b["Name"] for b in buckets if b["Name"].startswith(BUCKET_PREFIX)]
        if existing:
            bucket = existing[0]
            log(f"Reusing S3 bucket: {bucket}")
            return bucket
    except Exception:
        pass

    try:
        if REGION == "us-east-1":
            s3.create_bucket(Bucket=bucket)
        else:
            s3.create_bucket(Bucket=bucket, CreateBucketConfiguration={"LocationConstraint": REGION})
        log(f"Created S3 bucket: {bucket}")
    except ClientError as e:
        log("Bucket create error: " + str(e))
        raise
    # disable block public access
    s3.put_public_access_block(
        Bucket=bucket,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": False,
            "IgnorePublicAcls": False,
            "BlockPublicPolicy": False,
            "RestrictPublicBuckets": False,
        },
    )
    # bucket policy public read
    policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Sid": "PublicRead",
            "Effect": "Allow",
            "Principal": "*",
            "Action": "s3:GetObject",
            "Resource": f"arn:aws:s3:::{bucket}/*",
        }],
    }
    s3.put_bucket_policy(Bucket=bucket, Policy=json.dumps(policy))
    # website hosting
    s3.put_bucket_website(Bucket=bucket, IndexDocument={"Suffix": "index.html"},
                          ErrorDocument={"Key": "index.html"})
    return bucket


def upload_frontend(bucket, api_endpoint):
    frontend_dir = os.path.join(ROOT, "frontend")
    for name in os.listdir(frontend_dir):
        path = os.path.join(frontend_dir, name)
        if not os.path.isfile(path):
            continue
        key = name
        content_type = "text/html"
        if name.endswith(".css"):
            content_type = "text/css"
        elif name.endswith(".js"):
            content_type = "application/javascript"
        elif name.endswith(".png"):
            content_type = "image/png"
        elif name.endswith(".svg"):
            content_type = "image/svg+xml"
        elif name.endswith(".json"):
            content_type = "application/json"

        # inject API endpoint into config.js
        if name == "config.js":
            body = f'window.CHATBOT_API = "{api_endpoint}";\nwindow.CHATBOT_WELCOME = "";'
        else:
            with open(path, "rb") as f:
                body = f.read()

        s3.put_object(Bucket=bucket, Key=key, Body=body, ContentType=content_type,
                      CacheControl="no-cache")
        log(f"Uploaded {name}")

    website_url = f"http://{bucket}.s3-website-{REGION}.amazonaws.com"
    if REGION == "us-east-1":
        website_url = f"http://{bucket}.s3-website-us-east-1.amazonaws.com"
    log(f"Website URL: {website_url}")
    return website_url


def main():
    log("=== FAQ Chatbot Deploy ===")
    log(f"Region: {REGION}")
    aid = account_id()
    log(f"Account: {aid}")

    role_arn = create_role()
    lambda_arn = deploy_lambda(role_arn)
    api_id, api_endpoint = create_api(lambda_arn)
    bucket = create_bucket()
    website_url = upload_frontend(bucket, api_endpoint)

    print("\n" + "=" * 60)
    print("DEPLOYMENT COMPLETE")
    print("=" * 60)
    print(f"Frontend (share this link): {website_url}")
    print(f"API endpoint:               {api_endpoint}")
    print(f"S3 bucket:                  {bucket}")
    print(f"Lambda:                     {FUNCTION_NAME}")
    print("=" * 60)
    print("\nTip: share the Frontend link in your WhatsApp group.")

    # save outputs
    with open(os.path.join(ROOT, "deploy_outputs.json"), "w") as f:
        json.dump({
            "region": REGION,
            "website_url": website_url,
            "api_endpoint": api_endpoint,
            "bucket": bucket,
            "lambda": FUNCTION_NAME,
        }, f, indent=2)


if __name__ == "__main__":
    main()