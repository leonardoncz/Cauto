terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
  # El nombre del bucket se pasa en `terraform init -backend-config=backend.hcl`.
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

# Los secretos NO se gestionan en Terraform (quedarían en el estado).
# Se cargan una vez con la CLI en SSM Parameter Store y aquí solo se referencian.
data "aws_ssm_parameter" "anthropic_api_key" {
  name            = "/cauto/anthropic_api_key"
  with_decryption = false
}

output "anthropic_param_arn" {
  value = data.aws_ssm_parameter.anthropic_api_key.arn
}
