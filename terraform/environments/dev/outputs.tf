output "lakehouse_bucket_names" {
  description = "Lakehouse S3 bucket names for the development environment."
  value       = module.lakehouse_storage.bucket_names
}

output "lakehouse_bucket_arns" {
  description = "Lakehouse S3 bucket ARNs for the development environment."
  value       = module.lakehouse_storage.bucket_arns
}

output "lakehouse_s3_uris" {
  description = "Lakehouse S3 URIs for the development environment."
  value       = module.lakehouse_storage.s3_uri_prefixes
}
