mock_provider "aws" {}

run "registry_defaults" {
  command = plan

  assert {
    condition     = aws_ecr_repository.chaiops.name == "chaiops-dev"
    error_message = "Expected a dev repository."
  }

  assert {
    condition     = aws_ecr_repository.chaiops.image_tag_mutability == "IMMUTABLE"
    error_message = "An existing release tag must not be overwritten."
  }

  assert {
    condition     = !aws_ecr_repository.chaiops.force_delete
    error_message = "Do not force-delete a repository containing images."
  }
}

run "reject_prod" {
  command = plan
  variables {
    environment = "prod"
  }
  expect_failures = [var.environment]
}
