# Dev Environment

This entrypoint deploys the initial S3 lakehouse storage into the development AWS environment.

## Usage

1. Copy `terraform.tfvars.example` to `terraform.tfvars`.
2. Set a globally unique `bucket_name_prefix`.
3. Run Terraform from this directory.

```bash
terraform init
terraform plan
```

## Inputs

- `aws_region`
- `bucket_name_prefix`
- `project`
- `environment`
- `additional_tags`
- `kms_key_arn`
