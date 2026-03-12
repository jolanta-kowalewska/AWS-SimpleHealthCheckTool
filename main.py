import boto3
import botocore
import json
from datetime import datetime, timedelta, timezone




class AWSHealthChecker:
    def __init__(self, bucket_name = 'aws-health-reports', region_name = 'eu-central-1'):
        
        self.region_name = region_name
        self.bucket_name = bucket_name
       
        self.ec2_client = boto3.client('ec2')
        self.cw_client = boto3.client('cloudwatch')
        self.s3_client = boto3.client('s3')
        self.iam_client = boto3.client('iam')
        self.elb_client = boto3.client('elbv2') #this one is for ALB, NLB and Gateway LB. for Classic(old) use client -> 'elb'


    def aws_error_handler(checks):  
        def wrapper(*args, **kwargs):
            try:
                return checks(*args, **kwargs)
            
            except botocore.exceptions.ClientError as e:
                print(f"An error occurred: {e.response['Error']['Message']}")
                print(f"Error code: {e.response['Error']['Code']}")

            except botocore.exceptions.NoCredentialsError:
                print("AWS credentials not found. Please configure your AWS credentials.")
                return []
        
            except botocore.exceptions.EndpointConnectionError as e:
                print(f"Could not connect to the endpoint: {e}")
                print("Please check your network connection and AWS region configuration.")
                return []
            
        return wrapper

    """ EC2 | Instance IDs + states """   
    @aws_error_handler
    def check_ec2(self):      

        data = []
        response = self.ec2_client.describe_instances()
        for reservation in response['Reservations']:
            for instance in reservation['Instances']:
                if instance:
                    data.append({'Instance Id' : instance['InstanceId'],'Instance state': instance['State']['Name'] },) 
                else:
                    print("No instance found")
        return data 
        
        
        
    """ S3 | Bucket names + sizes (via CloudWatch) """
    @aws_error_handler 
    def check_s3(self):
        
        data = []
        response_bucket_list = self.s3_client.list_buckets()

        for bucket in response_bucket_list['Buckets']:
            
            bucket = (bucket['Name'])
            
            location_response = self.s3_client.get_bucket_location(Bucket = bucket)
            location = (location_response['LocationConstraint'])
            
            if location is None:
                cw_client = boto3.client('cloudwatch', region_name = 'us-east-1')
            
            else:
                cw_client = boto3.client('cloudwatch',region_name = location)

            response2 = cw_client.get_metric_statistics(
                    Namespace = 'AWS/S3',
                    MetricName = 'BucketSizeBytes',
                    Dimensions = [
                    {'Name': 'BucketName', 'Value': bucket}, 
                    {'Name': 'StorageType', 'Value': 'StandardStorage'}
                    ],
                    StartTime= datetime.now(timezone.utc) - timedelta(days=2),
                    EndTime= datetime.now(timezone.utc),
                    Period=86400,
                    Statistics=['Average']
                )
            all_timestamps = response2['Datapoints']
            if all_timestamps:
                latest_timestamp = max(response2['Datapoints'], key = lambda x: x['Timestamp'])
                

                data.append({'Bucket name': bucket, 'Bucket size': {'Average size': latest_timestamp['Average'], 'Unit': latest_timestamp['Unit']}})
            else:
                data.append({'Bucket name': bucket, 'Bucket size': 'empty'})

        return data

    """ IAM | User count + last login """
    @aws_error_handler
    def check_iam(self):

        data = []
        
        response_iam_user = self.iam_client.get_account_summary()
    
        data.append({'User count':response_iam_user['SummaryMap']['Users']})

        response_iam_login = self.iam_client.list_users()
        for user in response_iam_login['Users']:
                        
            user_last_login = user.get('PasswordLastUsed', [])

            if user_last_login:
                data.append({'UserList':{'UserName':user['UserName'],'UserLastLogin': user_last_login}})
            else:
                data.append({'UserList':{'UserName':user['UserName'],'UserLastLogin':'No password used'}})
        return data
        
    """ ELB | Load balancer names, types + states """
    @aws_error_handler
    def check_elb(self):

        data = []
        response = self.elb_client.describe_load_balancers()

        for lb in response['LoadBalancers']:
            data.append({'Load Balancer Name': lb['LoadBalancerName'],'Load Balancer Type':lb['Type'], 'Load Balancer state':lb['State']['Code']})
        
        return data
    
    def generate_report(self): # collect all into dict 

        report = {}
        
        report['EC2']=self.check_ec2()
        report['S3']=self.check_s3()
        report['IAM']=self.check_iam()
        report['ELB'] = self.check_elb()

        
        return report
    
    def run(self):            #runs generate_report() + save to S3 + print
        
        report = self.generate_report()
        print(report)

        filename = f"reports/aws_health_check_{datetime.now().strftime('%Y-%m-%d_%H:%M:%S')}.json"  #nazwa pliku z datą
        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=filename,
            Body=json.dumps(report, indent=2, default=str)
            )


if __name__ == "__main__":
    report = AWSHealthChecker()
    report.run()



