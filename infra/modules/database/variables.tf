variable "project" {
  description = "Project name"
  type        = string
}

variable "env" {
  description = "Deployment environment"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for the DB subnet group"
  type        = list(string)
}

variable "db_sg_id" {
  description = "Security group ID to attach to the Aurora cluster"
  type        = string
}

variable "db_master_password" {
  description = "Master password for the Aurora cluster"
  type        = string
  sensitive   = true
}
