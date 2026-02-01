terraform {
  required_version = ">= 1.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }
  }
}

provider "azurerm" {
  features {}
}

locals {
  name_prefix = "prod-app"
}

resource "azurerm_resource_group" "prod" {
  name     = "${local.name_prefix}-rg"
  location = "westus"
}

module "shared_nsg" {
  source = "../../module_shared"

  name_prefix         = local.name_prefix
  location            = azurerm_resource_group.prod.location
  resource_group_name = azurerm_resource_group.prod.name
  tags = {
    Environment = "prod"
    Criticality = "high"
  }

  monitoring_cidr = "10.200.0.0/16"
}
