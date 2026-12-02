terraform {
  required_version = ">= 1.5, < 2.0"
  required_providers {
    konnect = {
      source  = "kong/konnect"
      version = "3.30.0"
    }
  }
}

# KONNECT_TOKEN or KONNECT_SPAT is supplied only through the environment.
provider "konnect" {
  server_url = var.konnect_server_url
}

variable "konnect_server_url" {
  type    = string
  default = "https://us.api.konghq.com"
}

variable "control_plane_name" {
  type    = string
  default = "custom-auth"
}

variable "description" {
  type    = string
  default = "Custom Auth plugin sample"
}

resource "konnect_gateway_control_plane" "demo" {
  name          = var.control_plane_name
  description   = var.description
  cluster_type  = "CLUSTER_TYPE_CONTROL_PLANE"
  auth_type     = "pki_client_certs"
  cloud_gateway = false
  proxy_urls    = []

  lifecycle {
    prevent_destroy = true
  }
}

output "control_plane_id" {
  value = konnect_gateway_control_plane.demo.id
}

output "control_plane_name" {
  value = konnect_gateway_control_plane.demo.name
}

output "control_plane_endpoint" {
  value = konnect_gateway_control_plane.demo.config.control_plane_endpoint
}

output "telemetry_endpoint" {
  value = konnect_gateway_control_plane.demo.config.telemetry_endpoint
}
