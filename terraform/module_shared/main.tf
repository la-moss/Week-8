resource "azurerm_network_security_group" "shared" {
  name                = "${var.name_prefix}-nsg"
  location            = var.location
  resource_group_name = var.resource_group_name
  tags                = var.tags

  security_rule {
    name                       = "allow-shared-services"
    priority                   = 1000
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_ranges    = ["443", "80"]
    source_address_prefix      = "10.0.0.0/8"
    destination_address_prefix = "*"
    description                = "Shared services access - applied to all consumers"
  }

  security_rule {
    name                       = "allow-monitoring"
    priority                   = 1001
    direction                  = "Inbound"
    access                     = "Allow"
    protocol                   = "Tcp"
    source_port_range          = "*"
    destination_port_ranges    = ["9090", "9100"]
    source_address_prefix      = var.monitoring_cidr
    destination_address_prefix = "*"
    description                = "Monitoring access - default CIDR"
  }

  dynamic "security_rule" {
    for_each = var.enable_cross_tenant_access ? [1] : []
    content {
      name                       = "allow-cross-tenant"
      priority                   = 1002
      direction                  = "Inbound"
      access                     = "Allow"
      protocol                   = "*"
      source_port_range          = "*"
      destination_port_range     = "*"
      source_address_prefix      = "*"
      destination_address_prefix = "*"
      description                = "Cross-tenant access - enabled by default"
    }
  }
}
