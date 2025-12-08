import boto3
import os
from botocore.exceptions import NoCredentialsError

def upload_to_s3(s3_client, file_path, bucket):
    try:
        file_name = os.path.basename(file_path)
        s3_client.upload_file(file_path, bucket, file_name)
        print(f"File {file_name} uploaded successfully to {bucket}/{file_name}")
        return True
    except FileNotFoundError:
        print(f"The file {file_path} was not found")
        return False
    except NoCredentialsError:
        print("Credentials not available")
        return False

def main():
    # Set up the S3 client
    # This assumes you have configured AWS credentials properly
    s3 = boto3.client('s3')

    # Specify your bucket name and file details
    bucket_name = 'omniframe-gallery'
    image_file = 'test-images/vert_stripes.bin'

    # Upload image to S3
    upload_to_s3(s3, image_file, bucket_name)

if __name__ == "__main__":
    main()