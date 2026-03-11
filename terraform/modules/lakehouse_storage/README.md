# Lakehouse Storage Module

This module provisions one hardened S3 bucket per lakehouse layer.

## Managed resources

- `aws_s3_bucket`
- `aws_s3_bucket_public_access_block`
- `aws_s3_bucket_ownership_controls`
- `aws_s3_bucket_server_side_encryption_configuration`
- `aws_s3_bucket_versioning`
- `aws_s3_bucket_lifecycle_configuration`
- `aws_s3_bucket_policy`

## Example

```hcl
module "lakehouse_storage" {
  source             = "../../modules/lakehouse_storage"
  bucket_name_prefix = "mobility-dev-123456789012"
  tags = {
    project     = "mobility"
    environment = "dev"
  }
}
```
