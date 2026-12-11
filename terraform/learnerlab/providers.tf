terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  backend "s3" {
    bucket         = "shopops-tfstate-6115-5811-4691" # <- à remplacer
    key            = "shopops/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "shopops-tflock"
  }
}

provider "aws" {
  region = "us-east-1"

  default_tags {
    tags = {
      Project = "ShopOps"
    }
  }
}

# Le rôle existant du Learner Lab (on ne peut pas en créer d'autres)
data "aws_iam_role" "lab_role" {
  name = "LabRole"
}