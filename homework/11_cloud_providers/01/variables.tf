variable "cloud_id" {
  description = "Yandex Cloud ID"
  type        = string
}

variable "folder_id" {
  description = "Yandex Cloud folder ID"
  type        = string
}

variable "zone" {
  description = "Availability zone for all resources"
  type        = string
  default     = "ru-central1-a"
}

variable "vm_user" {
  description = "Linux user created on all instances"
  type        = string
  default     = "ubuntu"
}

variable "ssh_public_key_path" {
  description = "Path to the SSH public key on the machine running Terraform"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "admin_cidr" {
  description = "Your public IP in CIDR notation; restricts inbound SSH access"
  type        = string
  # Change this to your own public IP, for example 203.0.113.10/32.
  default = "0.0.0.0/0"
}

variable "nat_image_id" {
  description = "Marketplace image ID for Yandex Cloud NAT instance"
  type        = string
  default     = "fd80mrhj8fl2oe87o4e1"
}

variable "preemptible" {
  description = "Использовать прерываемые ВМ"
  type        = bool
  default     = false
}