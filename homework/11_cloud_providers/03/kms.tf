resource "yandex_kms_symmetric_key" "object_storage" {
  name                = "lamp-homework-object-storage-key"
  description         = "SSE-KMS key for the existing LAMP homework Object Storage bucket"
  default_algorithm   = "AES_256"
  rotation_period     = "8760h"
  deletion_protection = true

  # Do not let terraform destroy remove the key and make encrypted objects unreadable.
  lifecycle {
    prevent_destroy = true
  }
}

# The identity used by Terraform for Object Storage must be able to configure the bucket.
resource "yandex_resourcemanager_folder_iam_member" "storage_admin" {
  folder_id = var.folder_id
  role      = "storage.admin"
  member    = var.storage_kms_member
}

# The same identity needs permission to encrypt uploads and decrypt downloads.
resource "yandex_kms_symmetric_key_iam_member" "storage_object_access" {
  symmetric_key_id = yandex_kms_symmetric_key.object_storage.id
  role             = "kms.keys.encrypterDecrypter"
  member           = var.storage_kms_member
}
