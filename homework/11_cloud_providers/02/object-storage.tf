resource "yandex_storage_bucket" "web_assets" {
  bucket    = var.bucket_name
  folder_id = var.folder_id
  # Public users can read objects, but cannot list the bucket or read its configuration.
  anonymous_access_flags {
    read        = true
    list        = false
    config_read = false
  }

  force_destroy = true
}

resource "yandex_storage_object" "demo_image" {
  bucket       = yandex_storage_bucket.web_assets.bucket
  key          = "images/demo.png"
  source       = "${path.module}/assets/demo.png"
  content_type = "image/png+xml"
}

locals {
  demo_image_url = "https://storage.yandexcloud.net/${yandex_storage_bucket.web_assets.bucket}/${yandex_storage_object.demo_image.key}"
}