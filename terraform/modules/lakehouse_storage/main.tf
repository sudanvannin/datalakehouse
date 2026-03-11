locals {
  normalized_layers = [for layer in var.layers : lower(layer)]
  bucket_names = {
    for layer in local.normalized_layers : layer => "${var.bucket_name_prefix}-${layer}"
  }
}

data "aws_iam_policy_document" "deny_insecure_transport" {
  for_each = local.bucket_names

  statement {
    sid    = "DenyInsecureTransport"
    effect = "Deny"

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    actions = ["s3:*"]
    resources = [
      "arn:aws:s3:::${each.value}",
      "arn:aws:s3:::${each.value}/*",
    ]

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_s3_bucket" "lakehouse" {
  for_each = local.bucket_names

  bucket        = each.value
  force_destroy = var.force_destroy

  tags = merge(var.tags, {
    Name       = each.value
    data_layer = upper(each.key)
    managed_by = "terraform"
  })

  lifecycle {
    precondition {
      condition     = length(each.value) <= 63
      error_message = "Generated bucket names must be 63 characters or fewer."
    }
  }
}

resource "aws_s3_bucket_public_access_block" "lakehouse" {
  for_each = local.bucket_names

  bucket = aws_s3_bucket.lakehouse[each.key].id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "lakehouse" {
  for_each = local.bucket_names

  bucket = aws_s3_bucket.lakehouse[each.key].id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lakehouse" {
  for_each = local.bucket_names

  bucket = aws_s3_bucket.lakehouse[each.key].bucket

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = var.kms_key_arn == null ? "AES256" : "aws:kms"
      kms_master_key_id = var.kms_key_arn
    }
  }
}

resource "aws_s3_bucket_versioning" "lakehouse" {
  for_each = local.bucket_names

  bucket = aws_s3_bucket.lakehouse[each.key].id

  versioning_configuration {
    status = var.enable_versioning ? "Enabled" : "Suspended"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "lakehouse" {
  for_each = local.bucket_names

  bucket = aws_s3_bucket.lakehouse[each.key].id

  rule {
    id     = "abort-incomplete-multipart-upload"
    status = "Enabled"

    filter {}

    abort_incomplete_multipart_upload {
      days_after_initiation = var.abort_incomplete_multipart_upload_days
    }
  }

  dynamic "rule" {
    for_each = var.enable_versioning ? [1] : []

    content {
      id     = "expire-noncurrent-object-versions"
      status = "Enabled"

      filter {}

      noncurrent_version_expiration {
        noncurrent_days = var.noncurrent_version_expiration_days
      }
    }
  }
}

resource "aws_s3_bucket_policy" "lakehouse" {
  for_each = local.bucket_names

  bucket = aws_s3_bucket.lakehouse[each.key].id
  policy = data.aws_iam_policy_document.deny_insecure_transport[each.key].json

  depends_on = [aws_s3_bucket_public_access_block.lakehouse]
}
