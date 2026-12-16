variable "region" {
  type    = string
  default = "eu-west-1"
}
variable "office_public_ip" {
  description = "Public IP of the office firewall (WireGuard peer); the only address allowed to the tunnel port"
  type        = string
}
variable "office_wg_public_key" {
  description = "WireGuard public key of the office firewall"
  type        = string
}
variable "office_server_cidr" {
  description = "Office server zone allowed to reach the internal API over the tunnel"
  type        = string
  default     = "10.10.20.0/24"
}
variable "api_image" {
  description = "Container image of the internal API"
  type        = string
}
