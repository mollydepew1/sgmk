import argparse
import boto3

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint-name", type=str, required=True)
    parser.add_argument("--region", type=str, required=True)
    args = parser.parse_args()

    sm_client = boto3.client('sagemaker', region_name=args.region)
    try:
        sm_client.delete_endpoint(EndpointName=args.endpoint_name)
        print(f"Endpoint '{args.endpoint_name}' deleted.")
    except sm_client.exceptions.ClientError as e:
        if e.response['Error']['Code'] == 'ValidationException':
            print(f"Endpoint '{args.endpoint_name}' not found.")
        else:
            raise

    try:
        endpoint_config_name = f"{args.endpoint_name}-config"
        sm_client.delete_endpoint_config(EndpointConfigName=endpoint_config_name)
        print(f"Endpoint config '{endpoint_config_name}' deleted.")
    except sm_client.exceptions.ClientError as e:
        if e.response['Error']['Code'] == 'ValidationException':
            print(f"Endpoint config '{endpoint_config_name}' not found.")
        else:
            raise

    try:
        model_name = f"{args.endpoint_name}-model"
        sm_client.delete_model(ModelName=model_name)
        print(f"Model '{model_name}' deleted.")
    except sm_client.exceptions.ClientError as e:
        if e.response['Error']['Code'] == 'ValidationException':
            print(f"Model '{model_name}' not found.")
        else:
            raise
