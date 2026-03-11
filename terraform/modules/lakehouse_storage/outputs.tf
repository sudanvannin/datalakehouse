output "bucket_names" {
  description = "Map of lakehouse layers to S3 bucket names."
  value = {
    for layer, bucket in aws_s3_bucket.lakehouse : layer => bucket.bucket
  }
}

output "bucket_arns" {
  description = "Map of lakehouse layers to S3 bucket ARNs."
  value = {
    for layer, bucket in aws_s3_bucket.lakehouse : layer => bucket.arn
  }
}

output "s3_uri_prefixes" {
  description = "Map of lakehouse layers to S3 URI prefixes."
  value = {
    for layer, bucket in aws_s3_bucket.lakehouse : layer => "s3://${bucket.bucket}"
  }
}
