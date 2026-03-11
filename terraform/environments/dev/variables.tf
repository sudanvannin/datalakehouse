variable "aws_region" {
  description = "AWS region for development infrastructure."
  type        = string
  default     = "us-east-1"
}

variable "project" {
  description = "Project identifier used for tagging."
  type        = string
  default     = "mobility"
}

variable "environment" {
  description = "Deployment environment name."
  type        = string
  default     = "dev"
}

variable "bucket_name_prefix" {
  description = "Globally unique prefix used to build each S3 bucket name."
  type        = string
}

variable "force_destroy" {
  description = "Allow deletion of non-empty buckets. Intended only for short-lived environments."
  type        = bool
  default     = false
}

variable "kms_key_arn" {
  description = "Optional customer-managed KMS key ARN for bucket encryption."
  type        = string
  default     = null
  nullable    = true
}

variable "additional_tags" {
  description = "Additional tags merged with the platform defaults."
  type        = map(string)
  default     = {}
}
