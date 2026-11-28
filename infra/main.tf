terraform {
  required_version = ">= 1.10"
  required_providers {
    aws     = { source = "hashicorp/aws", version = "~> 5.0" }
    archive = { source = "hashicorp/archive", version = "~> 2.0" }
  }
  # El nombre del bucket se pasa en `terraform init "-backend-config=backend.hcl"`.
  backend "s3" {
    key          = "cauto/prototipo.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true # bloqueo nativo en S3 (Terraform >= 1.10), sin DynamoDB
  }
}

provider "aws" {
  region = var.region
  default_tags { tags = { Project = "cauto", ManagedBy = "terraform" } }
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "model" {
  type    = string
  default = "claude-haiku-5-5"
}

data "aws_caller_identity" "current" {}

locals {
  name         = "cauto-webhook"
  param_prefix = "/cauto"

  # Los secretos NO se gestionan en Terraform (quedarían en el estado):
  # se cargan con la CLI en SSM y la Lambda los lee por nombre.
  params = {
    PARAM_VERIFY_TOKEN    = "${local.param_prefix}/meta_verify_token"
    PARAM_META_APP_SECRET = "${local.param_prefix}/meta_app_secret"
    PARAM_META_TOKEN      = "${local.param_prefix}/meta_access_token"
    PARAM_META_PHONE_ID   = "${local.param_prefix}/meta_phone_number_id"
    PARAM_ANTHROPIC_KEY   = "${local.param_prefix}/anthropic_api_key"
    PARAM_VINCULOS        = "${local.param_prefix}/vinculos"
  }
}
