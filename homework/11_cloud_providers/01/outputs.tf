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
