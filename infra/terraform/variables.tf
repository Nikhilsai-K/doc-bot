variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "cloudflare_api_token" {
  type      = string
  sensitive = true
}

variable "cloudflare_zone_id" {
  type = string
}

variable "domain" {
  type    = string
  default = "linguadoc.app"
}

variable "docs_bucket_name" {
  type    = string
  default = "linguadoc-docs"
}
