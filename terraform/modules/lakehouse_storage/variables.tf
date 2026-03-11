variable "bucket_name_prefix" {
  description = "Globally unique prefix used to name each lakehouse bucket."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]+[a-z0-9]$", var.bucket_name_prefix))
    error_message = "bucket_name_prefix must be lowercase and use only letters, numbers, and hyphens."
  }
}

variable "layers" {
  description = "Lakehouse layers that should receive dedicated S3 buckets."
  type        = set(string)
  default     = ["raw", "bronze", "silver", "gold"]

  validation {
    condition = alltrue([
      for layer in var.layers : contains(["raw", "bronze", "silver", "gold"], lower(layer))
    ])
    error_message = "layers must be a subset of raw, bronze, silver, and gold."
  }
}

variable "force_destroy" {
  description = "Allow bucket deletion even when objects remain. Keep false outside ephemeral environments."
  type        = bool
  default     = false
}

variable "enable_versioning" {
  description = "Enable S3 object versioning for all lakehouse buckets."
  type        = bool
  default     = true
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN to use instead of the default AES256 encryption."
  type        = string
  default     = null
  nullable    = true

  validation {
    condition     = var.kms_key_arn == null || can(regex("^arn:aws:kms:", var.kms_key_arn))
    error_message = "kms_key_arn must be null or a valid AWS KMS ARN."
  }
}

variable "abort_incomplete_multipart_upload_days" {
  description = "Days before incomplete multipart uploads are aborted."
  type        = number
  default     = 7

  validation {
    condition     = var.abort_incomplete_multipart_upload_days > 0
    error_message = "abort_incomplete_multipart_upload_days must be greater than zero."
  }
}

variable "noncurrent_version_expiration_days" {
  description = "Days before noncurrent object versions expire when versioning is enabled."
  type        = number
  default     = 90

  validation {
    condition     = var.noncurrent_version_expiration_days > 0
    error_message = "noncurrent_version_expiration_days must be greater than zero."
  }
}

variable "tags" {
  description = "Tags applied to every lakehouse bucket."
  type        = map(string)
  default     = {}
}
