import boto3
import os
from botocore.exceptions import NoCredentialsError

def read_version(file_path):
    with open(file_path, 'r') as f:
        return f.read().strip()

def write_version(file_path, version):
    with open(file_path, 'w') as f:
        f.write(version)

def increment_version(version):
    major, minor, patch = map(int, version.split('.'))
    
    patch += 1
    if patch > 9:
        patch = 0
        minor += 1
        if minor > 9:
            minor = 0
            major += 1
            if major > 9:
                raise ValueError("Version limit reached: 9.9.9")
    
    return f"{major}.{minor}.{patch}"

def upload_to_s3(s3_client, file_name, bucket, object_name=None):
    if object_name is None:
        object_name = os.path.basename(file_name)

    try:
        s3_client.upload_file(file_name, bucket, object_name)
        print(f"File {file_name} uploaded successfully to {bucket}/{object_name}")
    except FileNotFoundError:
        print(f"The file {file_name} was not found")
        return False
    except NoCredentialsError:
        print("Credentials not available")
        return False
    return True

def main():
    s3 = boto3.client('s3')

    bucket_name = 'omniframe-firmware'
    version_file = 'firmware/version.txt'
    version_obj = 'version.txt'
    fw_file = '/path/to/Omniframe-ESP/build/omniframe-esp.bin'
    fw_obj = 'omniframe-esp.bin'

    # Read and increment the version
    current_version = read_version(version_file)
    new_version = increment_version(current_version)
    write_version(version_file, new_version)
    print(f"Version incremented from {current_version} to {new_version}")

    # Upload files to S3
    upload_to_s3(s3, fw_file, bucket_name, fw_obj)
    upload_to_s3(s3, version_file, bucket_name, version_obj)

if __name__ == "__main__":
    main()