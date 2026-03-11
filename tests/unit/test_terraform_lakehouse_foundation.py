from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
MODULE_ROOT = REPO_ROOT / "terraform" / "modules" / "lakehouse_storage"
DEV_ENV_ROOT = REPO_ROOT / "terraform" / "environments" / "dev"
DOC_PATH = REPO_ROOT / "docs" / "architecture" / "lakehouse-storage-foundation.md"


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_lakehouse_storage_module_files_exist() -> None:
    expected_files = (
        MODULE_ROOT / "README.md",
        MODULE_ROOT / "versions.tf",
        MODULE_ROOT / "variables.tf",
        MODULE_ROOT / "main.tf",
        MODULE_ROOT / "outputs.tf",
    )
    for file_path in expected_files:
        assert file_path.is_file(), f"Missing Terraform module file: {file_path}"


def test_lakehouse_storage_module_enforces_bucket_hardening() -> None:
    main_tf = read_text(MODULE_ROOT / "main.tf")

    for resource_name in (
        'resource "aws_s3_bucket" "lakehouse"',
        'resource "aws_s3_bucket_public_access_block" "lakehouse"',
        'resource "aws_s3_bucket_ownership_controls" "lakehouse"',
        'resource "aws_s3_bucket_server_side_encryption_configuration" "lakehouse"',
        'resource "aws_s3_bucket_versioning" "lakehouse"',
        'resource "aws_s3_bucket_lifecycle_configuration" "lakehouse"',
        'resource "aws_s3_bucket_policy" "lakehouse"',
    ):
        assert resource_name in main_tf

    assert "aws:SecureTransport" in main_tf
    assert "abort-incomplete-multipart-upload" in main_tf


def test_lakehouse_storage_module_declares_expected_inputs() -> None:
    variables_tf = read_text(MODULE_ROOT / "variables.tf")

    for variable_name in (
        'variable "bucket_name_prefix"',
        'variable "layers"',
        'variable "force_destroy"',
        'variable "enable_versioning"',
        'variable "kms_key_arn"',
        'variable "tags"',
    ):
        assert variable_name in variables_tf


def test_dev_environment_wires_the_reusable_module() -> None:
    main_tf = read_text(DEV_ENV_ROOT / "main.tf")
    variables_tf = read_text(DEV_ENV_ROOT / "variables.tf")
    tfvars_example = read_text(DEV_ENV_ROOT / "terraform.tfvars.example")

    assert 'module "lakehouse_storage"' in main_tf
    assert '../../modules/lakehouse_storage' in main_tf
    assert "bucket_name_prefix = var.bucket_name_prefix" in main_tf
    assert "default_tags" in main_tf
    assert 'variable "bucket_name_prefix"' in variables_tf
    assert "bucket_name_prefix = \"mobility-dev-123456789012\"" in tfvars_example


def test_storage_foundation_doc_exists() -> None:
    assert DOC_PATH.is_file()
