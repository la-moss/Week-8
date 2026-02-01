variable "name_prefix" {
  description = "Prefix for resource names"
  type        = string
}

variable "location" {
  description = "Azure region"
  type        = string
}

variable "resource_group_name" {
  description = "Resource group name"
  type        = string
}

variable "tags" {
  description = "Resource tags"
  type        = map(string)
  default     = {}
}

variable "monitoring_cidr" {
  description = "CIDR block for monitoring systems"
  type        = string
  default     = "10.100.0.0/16"
}

variable "enable_cross_tenant_access" {
  description = "Enable cross-tenant network access"
  type        = bool
  default     = true
}
