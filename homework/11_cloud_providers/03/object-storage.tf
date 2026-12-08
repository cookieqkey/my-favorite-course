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

  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        kms_master_key_id = yandex_kms_symmetric_key.object_storage.id
        sse_algorithm     = "aws:kms"
      }
    }
  }

  depends_on = [
    yandex_resourcemanager_folder_iam_member.storage_admin,
    yandex_kms_symmetric_key_iam_member.storage_object_access
  ]
}

resource "yandex_storage_object" "demo_image" {
  bucket       = yandex_storage_bucket.web_assets.bucket
  key          = "images/demo.png"
  source       = "${path.module}/assets/demo.png"
  content_type = "image/png+xml"

  # Include the KMS key ID in the source hash so Terraform re-uploads this
  # pre-existing object after bucket encryption is enabled.
  source_hash = md5(join(":", [
    filemd5("${path.module}/assets/demo.png"),
    yandex_kms_symmetric_key.object_storage.id
  ]))

  depends_on = [yandex_kms_symmetric_key_iam_member.storage_object_access]
}

locals {
  demo_image_url = "https://storage.yandexcloud.net/${yandex_storage_bucket.web_assets.bucket}/${yandex_storage_object.demo_image.key}"
}
