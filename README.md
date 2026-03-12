# AWS Health Checker 🔍

Python CLI tool that queries AWS infrastructure and saves a JSON health report to S3.

## What it checks

| Service | Data |
|---|---|
| EC2 | Instance IDs + states |
| S3 | Bucket names + sizes (via CloudWatch) |
| IAM | User count + last login |
| ELB | Load balancer names, types + states |

## Requirements


pip install boto3 botocore


IAM permissions needed: `AmazonEC2ReadOnlyAccess`, `AmazonS3FullAccess`, `IAMReadOnlyAccess`, `ElasticLoadBalancingReadOnly`, `CloudWatchReadOnlyAccess`

## Usage


python aws_health_checker.py


Report saved to S3:

reports/aws_health_check_2026-03-12.json


## Stack

Python · boto3 · EC2 · S3 · IAM · ELBv2 · CloudWatch



**Jolanta Kowalewska** · [GitHub](https://github.com/jolanta-kowalewska)