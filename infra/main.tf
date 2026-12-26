locals {
  tag  = substr(sha256("${var.subscription}/${var.group}"), 0, 10)
  site = "glaze-${local.tag}"
  path = "${path.module}/.."
  code = sort(concat(
    ["requirements.txt", "function_app.py", "gallery.py", "catalogue.py", "editions.py", "reading.py",
    "exclusions.txt", "model.sql", "view.sql", "host.json"],
    tolist(fileset(local.path, "{labels,templates,static}/*"))
  ))
  version = sha256(join("", [for f in local.code : filesha256("${local.path}/${f}")]))
}

resource "azurerm_resource_group" "display" {
  name     = var.group
  location = var.location
}

module "catalogue" {
  source = "./catalogue"
  group  = azurerm_resource_group.display.name
  region = azurerm_resource_group.display.location
  name   = "glaze${local.tag}"
}

resource "azurerm_service_plan" "flex" {
  name                = "plan-${local.site}"
  location            = azurerm_resource_group.display.location
  resource_group_name = azurerm_resource_group.display.name
  os_type             = "Linux"
  sku_name            = "FC1"
}

resource "azurerm_function_app_flex_consumption" "glaze" {
  name                              = local.site
  location                          = azurerm_resource_group.display.location
  resource_group_name               = azurerm_resource_group.display.name
  service_plan_id                   = azurerm_service_plan.flex.id
  runtime_name                      = "python"
  runtime_version                   = "3.12"
  https_only                        = true
  storage_container_type            = "blobContainer"
  storage_container_endpoint        = module.catalogue.releases
  storage_authentication_type       = "UserAssignedIdentity"
  storage_user_assigned_identity_id = module.catalogue.identity
  maximum_instance_count            = 40
  instance_memory_in_mb             = 2048
  identity {
    type         = "SystemAssigned, UserAssigned"
    identity_ids = [module.catalogue.identity]
  }
  site_config { minimum_tls_version = "1.2" }
  app_settings = {
    GLAZE_ID                           = module.catalogue.client
    GLAZE_STORAGE                      = module.catalogue.account
    GLAZE_VERSION                      = local.version
    GLAZE_INTERVAL                     = var.interval
    AzureWebJobsStorage__accountName   = module.catalogue.account
    AzureWebJobsStorage__credential    = "managedidentity"
    PYTHON_ISOLATE_WORKER_DEPENDENCIES = "1"
  }
  depends_on = [module.catalogue]
}

resource "azurerm_role_assignment" "coordination" {
  scope                            = module.catalogue.scope
  role_definition_name             = "Storage Blob Data Owner"
  principal_id                     = azurerm_function_app_flex_consumption.glaze.identity[0].principal_id
  skip_service_principal_aad_check = true
}

resource "terraform_data" "release" {
  triggers_replace = [local.version, var.interval, filesha256("release.py"),
  azurerm_function_app_flex_consumption.glaze.id]
  depends_on = [azurerm_role_assignment.coordination]
  provisioner "local-exec" {
    command = "python release.py"
    environment = {
      DELIVERY = jsonencode({
        app     = local.site, group = var.group, files = local.code,
        version = local.version, subscription = var.subscription, tenant = var.tenant,
        account = module.catalogue.account
      })
    }
  }
}
output "url" {
  value = "https://${azurerm_function_app_flex_consumption.glaze.default_hostname}"
}
