locals {
  tags = {
    Project     = var.project
    Environment = var.env
  }
}

resource "aws_db_subnet_group" "main" {
  name       = "${var.project}-db-subnet-group-${var.env}"
  subnet_ids = var.private_subnet_ids

  tags = merge(local.tags, { Name = "${var.project}-db-subnet-group-${var.env}" })
}

# Aurora PostgreSQL Serverless v2 cluster
# engine_mode = "provisioned" is required for Serverless v2
resource "aws_rds_cluster" "main" {
  cluster_identifier = "${var.project}-db-${var.env}"

  engine         = "aurora-postgresql"
  engine_version = "15.4"
  engine_mode    = "provisioned"

  database_name   = "researcher"
  master_username = "researcher_admin"
  master_password = var.db_master_password

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [var.db_sg_id]

  serverlessv2_scaling_configuration {
    min_capacity = 0.5
    max_capacity = 4
  }

  backup_retention_period = 7
  storage_encrypted       = true

  # MVP settings – tighten for production
  skip_final_snapshot = true
  deletion_protection = false

  tags = local.tags
}

# Single Serverless v2 writer instance
resource "aws_rds_cluster_instance" "writer" {
  identifier         = "${var.project}-db-instance-1-${var.env}"
  cluster_identifier = aws_rds_cluster.main.id
  instance_class     = "db.serverless"

  engine         = aws_rds_cluster.main.engine
  engine_version = aws_rds_cluster.main.engine_version

  db_subnet_group_name = aws_db_subnet_group.main.name

  tags = local.tags
}
