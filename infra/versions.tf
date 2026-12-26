terraform {
  required_version = ">= 1.9, < 2.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.45"
    }
  }
}
provider "azurerm" {
  features {}
  subscription_id                 = var.subscription
  tenant_id                       = var.tenant
  resource_provider_registrations = "none"
}
variable "subscription" { type = string }
variable "tenant" { type = string }
variable "location" { default = "spaincentral" }
variable "group" { default = "rg-glaze-study" }
variable "interval" { default = "0 0 */8 * * *" }
