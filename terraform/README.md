# Terraform

This directory will own infrastructure as code for the lakehouse platform.

Feature 2 introduces the first deployable infrastructure slice: secure S3 storage for the lakehouse layers.

## Structure

- `modules/lakehouse_storage/` provisions one S3 bucket per data layer.
- `environments/dev/` is the first environment entrypoint that wires region, naming, and tags into the module.

## Design choices

- Separate buckets for `raw`, `bronze`, `silver`, and `gold` allow later IAM and lifecycle policies to evolve by layer.
- Security controls are enforced in the module, not left to each environment:
  - public access blocked
  - server-side encryption enabled
  - versioning enabled by default
  - TLS-only bucket policy
- Environment folders stay intentionally thin so promotion to `staging` and `prod` is mostly configuration, not copy-pasted logic.

Planned future scope:

- S3 data lake buckets
- IAM roles and policies
- EMR-related resources
- orchestration and observability dependencies
