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
  description = "Create Compute instances as preemptible (terminated after up to 24 hours)"
  type        = bool
  default     = true
}

variable "bucket_name" {
  description = "Globally unique Object Storage bucket name (lowercase letters, digits and hyphens)"
  type        = string
  validation {
    condition     = length(var.bucket_name) >= 3 && length(var.bucket_name) <= 63 && can(regex("^[a-z0-9][a-z0-9-]*[a-z0-9]$", var.bucket_name))
    error_message = "bucket_name must be 3-63 characters, use lowercase letters, digits and hyphens, and start/end with a letter or digit."
  }
}

variable "lamp_image_id" {
  description = "Marketplace LAMP image ID from the homework"
  type        = string
  default     = "fd827b91d99psvq5fjit"
}

variable "web_instance_count" {
  description = "Fixed number of LAMP instances in the instance group"
  type        = number
  default     = 3
  validation {
    condition     = var.web_instance_count == 3
    error_message = "This homework requires exactly three LAMP instances."
  }
}

variable "storage_kms_member" {
  description = "IAM subject that Terraform uses for Object Storage operations; update if S3 credentials belong to a service account"
  type        = string
  default     = "serviceAccount:some_yc_iam_whoami_id"

  validation {
    condition     = can(regex("^(userAccount|serviceAccount):[A-Za-z0-9]+$", var.storage_kms_member))
    error_message = "storage_kms_member must be userAccount:<ID> or serviceAccount:<ID>."
  }
}
