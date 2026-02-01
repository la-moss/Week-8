output "nsg_id" {
  description = "Network Security Group ID"
  value       = azurerm_network_security_group.shared.id
}

output "nsg_name" {
  description = "Network Security Group name"
  value       = azurerm_network_security_group.shared.name
}
