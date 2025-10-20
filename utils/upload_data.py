import boto3
import os
import yaml
from botocore.exceptions import ClientError

class DataUploader:
    def __init__(self, config_path='../config.yaml'):
        # Correctly resolve path to config file relative to the script's location
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_path = os.path.join(script_dir, config_path)
        self.project_root = os.path.dirname(script_dir)

        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        aws_config = config['aws']
        self.bucket_name = aws_config['bucket']
        self.region = aws_config['region']
        self.s3 = boto3.client('s3', region_name=self.region)
        self.prefix = 'data'
        self.zip_path = os.path.join(self.project_root, 'dataset.zip')
        self.data_dir = os.path.join(self.project_root, 'dataset')

    def create_bucket_if_not_exists(self):
        try:
            self.s3.head_bucket(Bucket=self.bucket_name)
            print(f"Bucket '{self.bucket_name}' already exists.")
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                print(f"Bucket '{self.bucket_name}' not found. Creating it...")
                # For us-east-1, do not specify a LocationConstraint
                if self.region == 'us-east-1':
                    self.s3.create_bucket(Bucket=self.bucket_name)
                else:
                    self.s3.create_bucket(
                        Bucket=self.bucket_name,
                        CreateBucketConfiguration={'LocationConstraint': self.region}
                    )
                print(f"Bucket '{self.bucket_name}' created.")
            else:
                raise

    def zip_data(self):
        if not os.path.isdir(self.data_dir):
            print(f"Error: Directory '{self.data_dir}' not found.")
            return False
        print(f"Zipping '{self.data_dir}' directory to '{self.zip_path}'...")
        # Use a more robust zipping method if available, but os.system is simple
        # The command needs to be run from the project root to get the paths right
        os.system(f'cd {self.project_root} && zip -r {os.path.basename(self.zip_path)} {os.path.basename(self.data_dir)}')
        print("Data zipped successfully.")
        return True

    def upload_data(self):
        if not os.path.exists(self.zip_path):
            print(f"Error: Zip file '{self.zip_path}' not found. Please zip the data first.")
            return
        s3_key = f'{self.prefix}/{os.path.basename(self.zip_path)}'
        print(f"Uploading '{self.zip_path}' to 's3://{self.bucket_name}/{s3_key}'...")
        self.s3.upload_file(self.zip_path, self.bucket_name, s3_key)
        print("Upload complete.")

    def run(self):
        self.create_bucket_if_not_exists()
        if self.zip_data():
            self.upload_data()

if __name__ == '__main__':
    uploader = DataUploader()
    uploader.run()