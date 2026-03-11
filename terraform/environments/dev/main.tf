provider "aws" {
  region = var.aws_region

  default_tags {
    tags = local.common_tags
  }
}

locals {
  common_tags = merge(
    {
      project     = var.project
      environment = var.environment
      managed_by  = "terraform"
      repository  = "datalakehouse"
    },
    var.additional_tags
  )
}

module "lakehouse_storage" {
  source = "../../modules/lakehouse_storage"

  bucket_name_prefix = var.bucket_name_prefix
  force_destroy      = var.force_destroy
  kms_key_arn        = var.kms_key_arn
  tags               = local.common_tags
}
