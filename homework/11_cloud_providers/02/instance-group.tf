resource "yandex_iam_service_account" "instance_group" {
  name        = "lamp-instance-group-sa"
  description = "Service account used by the LAMP instance group"
}

resource "yandex_resourcemanager_folder_iam_member" "instance_group_compute_editor" {
  folder_id = var.folder_id
  role      = "compute.editor"
  member    = "serviceAccount:${yandex_iam_service_account.instance_group.id}"
}

resource "yandex_resourcemanager_folder_iam_member" "instance_group_load_balancer_editor" {
  folder_id = var.folder_id
  role      = "load-balancer.editor"
  member    = "serviceAccount:${yandex_iam_service_account.instance_group.id}"
}

# общая роль editor на весь каталог folder_id для создания группы instance_group как таковой, без нее не создается группа, хотя по идее нужны только compute.editor и load-balancer.editor (?)
resource "yandex_resourcemanager_folder_iam_member" "folder_editor" {
  folder_id = var.folder_id
  role      = "editor"
  member    = "serviceAccount:${yandex_iam_service_account.instance_group.id}"
}

resource "yandex_compute_instance_group" "lamp" {
  name                = "lamp-instance-group"
  folder_id           = var.folder_id
  service_account_id  = yandex_iam_service_account.instance_group.id
  description         = "Fixed-size LAMP instance group for the Terraform homework"
  deletion_protection = false

  instance_template {
    name        = "lamp-web-{instance.index}"
    platform_id = "standard-v3"

    resources {
      cores         = 2
      memory        = 2
      core_fraction = 20
    }

    scheduling_policy {
      preemptible = var.preemptible
    }

    boot_disk {
      mode = "READ_WRITE"
      initialize_params {
        image_id = var.lamp_image_id
        size     = 20
        type     = "network-hdd"
      }
    }

    network_interface {
      network_id         = yandex_vpc_network.main.id
      subnet_ids         = [yandex_vpc_subnet.public.id]
      nat                = true
      security_group_ids = [yandex_vpc_security_group.web_instance_group.id]
    }

    metadata = {
      user-data = templatefile("${path.module}/templates/lamp-user-data.yaml.tftpl", {
        vm_user        = var.vm_user
        ssh_public_key = trimspace(file(pathexpand(var.ssh_public_key_path)))
        image_url      = local.demo_image_url
      })
    }

    network_settings {
      type = "STANDARD"
    }
  }

  scale_policy {
    fixed_scale {
      size = var.web_instance_count
    }
  }

  allocation_policy {
    zones = [var.zone]
  }

  deploy_policy {
    max_unavailable  = 1
    max_creating     = 1
    max_expansion    = 1
    max_deleting     = 1
    startup_duration = 30
  }

  max_checking_health_duration = 60

  health_check {
    interval            = 10
    timeout             = 3
    healthy_threshold   = 2
    unhealthy_threshold = 3

    http_options {
      port = 80
      path = "/"
    }
  }

  load_balancer {
    target_group_name            = "lamp-instance-group-targets"
    target_group_description     = "Targets created automatically from LAMP instance group"
    max_opening_traffic_duration = 300
  }

  depends_on = [
    yandex_resourcemanager_folder_iam_member.instance_group_compute_editor,
    yandex_resourcemanager_folder_iam_member.instance_group_load_balancer_editor,
    yandex_resourcemanager_folder_iam_member.folder_editor,
    yandex_storage_object.demo_image
  ]
}
