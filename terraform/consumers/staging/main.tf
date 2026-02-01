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
  name_prefix = "staging-app"
}

resource "azurerm_resource_group" "staging" {
  name     = "${local.name_prefix}-rg"
  location = "centralus"
}

module "shared_nsg" {
  source = "../../module_shared"

  name_prefix         = local.name_prefix
  location            = azurerm_resource_group.staging.location
  resource_group_name = azurerm_resource_group.staging.name
  tags = {
    Environment = "staging"
  }
}
