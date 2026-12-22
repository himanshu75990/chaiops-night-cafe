# Optional AWS example. Tests use a mock; running the Python app needs no cloud.
terraform {
  required_version = ">= 1.7, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.region
}

variable "region" {
  description = "AWS region for the example image registry."
  type        = string
  default     = "ap-south-1"
}

variable "environment" {
  description = "One private repository per practice environment."
  type        = string
  default     = "dev"
  validation {
    condition     = contains(["dev", "stage"], var.environment)
    error_message = "Use dev or stage for this lab."
  }
}

resource "aws_ecr_repository" "chaiops" {
  name                 = "chaiops-${var.environment}"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = false

  encryption_configuration {
    encryption_type = "AES256"
  }

  tags = {
    Project     = "ChaiOps"
    Environment = var.environment
  }
}

output "repository_url" {
  description = "Private repository address for a future, approved image push."
  value       = aws_ecr_repository.chaiops.repository_url
}
