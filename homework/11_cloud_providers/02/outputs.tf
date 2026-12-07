output "nat_internal_ip" {
  description = "Fixed internal IP of NAT instance"
  value       = yandex_compute_instance.nat.network_interface[0].ip_address
}

output "nat_public_ip" {
  description = "Public IP of NAT instance; private VM should use it for outbound internet"
  value       = yandex_compute_instance.nat.network_interface[0].nat_ip_address
}

output "public_vm_internal_ip" {
  value = yandex_compute_instance.public.network_interface[0].ip_address
}

output "public_vm_external_ip" {
  value = yandex_compute_instance.public.network_interface[0].nat_ip_address
}

output "private_vm_internal_ip" {
  value = yandex_compute_instance.private.network_interface[0].ip_address
}

output "ssh_public_vm" {
  value = "ssh ${var.vm_user}@${yandex_compute_instance.public.network_interface[0].nat_ip_address}"
}

output "ssh_private_vm_via_public" {
  value = "ssh -J ${var.vm_user}@${yandex_compute_instance.public.network_interface[0].nat_ip_address} ${var.vm_user}@${yandex_compute_instance.private.network_interface[0].ip_address}"
}

output "object_storage_bucket_name" {
  description = "Public Object Storage bucket name"
  value       = yandex_storage_bucket.web_assets.bucket
}

output "object_storage_image_url" {
  description = "Public URL of the image uploaded to Object Storage"
  value       = local.demo_image_url
}

output "lamp_instance_group_id" {
  description = "ID of the fixed-size LAMP instance group"
  value       = yandex_compute_instance_group.lamp.id
}

output "lamp_instance_group_target_group_id" {
  description = "Target group automatically created for the instance group"
  value       = yandex_compute_instance_group.lamp.load_balancer[0].target_group_id
}

output "lamp_instance_private_ips" {
  description = "Private IP addresses of LAMP instances"
  value       = [for instance in yandex_compute_instance_group.lamp.instances : instance.network_interface[0].ip_address]
}

output "lamp_instance_public_ips" {
  description = "Public IP addresses of LAMP instances"
  value       = [for instance in yandex_compute_instance_group.lamp.instances : instance.network_interface[0].nat_ip_address]
}

#output "network_load_balancer_public_ip" {
#  description = "Public IPv4 address of the Network Load Balancer"
#  value       = yandex_lb_network_load_balancer.web.listener[0].external_address_spec[0].address
#}
#
#output "website_url" {
#  description = "Website served by the LAMP instance group through Network Load Balancer"
#  value       = "http://${yandex_lb_network_load_balancer.web.listener[0].external_address_spec[0].address}/"
#}

locals {
  nlb_public_ip = one(flatten([
    for listener in yandex_lb_network_load_balancer.web.listener : [
      for address in listener.external_address_spec : address.address
    ]
  ]))
}

output "network_load_balancer_public_ip" {
  description = "Public IP address of Network Load Balancer"
  value       = local.nlb_public_ip
}

output "website_url" {
  description = "Website URL"
  value       = "http://${local.nlb_public_ip}/"
}